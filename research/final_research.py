import argparse
import csv
import json
import math
import re
import subprocess
import tempfile

from collections import defaultdict
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent

DATASETS = ROOT / "datasets"
RESULTS = ROOT / "results"

DATASETS.mkdir(exist_ok=True)
RESULTS.mkdir(exist_ok=True)


SOURCE_EXTENSIONS = {
    ".py", ".js", ".jsx",
    ".ts", ".tsx", ".java",
    ".go", ".rs", ".cpp",
    ".c", ".h", ".cs",
    ".rb", ".php", ".vue",
    ".kt", ".swift"
}


def normalize_path(value):

    return str(value).strip().replace("\\", "/")


def unique(values):

    return list(dict.fromkeys(
        normalize_path(value)
        for value in values
        if value
    ))


def git(repo, *args):

    completed = subprocess.run(

        ["git", "-C", str(repo), *args],

        capture_output=True,

        text=True,

        encoding="utf-8",

        errors="replace",

        timeout=90,

        check=True

    )

    return completed.stdout


# ==========================================
# FEATURE 1: HISTORICAL DATASET EXPANSION
# ==========================================

def generate_dataset(repositories, limit, scan):

    cases = []

    existing_ids = set()

    previous_results = RESULTS / "benchmark_case_results.csv"

    if previous_results.exists():

        with previous_results.open(
            encoding="utf-8-sig"
        ) as file:

            existing_ids = {

                row.get("case_id")

                for row in csv.DictReader(file)

            }


    for url in repositories:

        url = url.rstrip("/")

        if not re.fullmatch(
            r"https://github\.com/[\w.-]+/[\w.-]+",
            url
        ):

            print(f"Skipping invalid GitHub URL: {url}")

            continue


        slug = url.split("github.com/")[1]
        slug = slug.replace("/", "-").lower()


        with tempfile.TemporaryDirectory() as temp:

            repository = Path(temp) / "repository"

            print(f"\nReading Git history: {url}")


            try:

                subprocess.run(

                    [
                        "git",
                        "clone",
                        "--filter=blob:none",
                        "--no-checkout",
                        "--quiet",
                        url,
                        str(repository)
                    ],

                    check=True,

                    timeout=120

                )

            except (
                subprocess.CalledProcessError,
                subprocess.TimeoutExpired
            ):

                print("Repository clone failed or timed out.")

                continue


            commits = git(

                repository,

                "log",

                "--no-merges",

                f"--max-count={scan}",

                "--format=%H"

            ).splitlines()


            count = 0


            for target in commits:

                if count >= limit:

                    break


                case_id = f"{slug}-{target[:12]}"


                if case_id in existing_ids:

                    continue


                try:

                    parent = git(

                        repository,

                        "rev-parse",

                        f"{target}^1"

                    ).strip()

                except subprocess.CalledProcessError:

                    continue


                decision = git(

                    repository,

                    "show",

                    "-s",

                    "--format=%s",

                    target

                ).strip()


                # Skip very vague commit subjects.

                if len(decision.split()) < 4:

                    continue


                if decision.lower() in {

                    "added all files",

                    "updated all files",

                    "initial project setup",

                    "updated the code"

                }:

                    continue


                files = git(

                    repository,

                    "diff",

                    "--name-only",

                    "-z",

                    "--no-renames",

                    "--diff-filter=MDT",

                    parent,

                    target

                ).split("\0")


                references = unique([

                    file

                    for file in files

                    if Path(file).suffix.lower()

                    in SOURCE_EXTENSIONS

                ])


                # Keep manageable existing-file changes.

                if not 2 <= len(references) <= 20:

                    continue


                # Avoid explicit full-path label leakage.

                if any(

                    "/" in path and

                    path.lower() in decision.lower()

                    for path in references

                ):

                    continue


                cases.append({

                    "case_id": case_id,

                    "repository": url,

                    "commit_sha": parent,

                    "target_commit_sha": target,

                    "decision": decision,

                    "category": "historical_change",

                    "reference_files": references,

                    "label_source": "git_diff_existing_source_files",

                    "review_required": True

                })


                count += 1

                existing_ids.add(case_id)


                print(

                    f"Case {count}: {decision}"

                    f" | {len(references)} reference files"

                )


            print(f"Generated {count} cases from {url}")


    output = DATASETS / "expanded_dataset_candidates.json"


    with output.open("w", encoding="utf-8") as file:

        json.dump({

            "generated_at": datetime.now().isoformat(),

            "total_cases": len(cases),

            "label_method": "Historical Git diff",

            "review_required": True,

            "limitations": [

                "Commit subjects are decision proxies.",

                "Changed files are incomplete impact labels.",

                "Added files are excluded from this existing-file evaluation.",

                "Manual case review is required before benchmarking."

            ],

            "cases": cases

        }, file, indent=2)


    print("\nDATASET GENERATION COMPLETE")

    print("Candidate cases:", len(cases))

    print("Saved to:", output)


# ==========================================
# FEATURE 2: STANDARDIZED METRICS
# ==========================================

def calculate_metrics(predicted, reference, k):

    ranked = unique(predicted)[:k]

    actual = set(unique(reference))

    hits = 0

    reciprocal_rank = 0

    average_precision = 0

    dcg = 0


    for index, path in enumerate(ranked, start=1):

        if path in actual:

            hits += 1

            if reciprocal_rank == 0:

                reciprocal_rank = 1 / index

            average_precision += hits / index

            dcg += 1 / math.log2(index + 1)


    precision = hits / k

    recall = hits / len(actual) if actual else 0

    f1 = (

        2 * precision * recall / (precision + recall)

        if precision + recall else 0

    )


    ideal_count = min(k, len(actual))

    ideal_dcg = sum(

        1 / math.log2(index + 1)

        for index in range(1, ideal_count + 1)

    )


    return {

        "precision_at_k": round(precision, 4),

        "recall_at_k": round(recall, 4),

        "f1_at_k": round(f1, 4),

        "rr_at_k": round(reciprocal_rank, 4),

        "ap_at_k": round(

            average_precision / ideal_count

            if ideal_count else 0, 4

        ),

        "ndcg_at_k": round(

            dcg / ideal_dcg

            if ideal_dcg else 0, 4

        )

    }


