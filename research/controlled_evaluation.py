import argparse
import csv
import io
import json
import re
import subprocess
import tempfile
import time
import zipfile

from collections import defaultdict
from datetime import datetime
from pathlib import Path, PurePosixPath

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

from core.embedding_provider import get_embeddings
from core.hybrid_retriever import HybridRetriever
from core.code_analyzer import CodeAnalyzer
from core.repository_graph_builder import RepositoryGraphBuilder
from core.impact_ranker import ImpactRanker

from research.final_research import (
    calculate_metrics,
    SOURCE_EXTENSIONS,
    unique
)


ROOT = Path(__file__).resolve().parent

DATASET = (
    ROOT / "datasets" / "expanded_dataset_candidates.json"
)

IGNORED = {
    ".git", "node_modules", ".venv",
    "venv", "dist", "build", "vendor",
    "__pycache__"
}


def git(repo, *args, binary=False):

    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=True,
        timeout=120
    )

    if binary:

        return result.stdout

    return result.stdout.decode(
        "utf-8",
        errors="replace"
    ).strip()


def clone_repository(url, path):

    if not re.fullmatch(
        r"https://github\.com/[\w.-]+/[\w.-]+",
        url
    ):

        raise ValueError("Invalid repository URL")


    subprocess.run(
        [
            "git", "clone",
            "--filter=blob:none",
            "--no-checkout",
            "--quiet",
            url,
            str(path)
        ],
        check=True,
        timeout=120
    )


# ==========================================
# HISTORICAL SNAPSHOT LOADING
# ==========================================

def load_snapshot(repo, commit):

    archive = git(
        repo,
        "archive",
        "--format=zip",
        commit,
        binary=True
    )

    files = {}


    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:

        for item in zipped.infolist():

            if item.is_dir():

                continue

            path = PurePosixPath(item.filename)

            if any(part in IGNORED for part in path.parts):

                continue

            if path.suffix.lower() not in SOURCE_EXTENSIONS:

                continue

            if item.file_size > 100_000:

                continue


            content = zipped.read(item).decode(
                "utf-8",
                errors="replace"
            )

            if content.strip():

                files[str(path)] = content


    if not files:

        raise ValueError("No supported source files were loaded")

    return files


def build_documents(files, max_chunks):

    documents = []


    for path, content in sorted(files.items()):

        lines = content.splitlines()

        for start in range(0, len(lines), 50):

            end = min(start + 60, len(lines))

            chunk = "\n".join(lines[start:end])

            if not chunk.strip():

                continue


            documents.append(

                Document(

                    page_content=f"File: {path}\n{chunk}",

                    metadata={
                        "file": path,
                        "start_line": start + 1,
                        "end_line": end
                    }

                )

            )


            if len(documents) > max_chunks:

                raise ValueError(

                    f"Snapshot exceeds {max_chunks} chunks. "

                    "Increase --max-chunks to evaluate this case."

                )


            if end == len(lines):

                break


    return documents


# ==========================================
# SHARED RETRIEVAL
# ==========================================

def retrieve_shared(documents, embeddings, query, candidates):

    vector_store = FAISS.from_documents(

        documents,

        embeddings

    )


    hybrid = HybridRetriever(

        documents=documents,

        vector_store=vector_store,

        rrf_constant=60,

        dense_weight=1.0,

        sparse_weight=1.0

    )


    dense = hybrid.dense_search(

        query,

        k=candidates

    )


    sparse = hybrid.sparse_search(

        query,

        k=candidates

    )


    fused = hybrid.reciprocal_rank_fusion(

        dense,

        sparse

    )[:candidates]


    enhanced = []


    for item in fused:

        doc = item["document"]

        enhanced.append(

            Document(

                page_content=doc.page_content,

                metadata={

                    **doc.metadata,

                    "rrf_score": item["rrf_score"]

                }

            )

        )


    return {

        "BM25": unique([

            item["document"].metadata["file"]

            for item in sparse

        ]),

        "Dense": unique([

            item["document"].metadata["file"]

            for item in dense

        ]),

        "Hybrid": unique([

            doc.metadata["file"]

            for doc in enhanced

        ]),

        "documents": enhanced

    }


