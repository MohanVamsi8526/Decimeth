

import csv
import json

from pathlib import Path
from datetime import datetime, timezone


class ResultsExporter:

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
        output_directory="research/results"
    ):

        self.output_directory = Path(
            output_directory
        )

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

    def export_json(self, data, filename):

        path = self.output_directory / filename

        path.write_text(
            json.dumps(
                data,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        print(f"[Exporter] Created {path}")

        return str(path)

    def export_summary_csv(
        self,
        report,
        filename
    ):

        path = self.output_directory / filename

        fields = [
            "method",
            "evaluated_cases",
            *self.METRICS
        ]

        with path.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields
            )

            writer.writeheader()

            for name, result in report.get(
                "summary", {}
            ).items():

                metrics = result.get(
                    "average_metrics", {}
                )

                row = {
                    "method": name,
                    "evaluated_cases": result.get(
                        "evaluated_cases", 0
                    )
                }

                for metric in self.METRICS:

                    row[metric] = metrics.get(
                        metric, ""
                    )

                writer.writerow(row)

        print(f"[Exporter] Created {path}")

        return str(path)

    def export_case_csv(
        self,
        report,
        filename,
        result_key
    ):

        path = self.output_directory / filename

        fields = [
            "case_id",
            "repository",
            "commit_sha",
            "decision",
            "category",
            "method",
            "reference_files",
            "predicted_files",
            "excluded_reference_files",
            *self.METRICS
        ]

        with path.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields
            )

            writer.writeheader()

            for case in report.get(
                "case_results", []
            ):

                for result in case.get(
                    result_key, []
                ):

                    row = {
                        "case_id": case["case_id"],
                        "repository": case["repository"],
                        "commit_sha": case["commit_sha"],
                        "decision": case["decision"],
                        "category": case.get("category", ""),
                        "method": result["method"],
                        "reference_files": json.dumps(
                            result.get(
                                "reference_files", []
                            )
                        ),
                        "predicted_files": json.dumps(
                            result.get(
                                "predicted_files", []
                            )
                        ),
                        "excluded_reference_files": json.dumps(
                            case.get(
                                "excluded_reference_files", []
                            )
                        )
                    }

                    metrics = result.get(
                        "metrics", {}
                    )

                    for metric in self.METRICS:

                        row[metric] = metrics.get(
                            metric, ""
                        )

                    writer.writerow(row)

        print(f"[Exporter] Created {path}")

        return str(path)

    def export_component_effects(self, report):

        path = (
            self.output_directory
            / "component_effects.csv"
        )

        fields = [
            "configuration",
            "precision_difference",
            "recall_difference",
            "f1_difference",
            "ndcg_difference"
        ]

        with path.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields
            )

            writer.writeheader()

            for name, effects in report.get(
                "component_effects", {}
            ).items():

                writer.writerow({
                    "configuration": name,
                    **effects
                })

        print(f"[Exporter] Created {path}")

        return str(path)

    @staticmethod
    def metric_table(summary):

        lines = [
            "| Method | Cases | Precision | Recall | F1 | MRR | MAP | nDCG | Time (s) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|"
        ]

        for name, result in summary.items():

            metrics = result["average_metrics"]

            lines.append(
                f"| {name} "
                f"| {result['evaluated_cases']} "
                f"| {metrics['precision']:.4f} "
                f"| {metrics['recall']:.4f} "
                f"| {metrics['f1_score']:.4f} "
                f"| {metrics['reciprocal_rank']:.4f} "
                f"| {metrics['average_precision']:.4f} "
                f"| {metrics['ndcg']:.4f} "
                f"| {metrics['execution_seconds']:.4f} |"
            )

        return "\n".join(lines)

    def export_markdown(
        self,
        benchmark,
        ablation
    ):

        lines = [
            "# Decimeth V2.0 Research Results",
            "",
            "## Hybrid Engineering Impact Ranking",
            "",
            f"Generated: {datetime.now(timezone.utc).isoformat()}",
            "",
            "## 1. Experimental Dataset",
            ""
        ]

        statistics = benchmark.get(
            "dataset_statistics", {}
        )

        for key, value in statistics.items():

            lines.append(
                f"- {key.replace('_', ' ').title()}: {value}"
            )

        lines.extend([
            "",
            "## 2. Comparative Benchmark",
            "",
            f"Status: {benchmark['experiment_status']}",
            "",
            self.metric_table(
                benchmark.get("summary", {})
            ),
            "",
            "## 3. Ablation Study",
            "",
            f"Status: {ablation['experiment_status']}",
            "",
            self.metric_table(
                ablation.get("summary", {})
            ),
            "",
            "## 4. Component Effects",
            "",
            "Differences are calculated as Full HEIR minus the alternative configuration.",
            "",
            "| Configuration | Precision Difference | Recall Difference | F1 Difference | nDCG Difference |",
            "|---|---:|---:|---:|---:|"
        ])

        for name, effects in ablation.get(
            "component_effects", {}
        ).items():

            lines.append(
                f"| {name} "
                f"| {effects['precision_difference']:.4f} "
                f"| {effects['recall_difference']:.4f} "
                f"| {effects['f1_difference']:.4f} "
                f"| {effects['ndcg_difference']:.4f} |"
            )

        lines.extend([
            "",
            "## 5. Experimental Configuration",
            "",
            "```json",
            json.dumps(
                benchmark.get("configuration", {}),
                indent=4
            ),
            "```",
            "",
            "## 6. Failed Cases",
            ""
        ])

        for label, report in [
            ("Benchmark", benchmark),
            ("Ablation", ablation)
        ]:

            errors = report.get("errors", [])

            lines.append(
                f"### {label}: {len(errors)} failures"
            )

            for error in errors:

                lines.append(
                    f"- {error['case_id']}: "
                    f"{error['error']}"
                )

        lines.extend([
            "",
            "## 7. Research Limitations",
            ""
        ])

        limitations = list(dict.fromkeys(
            benchmark.get("limitations", [])
            + ablation.get("limitations", [])
        ))

        for limitation in limitations:

            lines.append(f"- {limitation}")

        lines.extend([
            "",
            "## 8. Interpretation",
            "",
            "These results represent an initial pilot experiment.",
            "They must not be interpreted as proof of statistical superiority.",
            "Historical changed-file references require manual validation.",
            "A larger and more diverse dataset is required before publication."
        ])

        path = (
            self.output_directory
            / "research_report.md"
        )

        path.write_text(
            "\n".join(lines),
            encoding="utf-8"
        )

        print(f"[Exporter] Created {path}")

        return str(path)

    def export_all(
        self,
        benchmark,
        ablation
    ):

        files = []

        files.append(
            self.export_json(
                benchmark,
                "benchmark_results.json"
            )
        )

        files.append(
            self.export_json(
                ablation,
                "ablation_results.json"
            )
        )

        files.append(
            self.export_summary_csv(
                benchmark,
                "benchmark_summary.csv"
            )
        )

        files.append(
            self.export_summary_csv(
                ablation,
                "ablation_summary.csv"
            )
        )

        files.append(
            self.export_case_csv(
                benchmark,
                "benchmark_case_results.csv",
                "method_results"
            )
        )

        files.append(
            self.export_case_csv(
                ablation,
                "ablation_case_results.csv",
                "configuration_results"
            )
        )

        files.append(
            self.export_component_effects(
                ablation
            )
        )

        files.append(
            self.export_markdown(
                benchmark,
                ablation
            )
        )

        combined = {
            "framework": "Decimeth V2.0",
            "methodology": "HEIR",
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "benchmark": benchmark,
            "ablation": ablation,
            "research_stage": "pilot_experiment"
        }

        files.append(
            self.export_json(
                combined,
                "combined_research_results.json"
            )
        )

        return files