def read_experiment(filename, source, k):

    records = []

    path = RESULTS / filename


    with path.open(encoding="utf-8-sig") as file:

        for row in csv.DictReader(file):

            predicted = json.loads(

                row.get("predicted_files") or "[]"

            )

            reference = json.loads(

                row.get("reference_files") or "[]"

            )

            if not reference:

                continue


            records.append({

                "source": source,

                "case_id": row["case_id"],

                "repository": row["repository"],

                "commit_sha": row["commit_sha"],

                "decision": row["decision"],

                "method": row["method"],

                "k": k,

                "predicted_files": unique(predicted)[:k],

                "reference_files": unique(reference),

                **calculate_metrics(predicted, reference, k)

            })


    return records


def audit_experiments(k):

    benchmark = read_experiment(

        "benchmark_case_results.csv",

        "benchmark",

        k

    )


    ablation = read_experiment(

        "ablation_case_results.csv",

        "ablation",

        k

    )


    records = benchmark + ablation

    groups = defaultdict(list)


    for record in records:

        key = (

            record["source"],

            record["method"]

        )

        groups[key].append(record)


    metric_names = [

        "precision_at_k",

        "recall_at_k",

        "f1_at_k",

        "rr_at_k",

        "ap_at_k",

        "ndcg_at_k"

    ]


    summary = []


    for (source, method), rows in groups.items():

        summary.append({

            "experiment": source,

            "method": method,

            "evaluated_cases": len(rows),

            "k": k,

            **{

                metric: round(

                    sum(row[metric] for row in rows)

                    / len(rows),

                    4

                )

                for metric in metric_names

            }

        })


    benchmark_heir = {

        row["case_id"]: row

        for row in benchmark

        if row["method"] == "HEIR"

    }


    full_heir = {

        row["case_id"]: row

        for row in ablation

        if row["method"] == "Full_HEIR"

    }


    comparisons = []


    for case_id in sorted(

        benchmark_heir.keys() & full_heir.keys()

    ):

        first = benchmark_heir[case_id]

        second = full_heir[case_id]


        matched_inputs = (

            first["repository"] == second["repository"]

            and first["commit_sha"] == second["commit_sha"]

            and first["decision"] == second["decision"]

            and set(first["reference_files"])

            == set(second["reference_files"])

        )


        identical_predictions = (

            first["predicted_files"]

            == second["predicted_files"]

        )


        comparisons.append({

            "case_id": case_id,

            "matched_recorded_inputs": matched_inputs,

            "identical_ranked_predictions": identical_predictions,

            "benchmark_f1": first["f1_at_k"],

            "ablation_f1": second["f1_at_k"],

            "benchmark_ndcg": first["ndcg_at_k"],

            "ablation_ndcg": second["ndcg_at_k"]

        })


    csv_output = RESULTS / "standardized_metrics.csv"


    if summary:

        with csv_output.open(

            "w",

            newline="",

            encoding="utf-8"

        ) as file:

            writer = csv.DictWriter(

                file,

                fieldnames=list(summary[0].keys())

            )

            writer.writeheader()

            writer.writerows(summary)


    output = RESULTS / "research_consistency_audit.json"


    with output.open("w", encoding="utf-8") as file:

        json.dump({

            "generated_at": datetime.now().isoformat(),

            "evaluation_k": k,

            "summary": summary,

            "heir_consistency_checks": comparisons,

            "limitations": [

                "Metrics are recalculated from saved predictions.",

                "This audit does not rerun the ranking pipeline.",

                "Matching recorded inputs do not establish identical runtime configurations.",

                "Historical changed files are proxy labels."

            ]

        }, file, indent=2)


    print("\nSTANDARDIZED RESEARCH METRICS")

    print("=" * 70)


    for row in summary:

        print(

            f"{row['experiment']:10} "

            f"{row['method']:22} "

            f"F1={row['f1_at_k']:.4f} "

            f"nDCG={row['ndcg_at_k']:.4f}"

        )


    print("\nHEIR CONSISTENCY AUDIT")

    for comparison in comparisons:

        print(

            comparison["case_id"],

            "| Inputs matched:",

            comparison["matched_recorded_inputs"],

            "| Predictions identical:",

            comparison["identical_ranked_predictions"]

        )


    print("\nSaved:", csv_output)

    print("Saved:", output)


# ==========================================
# COMMAND-LINE INTERFACE
# ==========================================

def main():

    parser = argparse.ArgumentParser(

        description="Decimeth Research Evaluation Tools"

    )

    commands = parser.add_subparsers(

        dest="command",

        required=True

    )


    expand = commands.add_parser("expand")

    expand.add_argument("--repo", action="append", required=True)

    expand.add_argument("--limit", type=int, default=10)

    expand.add_argument("--scan", type=int, default=100)


    audit = commands.add_parser("audit")

    audit.add_argument("--k", type=int, default=10)


    args = parser.parse_args()


    if args.command == "expand":

        if args.limit < 1 or args.scan < 1:

            parser.error("Limit and scan must be positive.")

        generate_dataset(

            args.repo,

            args.limit,

            args.scan

        )


    elif args.command == "audit":

        if args.k < 1:

            parser.error("K must be positive.")

        audit_experiments(args.k)


if __name__ == "__main__":

    main()