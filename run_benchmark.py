
import time
import argparse

from research.benchmark_runner import BenchmarkRunner
from research.ablation_study import AblationStudy
from research.results_exporter import ResultsExporter


def main():

    parser = argparse.ArgumentParser(
        description="Decimeth Research Experiment Runner"
    )

    parser.add_argument(
        "--max-cases",
        type=int,
        default=None
    )

    parser.add_argument(
        "--retrieval-k",
        type=int,
        default=20
    )

    parser.add_argument(
        "--evaluation-k",
        type=int,
        default=10
    )

    args = parser.parse_args()

    if (
        args.retrieval_k <= 0
        or args.evaluation_k != 10
        or (
            args.max_cases is not None
            and args.max_cases <= 0
        )
    ):

        parser.error(
            "Use positive case and retrieval limits "
            "and evaluation-k=10 for the current metrics."
        )

    start = time.perf_counter()

    print("\n" + "=" * 70)
    print("DECIMETH V2.0 RESEARCH FRAMEWORK")
    print("Hybrid Engineering Impact Ranking")
    print("=" * 70)

    print("\n[1/3] Comparative Benchmark")

    benchmark_runner = BenchmarkRunner(
        retrieval_k=args.retrieval_k,
        evaluation_k=args.evaluation_k
    )

    benchmark_report = benchmark_runner.run(
        max_cases=args.max_cases
    )

    benchmark_runner.save_results(
        benchmark_report
    )

    print("\n[2/3] HEIR Ablation Study")

    ablation_study = AblationStudy(
        retrieval_k=args.retrieval_k,
        evaluation_k=args.evaluation_k
    )

    ablation_report = ablation_study.run(
        max_cases=args.max_cases
    )

    ablation_study.save_results(
        ablation_report
    )

    print("\n[3/3] Exporting Research Results")

    exporter = ResultsExporter()

    generated_files = exporter.export_all(
        benchmark_report,
        ablation_report
    )

    elapsed = round(
        time.perf_counter() - start,
        2
    )

    benchmark_status = benchmark_report[
        "experiment_status"
    ]

    ablation_status = ablation_report[
        "experiment_status"
    ]

    success = (
        benchmark_status == "completed"
        and ablation_status == "completed"
    )

    print("\n" + "=" * 70)

    if success:

        print("RESEARCH EXECUTION COMPLETED")

    else:

        print("RESEARCH EXECUTION HAS FAILURES")

    print("=" * 70)

    print(
        f"Benchmark status: {benchmark_status}"
    )

    print(
        f"Ablation status: {ablation_status}"
    )

    print(
        f"Benchmark successful cases: "
        f"{benchmark_report['dataset_statistics']['successful_cases']}"
    )

    print(
        f"Ablation successful cases: "
        f"{ablation_report['dataset_statistics']['successful_cases']}"
    )

    print(f"Total execution time: {elapsed} seconds")

    print("\nGenerated files:")

    for file in generated_files:

        print(f" - {file}")

    print(
        "\nResearch stage: Initial pilot experiment"
    )

    return 0 if success else 1


if __name__ == "__main__":

    raise SystemExit(main())
