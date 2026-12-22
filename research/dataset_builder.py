
import json
import re
from pathlib import Path
from urllib.parse import urlparse
from collections import Counter


class DatasetBuilder:

    REQUIRED_FIELDS = {
        "id",
        "repository",
        "commit_sha",
        "decision",
        "reference_files",
        "category",
        "label_source"
    }

    def __init__(
        self,
        dataset_path="research/datasets/benchmark_dataset.json"
    ):
        self.dataset_path = Path(dataset_path)

    @staticmethod
    def validate_repository(url):
        if not isinstance(url, str):
            return False

        parsed = urlparse(url)

        parts = [
            part for part in parsed.path.split("/")
            if part
        ]

        return (
            parsed.scheme == "https"
            and parsed.netloc.lower() == "github.com"
            and len(parts) == 2
            and not parsed.query
            and not parsed.fragment
        )

    @staticmethod
    def normalize_path(path):
        return path.strip().replace("\\", "/")

    def validate_case(self, case):

        if not isinstance(case, dict):
            raise ValueError("Each test case must be an object")

        missing = self.REQUIRED_FIELDS - case.keys()

        if missing:
            raise ValueError(
                f"Missing required fields: {sorted(missing)}"
            )

        case_id = case["id"]

        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("Invalid test case ID")

        if not self.validate_repository(case["repository"]):
            raise ValueError(
                f"{case_id}: Invalid GitHub repository URL"
            )

        commit_sha = case["commit_sha"]

        if not isinstance(commit_sha, str) or not re.fullmatch(
            r"[a-fA-F0-9]{40}", commit_sha
        ):
            raise ValueError(
                f"{case_id}: Full commit SHA required"
            )

        for field in ["decision", "category", "label_source"]:
            if (
                not isinstance(case[field], str)
                or not case[field].strip()
            ):
                raise ValueError(
                    f"{case_id}: Invalid {field}"
                )

        reference_files = case["reference_files"]

        if (
            not isinstance(reference_files, list)
            or not reference_files
        ):
            raise ValueError(
                f"{case_id}: Reference files are required"
            )

        normalized_files = []

        for path in reference_files:

            if not isinstance(path, str):
                raise ValueError(
                    f"{case_id}: Invalid reference file"
                )

            path = self.normalize_path(path)

            if (
                not path
                or path.startswith("/")
                or ".." in path.split("/")
                or ":" in path
            ):
                raise ValueError(
                    f"{case_id}: Invalid file path {path}"
                )

            normalized_files.append(path)

        case["reference_files"] = sorted(
            set(normalized_files)
        )

        case["commit_sha"] = commit_sha.lower()

        return case

    def load_dataset(self):

        if not self.dataset_path.exists():
            raise FileNotFoundError(
                f"Dataset not found: {self.dataset_path}"
            )

        with open(
            self.dataset_path,
            "r",
            encoding="utf-8"
        ) as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Dataset must be a JSON object")

        cases = data.get("test_cases", [])

        if not isinstance(cases, list):
            raise ValueError("test_cases must be a list")

        validated_cases = []
        seen_ids = set()

        for case in cases:

            validated = self.validate_case(case)

            if validated["id"] in seen_ids:
                raise ValueError(
                    f"Duplicate ID: {validated['id']}"
                )

            seen_ids.add(validated["id"])
            validated_cases.append(validated)

        return validated_cases

    def get_statistics(self, cases):

        repositories = {
            case["repository"] for case in cases
        }

        snapshots = {
            (
                case["repository"],
                case["commit_sha"]
            )
            for case in cases
        }

        categories = Counter(
            case["category"] for case in cases
        )

        label_sources = Counter(
            case["label_source"] for case in cases
        )

        total_references = sum(
            len(case["reference_files"])
            for case in cases
        )

        return {
            "total_test_cases": len(cases),
            "total_repositories": len(repositories),
            "total_repository_snapshots": len(snapshots),
            "categories": dict(categories),
            "label_sources": dict(label_sources),
            "total_reference_files": total_references,
            "average_reference_files": round(
                total_references / len(cases), 2
            ) if cases else 0,
            "evaluation_ready": bool(cases)
        }

    def save_dataset(self, cases):

        validated_cases = []
        seen_ids = set()

        for case in cases:

            validated = self.validate_case(case)

            if validated["id"] in seen_ids:
                raise ValueError(
                    f"Duplicate ID: {validated['id']}"
                )

            seen_ids.add(validated["id"])
            validated_cases.append(validated)

        dataset = {
            "dataset_name": "Decimeth Engineering Impact Benchmark",
            "version": "1.0",
            "description": (
                "Commit-specific engineering decisions "
                "with independently established reference files."
            ),
            "statistics": self.get_statistics(
                validated_cases
            ),
            "test_cases": validated_cases
        }

        self.dataset_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            self.dataset_path,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(dataset, file, indent=4)

        return dataset


if __name__ == "__main__":

    builder = DatasetBuilder()

    cases = builder.load_dataset()

    statistics = builder.get_statistics(cases)

    print("\nDECIMETH RESEARCH DATASET")
    print("=" * 50)

    print(json.dumps(statistics, indent=4))

    if not cases:
        print("\nDataset initialized.")
        print("Reference-labeled test cases are pending.")
    else:
        print("\nDataset validation successful.")
