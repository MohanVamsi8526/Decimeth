
import posixpath
import networkx as nx


class RepositoryGraphBuilder:

    def resolve_import(self, source, imported, files):

        candidates = []

        if source.endswith(".py"):

            if imported.startswith("."):

                level = len(imported) - len(imported.lstrip("."))
                module = imported.lstrip(".")

                base = posixpath.dirname(source)

                for _ in range(level - 1):
                    base = posixpath.dirname(base)

                path = posixpath.join(
                    base,
                    module.replace(".", "/")
                )

            else:
                path = imported.replace(".", "/")

            candidates.extend([
                path + ".py",
                posixpath.join(path, "__init__.py"),
                "src/" + path + ".py",
                "src/" + path + "/__init__.py"
            ])

        elif imported.startswith("."):

            path = posixpath.normpath(
                posixpath.join(
                    posixpath.dirname(source),
                    imported
                )
            )

            candidates.append(path)

            for extension in [".js", ".jsx", ".ts", ".tsx"]:

                candidates.append(path + extension)
                candidates.append(
                    posixpath.join(path, "index" + extension)
                )

        for candidate in candidates:

            if candidate in files:
                return candidate

        return None

    def build(self, analysis):

        graph = nx.DiGraph()

        for path in analysis:

            graph.add_node(
                path,
                **analysis[path]
            )

        for source, details in analysis.items():

            for imported in details.get("imports", []):

                target = self.resolve_import(
                    source,
                    imported,
                    analysis
                )

                if target and target != source:

                    graph.add_edge(
                        source,
                        target,
                        relationship="imports"
                    )

        print(
            f"Dependency graph created: "
            f"{graph.number_of_nodes()} nodes, "
            f"{graph.number_of_edges()} edges"
        )

        return graph
