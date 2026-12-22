
import time
from core.decision_parser import DecisionParser
from core.repository_retriever import RepositoryRetriever
from core.code_analyzer import CodeAnalyzer
from core.repository_graph_builder import RepositoryGraphBuilder
from core.impact_scope_resolver import ImpactScopeResolver
from core.context_builder import ContextBuilder
from core.impact_analyzer import ImpactAnalyzer
from core.impact_ranker import ImpactRanker
from core.evidence_verifier import EvidenceVerifier


class DecimethPipeline:

    def run(self, repo_url, decision):

        start_time = time.perf_counter()
        stage_timings = {}

        # 1. Decision Parsing

        print("\n[1/10] Decision Parsing", flush=True)

        stage_start = time.perf_counter()

        parser = DecisionParser()
        parsed = parser.parse(decision)

        stage_timings["decision_parsing"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 2. Hybrid Repository Retrieval

        print("\n[2/10] Hybrid Repository Retrieval", flush=True)

        stage_start = time.perf_counter()

        retriever = RepositoryRetriever()
        files = retriever.load_repository(repo_url)

        retriever.build_index()

        documents = retriever.retrieve(parsed)

        retrieval_diagnostics = (
            retriever.get_retrieval_diagnostics()
        )

        retrieval_mode = (
            documents[0].metadata.get(
                "retrieval_mode", "dense"
            )
            if documents else "unknown"
        )

        stage_timings["repository_retrieval"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 3. Static Code Analysis

        print("\n[3/10] Static Code Analysis", flush=True)

        stage_start = time.perf_counter()

        analyzer = CodeAnalyzer()
        analysis = analyzer.analyze(files)

        stage_timings["code_analysis"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 4. Dependency Graph Construction

        print(
            "\n[4/10] Repository Graph Construction",
            flush=True
        )

        stage_start = time.perf_counter()

        graph_builder = RepositoryGraphBuilder()
        graph = graph_builder.build(analysis)

        stage_timings["graph_construction"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 5. Impact Scope Resolution

        print(
            "\n[5/10] Impact Scope Resolution",
            flush=True
        )

        stage_start = time.perf_counter()

        resolver = ImpactScopeResolver()

        impact_scope = resolver.resolve(
            documents,
            graph
        )

        stage_timings["impact_scope_resolution"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 6. Hybrid Engineering Impact Ranking

        print(
            "\n[6/10] Hybrid Engineering Impact Ranking",
            flush=True
        )

        stage_start = time.perf_counter()

        ranker = ImpactRanker()

        impact_rankings = ranker.rank(
            documents=documents,
            graph=graph,
            analysis=analysis,
            max_depth=2,
            top_k=20
        )

        for item in impact_rankings[:10]:

            print(
                f"Rank {item['rank']} | "
                f"{item['file']} | "
                f"Score: {item['impact_score']}",
                flush=True
            )

        stage_timings["impact_ranking"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 7. Evidence-Enriched Context

        print(
            "\n[7/10] Context Building",
            flush=True
        )

        stage_start = time.perf_counter()

        context_builder = ContextBuilder()

        context = context_builder.build(
            parsed,
            documents,
            analysis,
            impact_scope,
            files
        )

        ranking_context = {
            "method": "Hybrid Engineering Impact Ranking",
            "retrieval_mode": retrieval_mode,
            "weights": ranker.weights,
            "ranked_candidates": impact_rankings,
            "instructions": [
                "Use rankings to prioritize investigation.",
                "Ranking scores are heuristic signals, "
                "not calibrated probabilities.",
                "Do not assume every ranked file "
                "requires modification.",
                "Distinguish required modifications "
                "from regression exposure.",
                "Ground recommendations in actual "
                "repository evidence.",
                "Do not invent existing files or symbols."
            ]
        }

        if isinstance(context, dict):

            context["research_impact_analysis"] = (
                ranking_context
            )

        else:

            context = {
                "original_repository_context": context,
                "research_impact_analysis": ranking_context
            }

        stage_timings["context_building"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 8. NVIDIA Engineering Reasoning

        print(
            "\n[8/10] NVIDIA Impact Analysis",
            flush=True
        )

        stage_start = time.perf_counter()

        impact_analyzer = ImpactAnalyzer()
        report = impact_analyzer.analyze(context)

        stage_timings["nvidia_impact_analysis"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 9. Deterministic Evidence Verification

        print(
            "\n[9/10] Evidence Verification",
            flush=True
        )

        stage_start = time.perf_counter()

        verifier = EvidenceVerifier()

        evidence_verification = verifier.verify(
            files=files,
            documents=documents,
            graph=graph,
            impact_rankings=impact_rankings,
            report=report
        )

        stage_timings["evidence_verification"] = round(
            time.perf_counter() - stage_start, 3
        )

        # 10. Final Engineering Report

        print(
            "\n[10/10] Engineering Decision Report",
            flush=True
        )

        total_time = round(
            time.perf_counter() - start_time, 3
        )

        print(
            f"\nAnalysis completed in "
            f"{total_time} seconds",
            flush=True
        )

        return {

            "repository": repo_url,

            "original_decision": decision,

            "parsed_decision": parsed.model_dump(),

            "repository_statistics": {
                "total_files": len(files),
                "graph_nodes": graph.number_of_nodes(),
                "graph_edges": graph.number_of_edges()
            },

            "impact_scope": impact_scope,

            "report": report.model_dump(),

            "research_analysis": {

                "framework": "Decimeth V2.0",

                "methodology": (
                    "Hybrid Engineering Impact Ranking"
                ),

                "retrieval_mode": retrieval_mode,

                "ranking_weights": ranker.weights,

                "total_ranked_candidates": len(
                    impact_rankings
                ),

                "impact_rankings": impact_rankings,

                "retrieval_diagnostics": (
                    retrieval_diagnostics
                ),

                "score_interpretation": (
                    "Heuristic ranking relevance, "
                    "not calibrated confidence"
                ),

                "evaluation_status": (
                    "Requires reference labels "
                    "for accuracy evaluation"
                )
            },

            "evidence_verification": (
                evidence_verification
            ),

            "performance_metrics": {

                "total_execution_seconds": total_time,

                "stage_timings": stage_timings
            }
        }
