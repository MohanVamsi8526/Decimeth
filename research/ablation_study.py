
import json
import time
import traceback

from pathlib import Path
from statistics import mean

from core.impact_ranker import ImpactRanker
from research.benchmark_runner import BenchmarkRunner


class AblationStudy:

    CONFIGURATIONS = {
        "Full_HEIR": {
            "retrieval": 0.50,
            "dependency": 0.35,
            "static": 0.15
        },
        "Without_Static": {
            "retrieval": 0.50,
            "dependency": 0.35,
            "static": 0.0
        },
        "Without_Dependency": {
            "retrieval": 0.50,
            "dependency": 0.0,
            "static": 0.15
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

    def __init__(
        self,
        retrieval_k=20,
        evaluation_k=10
    ):

        self.runner = BenchmarkRunner(
            retrieval_k=retrieval_k,
            evaluation_k=evaluation_k
        )

        self.retrieval_k = retrieval_k
        self.evaluation_k = evaluation_k

        self.results = []
        self.errors = []

    @staticmethod
    def normalize_weights(weights):

        total = sum(weights.values())

        if total <= 0:
            raise ValueError(
                "Ranking weights must have a positive sum"
            )

        return {
            key: value / total
            for key, value in weights.items()
        }

    def run_configuration(
        self,
        name,
        weights,
        documents,
        graph,
        analysis,
        references,
        hybrid_seconds
    ):

        start = time.perf_counter()

        normalized_weights = (
            self.normalize_weights(weights)
        )

        ranker = ImpactRanker()

        ranker.weights = normalized_weights

        # Generate the full candidate pool before
        # removing candidates from disabled components.

        rankings = ranker.rank(
            documents=documents,
            graph=graph,
            analysis=analysis,
            max_depth=2,
            top_k=(
                graph.number_of_nodes()
                + len(documents)
            )
        )

        # Without dependency expansion, only
        # directly retrieved files remain eligible.

        if normalized_weights["dependency"] == 0:

            rankings = [
                item
                for item in rankings
                if item["signals"][
                    "retrieval_relevance"
                ] > 0
            ]

        # Dependency-only evaluates graph-supported
        # candidates, using retrieval solely as seeds.

        if normalized_weights["retrieval"] == 0:

            rankings = [
                item
                for item in rankings
                if item["signals"][
                    "dependency_relevance"
                ] > 0
            ]

        rankings = rankings[:self.evaluation_k]

        for rank, item in enumerate(
            rankings, start=1
        ):

            item["rank"] = rank

        predictions = [
            item["file"]
            for item in rankings
        ]

        execution_seconds = (
            hybrid_seconds
            + time.perf_counter()
            - start
        )

        result = self.runner.evaluate_method(
            name,
            predictions,
            references,
            execution_seconds
        )

        result["weights"] = normalized_weights

        result["impact_rankings"] = rankings

        return result

    def run_case(self, case):

        print("\n" + "=" * 65)

        print(
            f"[Ablation] Case: {case['id']}",
            flush=True
        )

        print(
            f"[Ablation] Decision: {case['decision']}",
            flush=True
        )

        print("=" * 65)

        case_start = time.perf_counter()

        prepared = self.runner.prepare_case(
            case
        )

        retriever = prepared["retriever"]
        graph = prepared["graph"]
        analysis = prepared["analysis"]
        parsed = prepared["parsed_decision"]

        references = prepared[
            "reference_files"
        ]

        # Reuse identical hybrid retrieval results
        # for every ablation configuration.

        start = time.perf_counter()

        documents = retriever.retrieve(
            parsed,
            k=self.retrieval_k,
            mode="hybrid"
        )

        hybrid_seconds = (
            time.perf_counter() - start
        )

        configurations = []

        for name, weights in (
            self.CONFIGURATIONS.items()
        ):

            result = self.run_configuration(
                name=name,
                weights=weights,
                documents=documents,
                graph=graph,
                analysis=analysis,
                references=references,
                hybrid_seconds=hybrid_seconds
            )

            configurations.append(result)

        return {
            "case_id": case["id"],
            "repository": case["repository"],
            "commit_sha": case["commit_sha"],
            "decision": case["decision"],
            "category": case["category"],
            "reference_files": references,
            "excluded_reference_files": prepared[
                "excluded_reference_files"
            ],
            "configuration_results": configurations,
            "preparation_seconds": prepared[
                "preparation_seconds"
            ],
            "total_case_seconds": round(
                time.perf_counter() - case_start,
                4
            )
        }

    def aggregate_results(self):

        summary = {}

        for name in self.CONFIGURATIONS:

            results = [
                result["metrics"]
                for case in self.results
                for result in case[
                    "configuration_results"
                ]
                if result["method"] == name
            ]

            if not results:
                continue

            averages = {}

            for metric in self.runner.METRICS:

                averages[metric] = round(
                    mean(
                        result[metric]
                        for result in results
                    ),
                    4
                )

            summary[name] = {
                "evaluated_cases": len(results),
                "weights": self.normalize_weights(
                    self.CONFIGURATIONS[name]
                ),
                "average_metrics": averages
            }

        return summary

    @staticmethod
    def calculate_component_effects(summary):

        if "Full_HEIR" not in summary:
            return {}

        full_metrics = summary[
            "Full_HEIR"
        ]["average_metrics"]

        effects = {}

        for name, result in summary.items():

            if name == "Full_HEIR":
                continue

            metrics = result["average_metrics"]

            effects[name] = {
                "precision_difference": round(
                    full_metrics["precision"]
                    - metrics["precision"],
                    4
                ),
                "recall_difference": round(
                    full_metrics["recall"]
                    - metrics["recall"],
                    4
                ),
                "f1_difference": round(
                    full_metrics["f1_score"]
                    - metrics["f1_score"],
                    4
                ),
                "ndcg_difference": round(
                    full_metrics["ndcg"]
                    - metrics["ndcg"],
                    4
                )
            }

        return effects

    @staticmethod
    def print_summary(summary):

        print("\n" + "=" * 90)
        print("DECIMETH HEIR ABLATION STUDY")
        print("=" * 90)

        print(
            f"{'Configuration':<25}"
            f"{'Precision':<12}"
            f"{'Recall':<12}"
            f"{'F1':<12}"
            f"{'nDCG':<12}"
        )

        print("-" * 90)

        for name, result in summary.items():

            metrics = result["average_metrics"]

            print(
                f"{name:<25}"
                f"{metrics['precision']:<12.4f}"
                f"{metrics['recall']:<12.4f}"
                f"{metrics['f1_score']:<12.4f}"
                f"{metrics['ndcg']:<12.4f}"
            )

        print("=" * 90)

    def run(self, max_cases=None):

        self.results = []
        self.errors = []

        cases = (
            self.runner.dataset_builder.load_dataset()
        )

        if max_cases is not None:
            cases = cases[:max_cases]

        if not cases:
            raise ValueError(
                "Ablation dataset is empty"
            )

        start = time.perf_counter()

        for index, case in enumerate(
            cases, start=1
        ):

            print(
                f"\n[Ablation] Processing "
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
                    f"[Ablation] Case failed: {error}",
                    flush=True
                )

        summary = self.aggregate_results()

        effects = (
            self.calculate_component_effects(
                summary
            )
        )

        report = {
            "framework": "Decimeth V2.0",
            "experiment": "HEIR Component Ablation",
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
                "weight_normalization": True,
                "aggregation": "macro_average"
            },
            "dataset_statistics": {
                "total_cases": len(cases),
                "successful_cases": len(self.results),
                "failed_cases": len(self.errors)
            },
            "summary": summary,
            "component_effects": effects,
            "case_results": self.results,
            "errors": self.errors,
            "total_execution_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Initial pilot dataset is small.",
                "Reference labels are silver-standard.",
                "Ranking weights are heuristic.",
                "Dependency-only still requires retrieval seeds.",
                "Disabled components are removed from ranking eligibility where applicable.",
                "The ranker still computes all signals, so latency does not measure computational savings from removing components.",
                "Positive differences favor Full HEIR.",
                "Negative differences favor the alternative configuration.",
                "Results do not establish statistical significance."
            ]
        }

        self.print_summary(summary)

        return report

    @staticmethod
    def save_results(
        report,
        output_path=(
            "research/results/ablation_results.json"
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
            f"\n[Ablation] Results saved to {path}",
            flush=True
        )


if __name__ == "__main__":

    study = AblationStudy()

    report = study.run()

    study.save_results(report)

    print("\nAblation study execution completed.")
