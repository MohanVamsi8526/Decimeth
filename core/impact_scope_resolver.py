
import networkx as nx


class ImpactScopeResolver:

    def resolve(self, retrieved_documents, graph):

        direct_files = list(dict.fromkeys(
            doc.metadata["file"]
            for doc in retrieved_documents
        ))

        direct_set = set(direct_files)
        indirect_files = {}

        for file in direct_files:

            if file not in graph:
                continue

            # Files that depend on the affected file
            dependents = nx.single_source_shortest_path_length(
                graph.reverse(copy=False),
                file,
                cutoff=2
            )

            for dependent, distance in dependents.items():

                if dependent in direct_set:
                    continue

                indirect_files.setdefault(
                    dependent, []
                ).append({
                    "related_file": file,
                    "relationship": "depends_on_affected_file",
                    "distance": distance
                })

            # Dependencies used by the affected file
            for dependency in graph.successors(file):

                if dependency in direct_set:
                    continue

                indirect_files.setdefault(
                    dependency, []
                ).append({
                    "related_file": file,
                    "relationship": "dependency_of_affected_file",
                    "distance": 1
                })

        relationships = []

        affected = direct_set | set(indirect_files)

        for source, target in graph.edges():

            if source in affected and target in affected:

                relationships.append({
                    "source": source,
                    "target": target,
                    "relationship": "imports"
                })

        result = {
            "directly_affected_files": direct_files,
            "indirectly_affected_files": [
                {
                    "file": file,
                    "reasons": reasons
                }
                for file, reasons in indirect_files.items()
            ],
            "dependency_relationships": relationships,
            "total_affected_files": len(affected)
        }

        print(
            f"Impact resolved: "
            f"{len(direct_files)} direct, "
            f"{len(indirect_files)} indirect"
        )

        return result
