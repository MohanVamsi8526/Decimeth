
import json
import time
import traceback
import math
import networkx as nx

from pathlib import Path
from statistics import mean

from core.decision_parser import DecisionParser
from core.repository_retriever import RepositoryRetriever
from core.code_analyzer import CodeAnalyzer
from core.repository_graph_builder import RepositoryGraphBuilder
from core.impact_ranker import ImpactRanker
from core.research_evaluator import ResearchEvaluator

from research.dataset_builder import DatasetBuilder


class BenchmarkRunner:

    METHODS = [
        "BM25",
        "Dense",
        "Hybrid",
        "GraphBaseline",
        "HEIR"
    ]

    METRICS = [
        "precision",
        "recall",
        "f1_score",
        "reciprocal_rank",
        "average_precision",
        "ndcg",
        "recall_at_3",
        "recall_at_5",
        "recall_at_10",
        "execution_seconds"
    ]

    def __init__(
        self,
        retrieval_k=20,
        evaluation_k=10
    ):

        self.dataset_builder = DatasetBuilder()

        self.parser = DecisionParser()
        self.analyzer = CodeAnalyzer()
        self.graph_builder = RepositoryGraphBuilder()
        self.ranker = ImpactRanker()
        self.evaluator = ResearchEvaluator()

        self.retrieval_k = retrieval_k
        self.evaluation_k = evaluation_k

        self.results = []
        self.errors = []

    @staticmethod
    def unique_files(documents):

        paths = [
            document.metadata["file"]
            for document in documents
            if document.metadata.get("file")
        ]

        return list(dict.fromkeys(paths))

    @staticmethod
    def graph_baseline(
        documents,
        graph,
        max_depth=2
    ):

        seeds = BenchmarkRunner.unique_files(
            documents
        )

        scores = {}

        reverse_graph = graph.reverse(copy=False)

        for rank, seed in enumerate(
            seeds, start=1
        ):

            seed_score = 1.0 / rank

            scores[seed] = max(
                scores.get(seed, 0.0),
                seed_score
            )

            if seed not in graph:
                continue

            distances = (
                nx.single_source_shortest_path_length(
                    reverse_graph,
                    seed,
                    cutoff=max_depth
                )
            )

            for target, distance in distances.items():

                if distance == 0:
                    continue

                score = (
                    seed_score * (0.65 ** distance)
                )

                scores[target] = max(
                    scores.get(target, 0.0),
                    score
                )

            for dependency in graph.successors(seed):

                if dependency == seed:
                    continue

                score = seed_score * 0.35

                scores[dependency] = max(
                    scores.get(dependency, 0.0),
                    score
                )

        return sorted(
            scores,
            key=lambda path: (
                -scores[path],
                path
            )
        )

    def evaluate_method(
        self,
        method,
        predicted_files,
        reference_files,
        execution_seconds
    ):

        predicted_files = list(
            dict.fromkeys(predicted_files)
        )[:self.evaluation_k]

        metrics = self.evaluator.evaluate(
            predicted_files,
            reference_files
        )

        # Fixed-cutoff nDCG for fair comparison,
        # including methods returning fewer than K files.

        dcg = sum(
            1 / math.log2(rank + 1)
            for rank, path in enumerate(
                predicted_files, start=1
            )
            if path in reference_files
        )

        ideal_hits = min(
            len(set(reference_files)),
            self.evaluation_k
        )

        idcg = sum(
            1 / math.log2(rank + 1)
            for rank in range(1, ideal_hits + 1)
        )

        metrics["ndcg"] = round(
            dcg / idcg if idcg else 0.0,
            4
        )

        for k in (3, 5, 10):

            metrics[f"recall_at_{k}"] = (
                self.evaluator.recall_at_k(
                    predicted_files,
                    reference_files,
                    k=k
                )
            )

        metrics["execution_seconds"] = round(
            execution_seconds,
            4
        )

        metrics["returned_files"] = len(
            predicted_files
        )

        metrics["evaluation_k"] = self.evaluation_k

        print(
            f"[Benchmark] {method} | "
            f"Precision: {metrics['precision']:.4f} | "
            f"Recall: {metrics['recall']:.4f} | "
            f"F1: {metrics['f1_score']:.4f}",
            flush=True
        )

        return {
            "method": method,
            "predicted_files": predicted_files,
            "reference_files": reference_files,
            "metrics": metrics
        }

    def prepare_case(self, case):

        start = time.perf_counter()

        retriever = RepositoryRetriever()

        files = retriever.load_repository(
            case["repository"],
            commit_sha=case["commit_sha"]
        )

        retriever.build_index()

        analysis = self.analyzer.analyze(files)

        graph = self.graph_builder.build(
            analysis
        )

        parsed_decision = self.parser.parse(
            case["decision"]
        )

        indexed_files = {
            document.metadata["file"]
            for document in retriever.documents
        }

        original_references = sorted(
            set(case["reference_files"])
        )

        eligible_references = sorted(
            set(original_references)
            & indexed_files
        )

        excluded_references = sorted(
            set(original_references)
            - indexed_files
        )

        if not eligible_references:

            raise ValueError(
                "No reference files are indexable "
                "in the historical snapshot"
            )

        return {
            "retriever": retriever,
            "files": files,
            "analysis": analysis,
            "graph": graph,
            "parsed_decision": parsed_decision,
            "reference_files": eligible_references,
            "original_reference_files": original_references,
            "excluded_reference_files": excluded_references,
            "preparation_seconds": round(
                time.perf_counter() - start,
                4
            )
        }

    def run_case(self, case):

        print("\n" + "=" * 65)

        print(
            f"[Benchmark] Case: {case['id']}",
            flush=True
        )

        print(
            f"[Benchmark] Decision: {case['decision']}",
            flush=True
        )

        print("=" * 65)

        case_start = time.perf_counter()

        prepared = self.prepare_case(case)

        retriever = prepared["retriever"]
        graph = prepared["graph"]
        analysis = prepared["analysis"]
        parsed = prepared["parsed_decision"]

        references = prepared["reference_files"]

        method_results = []

        # -------------------------------------
        # Method 1: BM25
        # -------------------------------------

        start = time.perf_counter()

        sparse_documents = retriever.retrieve(
            parsed,
            k=self.retrieval_k,
            mode="sparse"
        )

        sparse_predictions = self.unique_files(
            sparse_documents
        )

        sparse_seconds = time.perf_counter() - start

        method_results.append(
            self.evaluate_method(
                "BM25",
                sparse_predictions,
                references,
                sparse_seconds
            )
        )

        # -------------------------------------
        # Method 2: Dense retrieval
        # -------------------------------------

        start = time.perf_counter()

        dense_documents = retriever.retrieve(
            parsed,
            k=self.retrieval_k,
            mode="dense"
        )

        dense_predictions = self.unique_files(
            dense_documents
        )

        dense_seconds = time.perf_counter() - start

        method_results.append(
            self.evaluate_method(
                "Dense",
                dense_predictions,
                references,
                dense_seconds
            )
        )

        # -------------------------------------
        # Method 3: Hybrid retrieval
        # -------------------------------------

        start = time.perf_counter()

        hybrid_documents = retriever.retrieve(
            parsed,
            k=self.retrieval_k,
            mode="hybrid"
        )

        hybrid_predictions = self.unique_files(
            hybrid_documents
        )

        hybrid_seconds = time.perf_counter() - start

        method_results.append(
            self.evaluate_method(
                "Hybrid",
                hybrid_predictions,
                references,
                hybrid_seconds
            )
        )

        # -------------------------------------
        # Method 4: Graph-based baseline
        # -------------------------------------

        start = time.perf_counter()

        graph_predictions = self.graph_baseline(
            hybrid_documents,
            graph,
            max_depth=2
        )

        graph_seconds = (
            hybrid_seconds
            + time.perf_counter()
            - start
        )

        method_results.append(
            self.evaluate_method(
                "GraphBaseline",
                graph_predictions,
                references,
                graph_seconds
            )
        )

        # -------------------------------------
        # Method 5: Proposed HEIR methodology
        # -------------------------------------

        start = time.perf_counter()

        heir_rankings = self.ranker.rank(
            documents=hybrid_documents,
            graph=graph,
            analysis=analysis,
            max_depth=2,
            top_k=self.evaluation_k
        )

        heir_predictions = [
            item["file"]
            for item in heir_rankings
        ]

        heir_seconds = (
            hybrid_seconds
            + time.perf_counter()
            - start
        )

        heir_result = self.evaluate_method(
            "HEIR",
            heir_predictions,
            references,
            heir_seconds
        )

        heir_result["impact_rankings"] = (
            heir_rankings
        )

        method_results.append(heir_result)

        # -------------------------------------
        # Complete case result
        # -------------------------------------

        return {
            "case_id": case["id"],
            "repository": case["repository"],
            "commit_sha": case["commit_sha"],
            "change_commit_sha": case.get(
                "change_commit_sha"
            ),
            "decision": case["decision"],
            "category": case["category"],
            "label_source": case["label_source"],
            "reference_files": references,
            "original_reference_files": prepared[
                "original_reference_files"
            ],
            "excluded_reference_files": prepared[
                "excluded_reference_files"
            ],
            "repository_statistics": {
                "total_files": len(
                    prepared["files"]
                ),
                "indexed_chunks": len(
                    retriever.documents
                ),
                "graph_nodes": graph.number_of_nodes(),
                "graph_edges": graph.number_of_edges()
            },
            "cache_statistics": (
                retriever.get_cache_statistics()
            ),
            "preparation_seconds": prepared[
                "preparation_seconds"
            ],
            "total_case_seconds": round(
                time.perf_counter() - case_start,
                4
            ),
            "method_results": method_results
        }

    def aggregate_results(self):

        summary = {}

        for method in self.METHODS:

            method_results = [
                result["metrics"]
                for case in self.results
                for result in case["method_results"]
                if result["method"] == method
            ]

            if not method_results:
                continue

            averages = {}

            for metric in self.METRICS:

                values = [
                    result[metric]
                    for result in method_results
                ]

                averages[metric] = round(
                    mean(values),
                    4
                )

            summary[method] = {
                "evaluated_cases": len(
                    method_results
                ),
                "average_metrics": averages
            }

        return summary

    def print_summary(self, summary):

        print("\n" + "=" * 90)
        print("DECIMETH COMPARATIVE BENCHMARK RESULTS")
        print("=" * 90)

        print(
            f"{'Method':<18}"
            f"{'Precision':<12}"
            f"{'Recall':<12}"
            f"{'F1':<12}"
            f"{'MRR':<12}"
            f"{'nDCG':<12}"
        )

        print("-" * 90)

        for method, result in summary.items():

            metrics = result["average_metrics"]

            print(
                f"{method:<18}"
                f"{metrics['precision']:<12.4f}"
                f"{metrics['recall']:<12.4f}"
                f"{metrics['f1_score']:<12.4f}"
                f"{metrics['reciprocal_rank']:<12.4f}"
                f"{metrics['ndcg']:<12.4f}"
            )

        print("=" * 90)

    def run(self, max_cases=None):

        self.results = []
        self.errors = []

        cases = self.dataset_builder.load_dataset()

        if max_cases is not None:

            cases = cases[:max_cases]

        if not cases:

            raise ValueError(
                "Benchmark dataset is empty"
            )

        start = time.perf_counter()

        for index, case in enumerate(
            cases, start=1
        ):

            print(
                f"\n[Benchmark] Processing "
                f"{index}/{len(cases)}",
                flush=True
            )

            try:

                result = self.run_case(case)

                self.results.append(result)

            except Exception as error:

                self.errors.append({
                    "case_id": case["id"],
                    "error": str(error),
                    "traceback": traceback.format_exc()
                })

                print(
                    f"[Benchmark] Case failed: {error}",
                    flush=True
                )

        summary = self.aggregate_results()

        report = {
            "framework": "Decimeth V2.0",
            "experiment": (
                "Comparative Engineering Impact Ranking"
            ),
            "experiment_status": (
                "completed"
                if self.results and not self.errors
                else "partial"
                if self.results
                else "failed"
            ),
            "configuration": {
                "retrieval_k": self.retrieval_k,
                "evaluation_k": self.evaluation_k,
                "dependency_depth": 2,
                "ranking_weights": self.ranker.weights,
                "methods": self.METHODS,
                "aggregation": "macro_average"
            },
            "dataset_statistics": {
                "total_cases": len(cases),
                "successful_cases": len(self.results),
                "failed_cases": len(self.errors)
            },
            "summary": summary,
            "case_results": self.results,
            "errors": self.errors,
            "total_execution_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Historical changed files are silver-standard labels.",
                "Only indexable existing files are evaluated.",
                "Excluded reference files are recorded per case.",
                "The initial dataset is a pilot experiment.",
                "HEIR weights are heuristic.",
                "GraphBaseline uses hybrid retrieval seeds.",
                "All methods share the same parsed decision.",
                "Method latency excludes shared preparation.",
                "Graph and HEIR latency include shared hybrid retrieval time.",
                "Results do not establish statistical superiority."
            ]
        }

        self.print_summary(summary)

        return report

    @staticmethod
    def save_results(
        report,
        output_path=(
            "research/results/benchmark_results.json"
        )
    ):

        path = Path(output_path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        path.write_text(
            json.dumps(
                report,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        print(
            f"\n[Benchmark] Results saved to {path}",
            flush=True
        )


if __name__ == "__main__":

    runner = BenchmarkRunner()

    report = runner.run()

    runner.save_results(report)

    print(
        "\nComparative benchmark execution completed."
    )
