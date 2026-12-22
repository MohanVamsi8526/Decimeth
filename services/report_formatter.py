
class ReportFormatter:

    @staticmethod
    def format_value(value, level=3):

        lines = []

        if value is None:
            return ["Not available"]

        if isinstance(value, dict):

            if not value:
                return ["No data available."]

            for key, item in value.items():

                heading = key.replace("_", " ").title()

                if isinstance(item, (dict, list)):

                    lines.append(
                        f"\n{'#' * min(level, 6)} {heading}"
                    )

                    lines.extend(
                        ReportFormatter.format_value(
                            item, level + 1
                        )
                    )

                else:

                    lines.append(
                        f"- **{heading}:** {item}"
                    )

        elif isinstance(value, list):

            if not value:
                return ["None reported."]

            for index, item in enumerate(value, 1):

                if isinstance(item, dict):

                    lines.append(f"\n**Item {index}**")

                    lines.extend(
                        ReportFormatter.format_value(
                            item, level
                        )
                    )

                elif isinstance(item, list):

                    lines.extend(
                        ReportFormatter.format_value(
                            item, level
                        )
                    )

                else:

                    lines.append(f"- {item}")

        else:

            lines.append(str(value))

        return lines

    @staticmethod
    def table_cell(value):

        return (
            str(value if value is not None else "N/A")
            .replace("|", "\\|")
            .replace("\n", " ")
            .replace("\r", " ")
        )

    @staticmethod
    def slack_escape(value):

        return (
            str(value)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    @staticmethod
    def get_repository_metadata(result):

        research = result.get("research_analysis", {})

        diagnostics = research.get(
            "retrieval_diagnostics", []
        )

        cache = result.get("cache_statistics", {})

        first = diagnostics[0] if diagnostics else {}

        return {
            "commit_sha": (
                cache.get("commit_sha")
                or first.get("commit_sha")
                or "Not available"
            ),
            "cache_hit": cache.get(
                "cache_hit",
                first.get("cache_hit")
            ),
            "retrieval_mode": research.get(
                "retrieval_mode",
                first.get("retrieval_mode", "Unknown")
            )
        }

    @staticmethod
    def format_impact_rankings(research):

        rankings = research.get(
            "impact_rankings", []
        )

        cell = ReportFormatter.table_cell

        lines = [
            "\n## Hybrid Engineering Impact Ranking",
            "",
            f"**Method:** "
            f"{research.get('methodology', 'Hybrid ranking')}",
            "",
            f"**Retrieval mode:** "
            f"{research.get('retrieval_mode', 'Unknown')}",
            "",
            f"**Ranked candidates:** {len(rankings)}",
            "",
            "Impact scores are heuristic ranking signals, "
            "not calibrated probabilities or confidence scores.",
            "",
            "### Ranking Weights"
        ]

        lines.extend(
            ReportFormatter.format_value(
                research.get("ranking_weights", {})
            )
        )

        if not rankings:

            lines.append("\nNo ranked candidates available.")

            return lines

        lines.extend([
            "",
            "### Ranked Impact Candidates",
            "",
            "| Rank | Source File | Impact Score | Classification |",
            "| ---: | --- | ---: | --- |"
        ])

        for candidate in rankings:

            score = candidate.get("impact_score", 0)

            lines.append(
                f"| {candidate.get('rank', '?')} "
                f"| {cell(candidate.get('file'))} "
                f"| {score:.6f} "
                f"| {cell(candidate.get('classification'))} |"
            )

        lines.append("\n### Candidate-Level Evidence")

        for candidate in rankings:

            lines.extend([
                "",
                f"#### Rank {candidate.get('rank', '?')}: "
                f"{candidate.get('file', 'Unknown')}",
                "",
                f"**Classification:** "
                f"{candidate.get('classification', 'Unknown')}",
                "",
                "**Ranking Signals**"
            ])

            lines.extend(
                ReportFormatter.format_value(
                    candidate.get("signals", {}),
                    level=5
                )
            )

            lines.append("\n**Supporting Evidence**")

            evidence = candidate.get("evidence", [])

            if not evidence:

                lines.append("- No evidence recorded.")

            for item in evidence:

                evidence_type = item.get("type", "Unknown")

                if evidence_type == "retrieved_source":

                    lines.append(
                        f"- Retrieved source: "
                        f"`{item.get('file', candidate.get('file'))}"
                        f":L{item.get('start_line', '?')}"
                        f"-L{item.get('end_line', '?')}`"
                    )

                    lines.append(
                        f"  - Retrieval rank: "
                        f"{item.get('retrieval_rank', '?')}"
                    )

                elif evidence_type == "dependent_file":

                    path = item.get(
                        "dependency_path", []
                    )

                    path_text = " → ".join(
                        str(node) for node in path
                    )

                    lines.append(
                        f"- Dependent file evidence: "
                        f"{item.get('related_file', 'Unknown')}"
                    )

                    lines.append(
                        f"  - Dependency distance: "
                        f"{item.get('distance', '?')}"
                    )

                    if path_text:

                        lines.append(
                            f"  - Dependency path: {path_text}"
                        )

                elif evidence_type == "supporting_dependency":

                    lines.append(
                        f"- Supporting dependency: "
                        f"{item.get('related_file', 'Unknown')}"
                    )

                else:

                    lines.extend(
                        ReportFormatter.format_value(
                            item, level=5
                        )
                    )

        return lines

    @staticmethod
    def format_retrieval_diagnostics(research):

        diagnostics = research.get(
            "retrieval_diagnostics", []
        )

        cell = ReportFormatter.table_cell

        lines = [
            "\n## Hybrid Retrieval Diagnostics",
            "",
            "Dense retrieval uses semantic embeddings. "
            "Sparse retrieval uses BM25 lexical matching. "
            "Reciprocal Rank Fusion combines their rankings.",
            "",
            "| Rank | Source | Dense Rank | BM25 Rank | RRF Score |",
            "| ---: | --- | ---: | ---: | ---: |"
        ]

        for item in diagnostics:

            source = (
                f"{item.get('file', 'Unknown')}"
                f":L{item.get('start_line', '?')}"
                f"-L{item.get('end_line', '?')}"
            )

            score = item.get("rrf_score")

            score_text = (
                f"{score:.6f}"
                if isinstance(score, (int, float))
                else "N/A"
            )

            lines.append(
                f"| {cell(item.get('retrieval_rank'))} "
                f"| {cell(source)} "
                f"| {cell(item.get('dense_rank'))} "
                f"| {cell(item.get('sparse_rank'))} "
                f"| {score_text} |"
            )

        if not diagnostics:

            lines.append(
                "\nNo retrieval diagnostics available."
            )

        return lines

    @staticmethod
    def format_evidence_verification(evidence):

        summary = evidence.get("summary", {})

        rate = summary.get("verification_rate")

        rate_text = (
            f"{rate}%"
            if rate is not None
            else "Not available"
        )

        cell = ReportFormatter.table_cell

        lines = [
            "\n## Deterministic Evidence Verification",
            "",
            f"**Method:** "
            f"{evidence.get('method', 'Repository evidence verification')}",
            "",
            "### Verification Summary",
            "",
            "| Metric | Result |",
            "| --- | ---: |",
            f"| Total checks | {summary.get('total_checks', 0)} |",
            f"| Verified | {summary.get('verified', 0)} |",
            f"| Partially verified | {summary.get('partially_verified', 0)} |",
            f"| Unverified | {summary.get('unverified', 0)} |",
            f"| Verification rate | {rate_text} |",
            "",
            "**Important:** Verification rate measures "
            "deterministic evidence checks. It does not "
            "represent engineering recommendation accuracy.",
            "",
            "### Source Code Verification",
            "",
            "| Source Citation | Status | Reason |",
            "| --- | --- | --- |"
        ]

        for check in evidence.get("source_checks", []):

            citation = check.get("citation") or (
                f"{check.get('file', 'Unknown')}"
                f":L{check.get('start_line', '?')}"
                f"-L{check.get('end_line', '?')}"
            )

            lines.append(
                f"| {cell(citation)} "
                f"| {cell(check.get('status'))} "
                f"| {cell(check.get('reason'))} |"
            )

        lines.append("\n### Source Integrity Hashes")

        for check in evidence.get("source_checks", []):

            if check.get("source_hash"):

                lines.append(
                    f"- `{check.get('citation')}`"
                    f" — SHA-256: `{check['source_hash']}`"
                )

        lines.append("\n### Dependency Path Verification")

        dependency_checks = evidence.get(
            "dependency_checks", []
        )

        if not dependency_checks:

            lines.append(
                "No dependency paths were checked."
            )

        for check in dependency_checks:

            path = " → ".join(
                str(node)
                for node in check.get("path", [])
            )

            lines.extend([
                "",
                f"- **Path:** {path}",
                f"  - Status: {check.get('status', 'Unknown')}",
                f"  - Reason: {check.get('reason', '')}"
            ])

        lines.extend([
            "\n### Report Reference Verification",
            "",
            "| Report Section | File | Status |",
            "| --- | --- | --- |"
        ])

        for check in evidence.get(
            "report_reference_checks", []
        ):

            lines.append(
                f"| {cell(check.get('section'))} "
                f"| {cell(check.get('file'))} "
                f"| {cell(check.get('status'))} |"
            )

        lines.append("\n### Reference Verification Details")

        lines.extend(
            ReportFormatter.format_value(
                evidence.get(
                    "report_reference_checks", []
                ),
                level=4
            )
        )

        lines.append("\n### Verification Limitations")

        lines.extend(
            ReportFormatter.format_value(
                evidence.get("limitations", [])
            )
        )

        return lines

    @staticmethod
    def format_performance(result):

        performance = result.get(
            "performance_metrics", {}
        )

        timings = performance.get(
            "stage_timings", {}
        )

        lines = [
            "\n## Execution Performance",
            "",
            f"**Total execution time:** "
            f"{performance.get('total_execution_seconds', 'N/A')} seconds",
            "",
            "### Stage-Level Execution Time",
            "",
            "| Pipeline Stage | Duration (seconds) |",
            "| --- | ---: |"
        ]

        for stage, duration in timings.items():

            name = stage.replace("_", " ").title()

            lines.append(
                f"| {ReportFormatter.table_cell(name)} "
                f"| {duration} |"
            )

        cache = result.get("cache_statistics")

        if cache:

            lines.append(
                "\n### Repository Cache Performance"
            )

            lines.extend(
                ReportFormatter.format_value(cache)
            )

        return lines

    @staticmethod
    def to_markdown(result):

        report = result.get("report", {})

        research = result.get(
            "research_analysis", {}
        )

        evidence = result.get(
            "evidence_verification", {}
        )

        metadata = (
            ReportFormatter.get_repository_metadata(
                result
            )
        )

        cache_hit = metadata["cache_hit"]

        cache_status = (
            "HIT" if cache_hit is True
            else "MISS" if cache_hit is False
            else "Not available"
        )

        lines = [
            "# DECIMETH",
            "## Engineering Decision Intelligence Report",
            "",
            "**Repository:** "
            f"{result.get('repository', 'Unknown')}",
            "",
            "**Engineering Decision:** "
            f"{result.get('original_decision', '')}",
            "",
            f"**Repository Commit:** "
            f"`{metadata['commit_sha']}`",
            "",
            f"**Repository Cache:** {cache_status}",
            "",
            f"**Retrieval Mode:** "
            f"{metadata['retrieval_mode']}",
            "",
            "---",
            "",
            "## Executive Summary",
            "",
            report.get(
                "decision_summary",
                "No summary available."
            ),
            "",
            "## Repository Statistics"
        ]

        lines.extend(
            ReportFormatter.format_value(
                result.get("repository_statistics", {})
            )
        )

        lines.append(
            "\n## Parsed Engineering Decision"
        )

        lines.extend(
            ReportFormatter.format_value(
                result.get("parsed_decision", {})
            )
        )

        lines.append(
            "\n## Structural Impact Analysis"
        )

        lines.extend(
            ReportFormatter.format_value(
                result.get("impact_scope", {})
            )
        )

        lines.append(
            "\n# Engineering Recommendations"
        )

        section_number = 1

        for key, value in report.items():

            if key == "decision_summary":
                continue

            heading = key.replace("_", " ").title()

            lines.append(
                f"\n## {section_number}. {heading}\n"
            )

            lines.extend(
                ReportFormatter.format_value(value)
            )

            section_number += 1

        if research:

            lines.extend([
                "",
                "---",
                "",
                "# Research and Evidence Analysis"
            ])

            lines.extend(
                ReportFormatter.format_impact_rankings(
                    research
                )
            )

            lines.extend(
                ReportFormatter.format_retrieval_diagnostics(
                    research
                )
            )

        if evidence:

            lines.extend(
                ReportFormatter.format_evidence_verification(
                    evidence
                )
            )

        if result.get("performance_metrics"):

            lines.extend(
                ReportFormatter.format_performance(
                    result
                )
            )

        lines.extend([
            "",
            "## Research Methodology",
            "",
            "Decimeth combines:",
            "",
            "- Structured engineering decision parsing.",
            "- Semantic retrieval using dense embeddings.",
            "- Lexical retrieval using BM25.",
            "- Reciprocal Rank Fusion.",
            "- Static source code analysis.",
            "- Directed repository dependency graphs.",
            "- Dependency-aware impact ranking.",
            "- LLM-generated engineering recommendations.",
            "- Deterministic repository evidence verification.",
            "- Commit-aware repository caching.",
            "",
            "### Evaluation Status",
            "",
            research.get(
                "evaluation_status",
                "Independent benchmark evaluation required."
            ),
            "",
            "### Research Limitations",
            "",
            "- Static dependency analysis may miss "
            "dynamic runtime relationships.",
            "- Impact scores are heuristic ranking signals.",
            "- Verified citations do not establish "
            "the correctness of engineering recommendations.",
            "- Effort estimates require human validation.",
            "- Accuracy requires independently labeled "
            "reference datasets.",
            "",
            "---",
            "",
            "**Generated by Decimeth Engineering Intelligence.**",
            "",
            "AI-generated findings and effort estimates "
            "require human engineering review."
        ])

        return "\n".join(lines)

    @staticmethod
    def to_slack(result):

        report = result.get("report", {})

        stats = result.get(
            "repository_statistics", {}
        )

        scope = result.get("impact_scope", {})

        effort = report.get(
            "effort_estimation", {}
        )

        research = result.get(
            "research_analysis", {}
        )

        evidence = result.get(
            "evidence_verification", {}
        )

        verification = evidence.get("summary", {})

        performance = result.get(
            "performance_metrics", {}
        )

        metadata = (
            ReportFormatter.get_repository_metadata(
                result
            )
        )

        escape = ReportFormatter.slack_escape

        risks = report.get("risks", [])

        high_risks = sum(
            1 for risk in risks
            if str(
                risk.get("severity", "")
            ).lower() in ["high", "critical"]
        )

        rankings = research.get(
            "impact_rankings", []
        )

        cache_hit = metadata["cache_hit"]

        cache_status = (
            "HIT" if cache_hit is True
            else "MISS" if cache_hit is False
            else "Not available"
        )

        rate = verification.get(
            "verification_rate"
        )

        rate_text = (
            f"{rate}%"
            if rate is not None
            else "N/A"
        )

        commit = metadata["commit_sha"]

        commit_text = (
            commit[:12]
            if commit != "Not available"
            else commit
        )

        lines = [
            "*DECIMETH | Engineering Decision Report*",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "",
            "*Repository:*",
            escape(result.get("repository", "Unknown")),
            "",
            "*Engineering Decision:*",
            escape(
                result.get("original_decision", "")[:500]
            ),
            "",
            "*Decision Summary:*",
            escape(
                report.get("decision_summary", "")[:600]
            ),
            "",
            "*Repository Intelligence*",
            f"• Files analyzed: {stats.get('total_files', 0)}",
            f"• Dependency nodes: {stats.get('graph_nodes', 0)}",
            f"• Dependency relationships: {stats.get('graph_edges', 0)}",
            f"• Commit: `{commit_text}`",
            f"• Repository cache: {cache_status}",
            "",
            "*Impact Assessment*",
            f"• Direct impact candidates: "
            f"{len(scope.get('directly_affected_files', []))}",
            f"• Indirect impact candidates: "
            f"{len(scope.get('indirectly_affected_files', []))}",
            f"• High/Critical risks: {high_risks}",
            "",
            "*Engineering Effort*",
            f"• Complexity: "
            f"{escape(effort.get('complexity', 'Unknown'))}",
            f"• Estimated hours: "
            f"{effort.get('estimated_hours_min', '?')}–"
            f"{effort.get('estimated_hours_max', '?')}",
            "",
            "*Hybrid Impact Intelligence*",
            f"• Retrieval mode: "
            f"{escape(metadata['retrieval_mode'])}",
            f"• Ranked candidates: {len(rankings)}",
            "",
            "*Top Impact Candidates*"
        ]

        if not rankings:

            lines.append(
                "No ranked candidates available."
            )

        for candidate in rankings[:5]:

            lines.append(
                f"{candidate.get('rank', '?')}. "
                f"`{escape(candidate.get('file', 'Unknown'))}`"
                f" — {candidate.get('impact_score', 0):.4f}"
            )

        lines.extend([
            "",
            "*Evidence Verification*",
            f"• Total checks: "
            f"{verification.get('total_checks', 0)}",
            f"• Verified: "
            f"{verification.get('verified', 0)}",
            f"• Partially verified: "
            f"{verification.get('partially_verified', 0)}",
            f"• Unverified: "
            f"{verification.get('unverified', 0)}",
            f"• Verification rate: {rate_text}",
            "",
            "*Execution Performance*",
            f"• Total analysis time: "
            f"{performance.get('total_execution_seconds', 'N/A')} seconds",
            "",
            "*Impact Summary*",
            escape(
                report.get("impact_summary", "")[:600]
            ),
            "",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "",
            "The attached detailed report includes "
            "implementation steps, affected components, "
            "impact rankings, source citations, dependency "
            "evidence, risks, testing and deployment.",
            "",
            "_Impact scores are heuristic. Evidence verification "
            "is not recommendation accuracy. "
            "Engineering review is required._"
        ])

        return "\n".join(lines)