# ==========================================
# CONTROLLED HEIR ABLATION
# ==========================================

def rank_configuration(

    documents,

    graph,

    analysis,

    files,

    weights,

    k

):

    ranker = ImpactRanker()

    ranker.weights = weights.copy()


    ranking = ranker.rank(

        documents=documents,

        graph=graph,

        analysis=analysis,

        max_depth=2,

        top_k=len(files) + graph.number_of_nodes()

    )


    return unique([

        item["file"]

        for item in ranking

        if item["file"] in files

        and item["impact_score"] > 0

    ])[:k]


def evaluate_case(case, repo, embeddings, args):

    parent = case["commit_sha"]

    target = case["target_commit_sha"]


    actual_parent = git(

        repo,

        "rev-parse",

        f"{target}^1"

    )


    if actual_parent != parent:

        raise ValueError("Historical parent SHA mismatch")


    actual_changes = git(

        repo,

        "diff",

        "--name-only",

        "--no-renames",

        "--diff-filter=MDT",

        parent,

        target

    ).splitlines()


    reference = unique(case["reference_files"])


    actual_source_changes = {

        filename

        for filename in unique(actual_changes)

        if Path(filename).suffix.lower()

        in SOURCE_EXTENSIONS

    }


    if set(reference) != actual_source_changes:

        raise ValueError("Reference files do not match Git diff")


    # Analyze ONLY the pre-change snapshot.

    files = load_snapshot(repo, parent)


    documents = build_documents(

        files,

        args.max_chunks

    )


    print(

        f"Snapshot: {parent[:12]} | "

        f"{len(files)} files | "

        f"{len(documents)} chunks",

        flush=True

    )


    # Use identical deterministic input for all methods.

    query = case["decision"]


    start = time.perf_counter()


    retrieved = retrieve_shared(

        documents,

        embeddings,

        query,

        args.candidates

    )


    analyzer = CodeAnalyzer()

    analysis = analyzer.analyze(files)


    builder = RepositoryGraphBuilder()

    graph = builder.build(analysis)


    base = {

        "retrieval": 0.50,

        "dependency": 0.35,

        "static": 0.15

    }


    configurations = {

        "Full_HEIR": base,

        "Without_Static": {

            **base,

            "static": 0.0

        },

        "Without_Dependency": {

            **base,

            "dependency": 0.0

        },

        "Retrieval_Only": {

            "retrieval": 1.0,

            "dependency": 0.0,

            "static": 0.0

        },

        "Dependency_Only": {

            "retrieval": 0.0,

            "dependency": 1.0,

            "static": 0.0

        }

    }


    rankings = {}


    for name, weights in configurations.items():

        rankings[name] = rank_configuration(

            retrieved["documents"],

            graph,

            analysis,

            files,

            weights,

            args.k

        )


    # Reuse the SAME full HEIR ranking.

    benchmarks = {

        "BM25": retrieved["BM25"][:args.k],

        "Dense": retrieved["Dense"][:args.k],

        "Hybrid": retrieved["Hybrid"][:args.k],

        "HEIR": rankings["Full_HEIR"]

    }


    elapsed = round(

        time.perf_counter() - start,

        3

    )


    records = []


    for experiment, methods in [

        ("benchmark", benchmarks),

        ("ablation", rankings)

    ]:

        for method, predicted in methods.items():

            record = {

                "experiment": experiment,

                "method": method,

                "case_id": case["case_id"],

                "repository": case["repository"],

                "commit_sha": parent,

                "target_commit_sha": target,

                "decision": query,

                "k": args.k,

                "reference_files": reference,

                "predicted_files": predicted,

                "unindexed_reference_files": [

                    path for path in reference

                    if path not in files

                ],

                "shared_execution_seconds": elapsed,

                **calculate_metrics(

                    predicted,

                    reference,

                    args.k

                )

            }

            records.append(record)


    return records


# ==========================================
# RESULT EXPORT
# ==========================================

