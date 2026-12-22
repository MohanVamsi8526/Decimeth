
import re
import json
import requests

from pathlib import PurePosixPath

from config import GITHUB_TOKEN

from core.repository_cache import RepositoryCache
from core.repository_retriever import RepositoryRetriever
from research.dataset_builder import DatasetBuilder


class GitHubDatasetGenerator:

    def __init__(self):

        self.session = requests.Session()

        self.session.headers.update({
            "Accept": "application/vnd.github+json"
        })

        if GITHUB_TOKEN:
            self.session.headers.update({
                "Authorization": f"Bearer {GITHUB_TOKEN}"
            })

        self.builder = DatasetBuilder()

    def request(self, url, params=None):

        response = self.session.get(
            url,
            params=params,
            timeout=30
        )

        if response.status_code in (403, 429):
            raise RuntimeError(
                "GitHub access or rate limit reached. "
                "Check your GITHUB_TOKEN and API limits."
            )

        response.raise_for_status()

        return response.json()

    @staticmethod
    def supported_file(path):

        parts = PurePosixPath(path).parts

        if any(
            part in RepositoryRetriever.IGNORED_FOLDERS
            for part in parts
        ):
            return False

        if any(
            part.startswith(".env")
            for part in parts
        ):
            return False

        if path.endswith((
            "package-lock.json",
            "composer.lock"
        )):
            return False

        extension = PurePosixPath(path).suffix.lower()

        return extension in (
            RepositoryRetriever.SUPPORTED_EXTENSIONS
        )

    @staticmethod
    def valid_decision(message):

        if not message:
            return False

        title = message.splitlines()[0].strip()

        if len(title) < 15:
            return False

        if len(title.split()) < 3:
            return False

        excluded = [
            r"^merge\b",
            r"^revert\b",
            r"^initial commit",
            r"^first commit",
            r"^update readme",
            r"^update license",
            r"^bump version",
            r"^wip\b"
        ]

        for pattern in excluded:

            if re.search(
                pattern,
                title,
                re.IGNORECASE
            ):
                return False

        return True

    @staticmethod
    def classify_decision(message):

        message = message.lower()

        categories = {
            "security": [
                "security", "authentication",
                "authorization", "permission",
                "vulnerability", "token", "password"
            ],
            "performance": [
                "performance", "cache", "caching",
                "optimize", "latency", "speed"
            ],
            "database": [
                "database", "migration", "schema",
                "mongodb", "postgres", "query"
            ],
            "bug_fix": [
                "fix", "bug", "error", "issue",
                "crash", "incorrect"
            ],
            "refactoring": [
                "refactor", "restructure",
                "cleanup", "simplify"
            ],
            "testing": [
                "test", "coverage", "assert"
            ],
            "feature": [
                "add", "implement", "introduce",
                "support", "feature"
            ]
        }

        for category, keywords in categories.items():

            if any(
                keyword in message
                for keyword in keywords
            ):
                return category

        return "general_change"

    def get_commits(
        self,
        repository,
        scan_limit=50
    ):

        repository = RepositoryCache.normalize_url(
            repository
        )

        owner, repo = repository.split("/")[-2:]

        url = (
            f"https://api.github.com/repos/"
            f"{owner}/{repo}/commits"
        )

        commits = []

        page = 1

        while len(commits) < scan_limit:

            remaining = scan_limit - len(commits)

            batch = self.request(
                url,
                params={
                    "per_page": min(100, remaining),
                    "page": page
                }
            )

            if not batch:
                break

            commits.extend(batch)

            page += 1

        return commits[:scan_limit]

    def build_case(self, repository, commit):

        repository = RepositoryCache.normalize_url(
            repository
        )

        owner, repo = repository.split("/")[-2:]

        sha = commit["sha"]

        message = commit["commit"]["message"]

        if not self.valid_decision(message):
            return None

        # Exclude merge commits and root commits.

        if len(commit.get("parents", [])) != 1:
            return None

        details = self.request(
            f"https://api.github.com/repos/"
            f"{owner}/{repo}/commits/{sha}",
            params={"per_page": 100}
        )

        parent_sha = details["parents"][0]["sha"]

        changed_files = details.get("files", [])

        # Exclude unusually large or potentially
        # incomplete change sets.

        if not changed_files or len(changed_files) > 20:
            return None

        reference_files = []
        newly_created_files = []
        excluded_files = []

        for item in changed_files:

            path = item["filename"]

            status = item["status"]

            if status == "added":

                newly_created_files.append(path)
                continue

            # Renamed files must use their original
            # paths in the pre-change snapshot.

            if status == "renamed":

                path = item.get(
                    "previous_filename",
                    path
                )

            elif status not in (
                "modified",
                "removed",
                "changed"
            ):

                excluded_files.append(path)
                continue

            if self.supported_file(path):

                reference_files.append(path)

            else:

                excluded_files.append(path)

        reference_files = sorted(
            set(reference_files)
        )

        # Evaluate existing-file impact only.

        if not reference_files:
            return None

        if len(reference_files) > 10:
            return None

        decision = message.splitlines()[0].strip()

        case = {
            "id": f"{owner}-{repo}-{sha[:12]}",
            "repository": repository,
            "commit_sha": parent_sha,
            "change_commit_sha": sha,
            "decision": decision,
            "category": self.classify_decision(
                decision
            ),
            "reference_files": reference_files,
            "newly_created_files": sorted(
                set(newly_created_files)
            ),
            "excluded_files": sorted(
                set(excluded_files)
            ),
            "label_source": "github_historical_commit",
            "label_status": "silver_standard",
            "review_status": "pending_manual_review",
            "reference_url": (
                f"{repository}/commit/{sha}"
            ),
            "commit_date": details["commit"][
                "author"
            ]["date"]
        }

        return self.builder.validate_case(case)

    def generate(
        self,
        repository,
        target_cases=10,
        scan_limit=50
    ):

        print(
            "\n[Dataset] Scanning repository:",
            repository,
            flush=True
        )

        commits = self.get_commits(
            repository,
            scan_limit=scan_limit
        )

        print(
            f"[Dataset] Found {len(commits)} commits",
            flush=True
        )

        cases = []

        for commit in commits:

            if len(cases) >= target_cases:
                break

            case = self.build_case(
                repository,
                commit
            )

            if case is None:
                continue

            cases.append(case)

            print(
                f"\n[Dataset] Accepted case {len(cases)}",
                flush=True
            )

            print(
                f"Decision: {case['decision']}",
                flush=True
            )

            print(
                f"Reference files: "
                f"{len(case['reference_files'])}",
                flush=True
            )

            print(
                f"Snapshot: {case['commit_sha'][:12]}",
                flush=True
            )

        return cases

    def append_dataset(self, new_cases):

        existing_cases = self.builder.load_dataset()

        merged = {
            case["id"]: case
            for case in existing_cases
        }

        for case in new_cases:

            # Preserve existing reviewed cases.

            if case["id"] not in merged:
                merged[case["id"]] = case

        return self.builder.save_dataset(
            list(merged.values())
        )


if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("DECIMETH RESEARCH DATASET GENERATOR")
    print("=" * 60)

    repository = input(
        "\nEnter GitHub repository URL: "
    ).strip()

    target = int(
        input("Number of test cases [10]: ").strip()
        or "10"
    )

    scan_limit = int(
        input("Maximum commits to scan [50]: ").strip()
        or "50"
    )

    if target <= 0 or scan_limit <= 0:
        raise ValueError(
            "Target and scan limit must be positive"
        )

    generator = GitHubDatasetGenerator()

    cases = generator.generate(
        repository,
        target_cases=target,
        scan_limit=scan_limit
    )

    if not cases:

        print("\nNo eligible test cases found.")
        print("Try a repository with more commit history.")

    else:

        dataset = generator.append_dataset(cases)

        print("\n" + "=" * 60)
        print("DATASET GENERATION COMPLETED")
        print("=" * 60)

        print(
            f"\nNewly extracted cases: {len(cases)}"
        )

        print(
            json.dumps(
                dataset["statistics"],
                indent=4
            )
        )

        print(
            "\nSaved to:"
            "\nresearch/datasets/benchmark_dataset.json"
        )

        print(
            "\nNOTE: Historical changed-file labels "
            "are silver-standard references and "
            "require manual review."
        )
