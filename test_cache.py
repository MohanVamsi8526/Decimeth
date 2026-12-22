
import time
import json

from core.repository_retriever import RepositoryRetriever
from core.repository_cache import RepositoryCache
    

REPO_URL = input("Enter GitHub repository URL: ").strip()

RepositoryCache.clear()


print("\n========== FIRST REQUEST ==========\n")

start = time.perf_counter()

retriever1 = RepositoryRetriever()

retriever1.load_repository(REPO_URL)
retriever1.build_index()

cold_time = time.perf_counter() - start

print(f"\nCold cache time: {cold_time:.3f} seconds")


print("\n========== SECOND REQUEST ==========\n")

start = time.perf_counter()

retriever2 = RepositoryRetriever()

retriever2.load_repository(REPO_URL)
retriever2.build_index()

warm_time = time.perf_counter() - start

print(f"\nWarm cache time: {warm_time:.3f} seconds")


print("\n========== VALIDATION ==========\n")

assert not retriever1.cache_hit

assert retriever2.cache_hit, (
    "Cache miss: repository commit may have changed"
)

assert retriever1.commit_sha == retriever2.commit_sha

assert retriever1.files == retriever2.files

assert (
    retriever1.vector_store
    is retriever2.vector_store
)

assert (
    retriever1.hybrid_retriever
    is retriever2.hybrid_retriever
)

print("All cache validation tests passed!")


print("\n========== PERFORMANCE ==========\n")

improvement = (
    (cold_time - warm_time) / cold_time * 100
    if cold_time > 0 else 0
)

speedup = (
    cold_time / warm_time
    if warm_time > 0 else None
)

results = {
    "repository": REPO_URL,
    "commit_sha": retriever2.commit_sha,
    "cold_cache_seconds": round(cold_time, 3),
    "warm_cache_seconds": round(warm_time, 3),
    "latency_reduction_percent": round(improvement, 2),
    "speedup": (
        round(speedup, 2)
        if speedup is not None else None
    ),
    "cache_statistics": RepositoryCache.get_statistics()
}

print(json.dumps(results, indent=4))

with open(
    "cache_benchmark.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(results, file, indent=4)

print("\nResults saved to cache_benchmark.json")