def save_results(output, records, failures, args):

    groups = defaultdict(list)


    for row in records:

        groups[

            (row["experiment"], row["method"])

        ].append(row)


    metrics = [

        "precision_at_k",

        "recall_at_k",

        "f1_at_k",

        "rr_at_k",

        "ap_at_k",

        "ndcg_at_k"

    ]


    summary = []


    for (experiment, method), rows in groups.items():

        summary.append({

            "experiment": experiment,

            "method": method,

            "evaluated_cases": len(rows),

            "k": args.k,

            **{

                metric: round(

                    sum(row[metric] for row in rows)

                    / len(rows),

                    4

                )

                for metric in metrics

            }

        })


    with (output / "controlled_results.json").open(

        "w",

        encoding="utf-8"

    ) as file:

        json.dump({

            "evaluation_type": "exploratory_controlled_evaluation",

            "k": args.k,

            "chunk_candidates": args.candidates,

            "max_chunks": args.max_chunks,

            "summary": summary,

            "records": records,

            "failures": failures,

            "limitations": [

                "Candidate decisions come from historical commit messages.",

                "Changed files are proxy labels.",

                "Candidate cases require semantic review.",

                "Only supported existing source files are indexed.",

                "Execution time is shared per case, not individual method latency."

            ]

        }, file, indent=2)


    if summary:

        with (output / "controlled_summary.csv").open(

            "w",

            encoding="utf-8",

            newline=""

        ) as file:

            writer = csv.DictWriter(

                file,

                fieldnames=list(summary[0].keys())

            )

            writer.writeheader()

            writer.writerows(summary)


    return summary


# ==========================================
# MAIN EXECUTION
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--limit", type=int, default=2)

    parser.add_argument("--k", type=int, default=10)

    parser.add_argument("--candidates", type=int, default=30)

    parser.add_argument("--max-chunks", type=int, default=1500)

    args = parser.parse_args()


    if min(

        args.limit,

        args.k,

        args.candidates,

        args.max_chunks

    ) < 1:

        parser.error("All limits must be positive")


    data = json.loads(

        DATASET.read_text(encoding="utf-8")

    )


    # Select cases across repositories in round-robin order.

    grouped = defaultdict(list)


    for case in data["cases"]:

        grouped[case["repository"]].append(case)


    cases = []


    while len(cases) < args.limit and any(grouped.values()):

        for repo_cases in grouped.values():

            if repo_cases and len(cases) < args.limit:

                cases.append(repo_cases.pop(0))


    output = (

        ROOT

        / "controlled_results"

        / datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    )

    output.mkdir(parents=True, exist_ok=True)


    print("CONTROLLED RESEARCH EVALUATION", flush=True)

    print("Selected cases:", len(cases), flush=True)

    print("Results directory:", output, flush=True)


    records = []

    failures = []

    embeddings = get_embeddings()


    with tempfile.TemporaryDirectory() as temp:

        repositories = {}


        for index, case in enumerate(cases, start=1):

            print(

                f"\nCASE {index}/{len(cases)}: "

                f"{case['decision']}",

                flush=True

            )


            try:

                url = case["repository"]


                if url not in repositories:

                    repo_path = Path(temp) / f"repo_{index}"

                    clone_repository(url, repo_path)

                    repositories[url] = repo_path


                result = evaluate_case(

                    case,

                    repositories[url],

                    embeddings,

                    args

                )

                records.extend(result)


                print("Case completed successfully", flush=True)


            except Exception as error:

                failures.append({

                    "case_id": case["case_id"],

                    "error": str(error)

                })

                print(f"Case failed: {error}", flush=True)


            # Save progress after every attempted case.

            save_results(

                output,

                records,

                failures,

                args

            )


    summary = save_results(

        output,

        records,

        failures,

        args

    )


    print("\nFINAL CONTROLLED RESULTS")


    for row in summary:

        print(

            f"{row['experiment']:10} "

            f"{row['method']:22} "

            f"F1={row['f1_at_k']:.4f} "

            f"nDCG={row['ndcg_at_k']:.4f}"

        )


    print("Failed cases:", len(failures))

    print("Saved results:", output)


if __name__ == "__main__":

    main()