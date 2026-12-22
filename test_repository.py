
from core.decision_parser import DecisionParser
from core.repository_retriever import RepositoryRetriever
from core.code_analyzer import CodeAnalyzer
from core.repository_graph_builder import RepositoryGraphBuilder


repo_url = input("Enter GitHub repository URL: ")

decision = input("Enter engineering decision: ")


print("\n[1] PARSING DECISION")

parser = DecisionParser()
parsed = parser.parse(decision)

print(parsed.model_dump_json(indent=4))


print("\n[2] LOADING REPOSITORY")

retriever = RepositoryRetriever()
files = retriever.load_repository(repo_url)


print("\n[3] BUILDING FAISS INDEX")

retriever.build_index()


print("\n[4] RETRIEVING RELEVANT CODE")

results = retriever.retrieve(parsed)

for index, document in enumerate(results, 1):

    print(f"\nResult {index}")
    print("File:", document.metadata["file"])
    print("Start line:", document.metadata["start_line"])
    print("End line:", document.metadata["end_line"])
    print(document.page_content[:300])


print("\n[5] ANALYZING SOURCE CODE")

analyzer = CodeAnalyzer()
analysis = analyzer.analyze(files)


print("\n[6] BUILDING DEPENDENCY GRAPH")

builder = RepositoryGraphBuilder()
graph = builder.build(analysis)


print("\nDEPENDENCY RELATIONSHIPS")

for source, target in list(graph.edges())[:20]:
    print(f"{source} --> {target}")


print("\nREPOSITORY ANALYSIS COMPLETED")
