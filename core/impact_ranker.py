
import math
import networkx as nx

from collections import defaultdict


class ImpactRanker:

    def __init__(self):

        self.weights = {
            "retrieval": 0.50,
            "dependency": 0.35,
            "static": 0.15
        }

    def rank(
        self,
        documents,
        graph,
        analysis,
        max_depth=2,
        top_k=20
    ):

        retrieval_scores = defaultdict(float)
        dependency_scores = defaultdict(float)
        evidence = defaultdict(list)

        for rank, document in enumerate(
            documents, start=1
        ):

            path = document.metadata.get("file")

            if not path:
                continue

            score = document.metadata.get(
                "rrf_score",
                1.0 / rank
            )

            retrieval_scores[path] = max(
                retrieval_scores[path],
                float(score)
            )

            evidence[path].append({
                "type": "retrieved_source",
                "file": path,
                "start_line": document.metadata.get(
                    "start_line"
                ),
                "end_line": document.metadata.get(
                    "end_line"
                ),
                "retrieval_rank": rank
            })

        maximum = max(
            retrieval_scores.values(),
            default=1.0
        ) or 1.0

        retrieval_scores = {
            path: score / maximum
            for path, score
            in retrieval_scores.items()
        }

        reverse_graph = graph.reverse(copy=False)

        for seed, seed_score in retrieval_scores.items():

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

                propagated_score = (
                    seed_score * (0.65 ** distance)
                )

                dependency_scores[target] = max(
                    dependency_scores[target],
                    propagated_score
                )

                evidence[target].append({
                    "type": "dependent_file",
                    "related_file": seed,
                    "distance": distance,
                    "dependency_path": nx.shortest_path(
                        graph,
                        source=target,
                        target=seed
                    )
                })

            for dependency in graph.successors(seed):

                if dependency == seed:
                    continue

                dependency_scores[dependency] = max(
                    dependency_scores[dependency],
                    seed_score * 0.35
                )

                evidence[dependency].append({
                    "type": "supporting_dependency",
                    "related_file": seed,
                    "distance": 1
                })

        candidates = (
            set(retrieval_scores)
            | set(dependency_scores)
        )

        results = []

        for path in candidates:

            file_analysis = analysis.get(path, {})

            functions = file_analysis.get(
                "functions", []
            )

            classes = file_analysis.get(
                "classes", []
            )

            routes = file_analysis.get(
                "routes", []
            )

            static_score = min(
                1.0,
                math.log1p(
                    len(functions)
                    + len(classes)
                    + len(routes)
                ) / math.log(21)
            )

            retrieval = retrieval_scores.get(
                path, 0.0
            )

            dependency = dependency_scores.get(
                path, 0.0
            )

            impact_score = (
                self.weights["retrieval"] * retrieval
                + self.weights["dependency"] * dependency
                + self.weights["static"] * static_score
            )

            if retrieval > 0:

                classification = (
                    "Primary Impact Candidate"
                )

            elif any(
                item["type"] == "dependent_file"
                for item in evidence[path]
            ):

                classification = (
                    "Regression Exposure Candidate"
                )

            else:

                classification = (
                    "Supporting Dependency"
                )

            results.append({
                "file": path,
                "impact_score": round(
                    impact_score, 6
                ),
                "classification": classification,
                "signals": {
                    "retrieval_relevance": round(
                        retrieval, 6
                    ),
                    "dependency_relevance": round(
                        dependency, 6
                    ),
                    "static_complexity_proxy": round(
                        static_score, 6
                    )
                },
                "evidence": evidence[path]
            })

        results.sort(
            key=lambda item: (
                -item["impact_score"],
                item["file"]
            )
        )

        for rank, result in enumerate(
            results, start=1
        ):

            result["rank"] = rank

        return results[:top_k]
