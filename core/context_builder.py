
class ContextBuilder:

    def build(
        self,
        parsed_decision,
        retrieved_documents,
        analysis,
        impact_scope,
        files
    ):

        evidence = []

        for document in retrieved_documents:

            evidence.append({
                "file": document.metadata["file"],
                "start_line": document.metadata["start_line"],
                "end_line": document.metadata["end_line"],
                "source_code": document.page_content
            })

        affected_files = list(
            impact_scope["directly_affected_files"]
        )

        affected_files.extend([
            item["file"]
            for item in impact_scope[
                "indirectly_affected_files"
            ]
        ])

        affected_analysis = {}

        for file in affected_files[:25]:

            if file in analysis:

                details = analysis[file]

                affected_analysis[file] = {
                    "functions": details.get(
                        "functions", []
                    )[:30],

                    "classes": details.get(
                        "classes", []
                    )[:20],

                    "imports": details.get(
                        "imports", []
                    )[:30],

                    "calls": details.get(
                        "calls", []
                    )[:30],

                    "routes": details.get(
                        "routes", []
                    )[:20],

                    "lines_of_code": details.get(
                        "lines_of_code", 0
                    )
                }

        indirect_evidence = []

        for item in impact_scope[
            "indirectly_affected_files"
        ][:8]:

            path = item["file"]

            if path in files:

                indirect_evidence.append({
                    "file": path,
                    "source_excerpt": "\n".join(
                        files[path].splitlines()[:60]
                    )
                })

        context = {
            "decision": parsed_decision.model_dump(),
            "repository_statistics": {
                "total_files": len(files),
                "total_analyzed_files": len(analysis)
            },
            "retrieved_code_evidence": evidence,
            "indirect_code_evidence": indirect_evidence,
            "code_analysis": affected_analysis,
            "impact_scope": impact_scope
        }

        print("Engineering context built successfully")

        return context
