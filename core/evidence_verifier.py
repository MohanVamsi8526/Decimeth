
import hashlib
from collections import Counter


class EvidenceVerifier:

    @staticmethod
    def verify_source(document, files):

        metadata = document.metadata

        path = metadata.get("file")
        start = metadata.get("start_line")
        end = metadata.get("end_line")

        result = {
            "type": "source_code",
            "file": path,
            "start_line": start,
            "end_line": end
        }

        if path not in files:

            result["status"] = "unverified"
            result["reason"] = "File not found in indexed repository"

            return result

        lines = files[path].splitlines()

        if (
            not isinstance(start, int)
            or not isinstance(end, int)
            or not 1 <= start <= end <= len(lines)
        ):

            result["status"] = "unverified"
            result["reason"] = "Invalid source line range"

            return result

        actual_source = "\n".join(
            lines[start - 1:end]
        )

        expected_content = (
            f"File: {path}\n{actual_source}"
        )

        if document.page_content != expected_content:

            result["status"] = "unverified"
            result["reason"] = "Source content mismatch"

            return result

        result["status"] = "verified"
        result["reason"] = "Exact source content matched"

        result["citation"] = (
            f"{path}:L{start}-L{end}"
        )

        result["source_hash"] = hashlib.sha256(
            actual_source.encode("utf-8")
        ).hexdigest()

        return result

    @staticmethod
    def verify_dependency(path, graph, files):

        valid = (
            isinstance(path, list)
            and len(path) >= 2
            and all(node in files for node in path)
            and all(
                graph.has_edge(source, target)
                for source, target in zip(
                    path, path[1:]
                )
            )
        )

        return {
            "type": "dependency_path",
            "path": path,
            "status": (
                "verified" if valid
                else "unverified"
            ),
            "reason": (
                "All directed graph edges exist"
                if valid
                else "Invalid dependency path"
            )
        }

    def verify(
        self,
        files,
        documents,
        graph,
        impact_rankings,
        report
    ):

        print(
            "[EvidenceVerifier] Validating evidence...",
            flush=True
        )

        source_checks = [
            self.verify_source(document, files)
            for document in documents
        ]

        dependency_checks = []

        seen_paths = set()

        for candidate in impact_rankings:

            candidate_file = candidate["file"]

            for evidence in candidate.get(
                "evidence", []
            ):

                path = evidence.get(
                    "dependency_path"
                )

                if (
                    evidence.get("type")
                    == "supporting_dependency"
                ):

                    path = [
                        evidence.get("related_file"),
                        candidate_file
                    ]

                if not path:
                    continue

                key = tuple(path)

                if key in seen_paths:
                    continue

                seen_paths.add(key)

                dependency_checks.append(
                    self.verify_dependency(
                        path, graph, files
                    )
                )

        report_data = (
            report.model_dump()
            if hasattr(report, "model_dump")
            else report
        )

        report_checks = []

        references = []

        for affected in report_data.get(
            "affected_files", []
        ):

            references.append((
                "affected_files",
                affected.get("file")
            ))

        for step in report_data.get(
            "implementation_plan", []
        ):

            for path in step.get("files", []):

                references.append((
                    "implementation_plan",
                    path
                ))

        for section, path in references:

            exists = path in files

            citations = [
                check["citation"]
                for check in source_checks
                if (
                    check["file"] == path
                    and check["status"] == "verified"
                )
            ]

            if not exists:

                status = "unverified"

                reason = (
                    "Not present in indexed snapshot. "
                    "May be a proposed new file or "
                    "an unsupported reference."
                )

            elif citations:

                status = "verified"

                reason = (
                    "File exists and retrieved "
                    "source content matches"
                )

            else:

                status = "partially_verified"

                reason = (
                    "File exists but no verified "
                    "retrieved source citation"
                )

            report_checks.append({
                "type": "report_file_reference",
                "section": section,
                "file": path,
                "status": status,
                "reason": reason,
                "citations": citations
            })

        all_checks = (
            source_checks
            + dependency_checks
            + report_checks
        )

        counts = Counter(
            check["status"]
            for check in all_checks
        )

        total = len(all_checks)

        verification_rate = (
            round(
                counts["verified"] / total * 100,
                2
            )
            if total else None
        )

        result = {
            "method": (
                "Deterministic Repository "
                "Evidence Verification"
            ),

            "summary": {
                "total_checks": total,
                "verified": counts["verified"],
                "partially_verified": counts[
                    "partially_verified"
                ],
                "unverified": counts["unverified"],
                "verification_rate": verification_rate
            },

            "source_checks": source_checks,

            "dependency_checks": dependency_checks,

            "report_reference_checks": report_checks,

            "limitations": [
                "Verification is against the indexed "
                "repository snapshot.",

                "Graph verification depends on "
                "static analyzer correctness.",

                "File existence does not prove that "
                "a recommended change is correct.",

                "Natural-language engineering claims "
                "are not semantically verified.",

                "Verification rate is not model accuracy."
            ]
        }

        print(
            f"[EvidenceVerifier] Total checks: {total}",
            flush=True
        )

        print(
            f"[EvidenceVerifier] Verified: "
            f"{counts['verified']}",
            flush=True
        )

        print(
            f"[EvidenceVerifier] Partially verified: "
            f"{counts['partially_verified']}",
            flush=True
        )

        print(
            f"[EvidenceVerifier] Unverified: "
            f"{counts['unverified']}",
            flush=True
        )

        return result
