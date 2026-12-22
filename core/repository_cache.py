
import time
import re
import requests

from collections import OrderedDict
from threading import RLock
from urllib.parse import urlparse

from config import GITHUB_TOKEN, LOCAL_EMBEDDING_MODEL


class RepositoryCache:

    _cache = OrderedDict()
    _lock = RLock()

    _hits = 0
    _misses = 0

    MAX_REPOSITORIES = 5
    TTL_SECONDS = 3600
    INDEX_VERSION = "decimeth-hybrid-v1"

    @staticmethod
    def normalize_url(repo_url):

        parsed = urlparse(repo_url.strip())
        parts = parsed.path.strip("/").split("/")

        if (
            parsed.scheme != "https"
            or parsed.netloc.lower() != "github.com"
            or len(parts) != 2
            or not all(parts)
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Invalid GitHub repository URL")

        owner, repo = parts
        repo = repo.removesuffix(".git")

        if not repo:
            raise ValueError("Invalid repository name")

        return f"https://github.com/{owner}/{repo}".lower()

    @staticmethod
    def validate_commit_sha(commit_sha):

        if (
            not isinstance(commit_sha, str)
            or not re.fullmatch(
                r"[a-fA-F0-9]{40}",
                commit_sha.strip()
            )
        ):
            raise ValueError(
                "A full 40-character Git commit SHA is required"
            )

        return commit_sha.strip().lower()

    @classmethod
    def get_latest_commit(cls, repo_url):

        normalized = cls.normalize_url(repo_url)

        owner, repo = normalized.split("/")[-2:]

        headers = {
            "Accept": "application/vnd.github+json"
        }

        if GITHUB_TOKEN:
            headers["Authorization"] = (
                f"Bearer {GITHUB_TOKEN}"
            )

        repository_response = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}",
            headers=headers,
            timeout=15
        )

        repository_response.raise_for_status()

        default_branch = (
            repository_response.json()["default_branch"]
        )

        commit_response = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/commits",
            headers=headers,
            params={
                "sha": default_branch,
                "per_page": 1
            },
            timeout=15
        )

        commit_response.raise_for_status()

        commits = commit_response.json()

        if not commits:
            raise ValueError("Repository has no commits")

        return cls.validate_commit_sha(
            commits[0]["sha"]
        )

    @classmethod
    def build_key(cls, repo_url, commit_sha):

        return (
            cls.normalize_url(repo_url),
            cls.validate_commit_sha(commit_sha),
            LOCAL_EMBEDDING_MODEL,
            cls.INDEX_VERSION
        )

    @classmethod
    def get(cls, repo_url, commit_sha):

        key = cls.build_key(repo_url, commit_sha)

        with cls._lock:

            entry = cls._cache.get(key)

            if entry is None:

                cls._misses += 1

                print(
                    "[RepositoryCache] CACHE MISS",
                    flush=True
                )

                return None

            age = time.monotonic() - entry["created_at"]

            if age > cls.TTL_SECONDS:

                del cls._cache[key]
                cls._misses += 1

                print(
                    "[RepositoryCache] Cache expired",
                    flush=True
                )

                return None

            cls._cache.move_to_end(key)
            cls._hits += 1

            print(
                "[RepositoryCache] CACHE HIT",
                flush=True
            )

            print(
                f"[RepositoryCache] Commit: {commit_sha[:12]}",
                flush=True
            )

            return entry["data"].copy()

    @classmethod
    def store(cls, repo_url, commit_sha, data):

        key = cls.build_key(repo_url, commit_sha)

        with cls._lock:

            # Preserve different historical snapshots.
            # Each commit has its own cache entry.

            cls._cache[key] = {
                "created_at": time.monotonic(),
                "data": data.copy()
            }

            cls._cache.move_to_end(key)

            # Bounded Least Recently Used eviction.

            while len(cls._cache) > cls.MAX_REPOSITORIES:

                cls._cache.popitem(last=False)

            print(
                "[RepositoryCache] Repository snapshot cached",
                flush=True
            )

            print(
                f"[RepositoryCache] Cached commit: {commit_sha[:12]}",
                flush=True
            )

    @classmethod
    def invalidate(cls, repo_url):

        normalized = cls.normalize_url(repo_url)

        with cls._lock:

            keys = [
                key
                for key in cls._cache
                if key[0] == normalized
            ]

            for key in keys:
                del cls._cache[key]

            return len(keys)

    @classmethod
    def clear(cls):

        with cls._lock:

            cls._cache.clear()

            cls._hits = 0
            cls._misses = 0

    @classmethod
    def get_statistics(cls):

        with cls._lock:

            total_requests = cls._hits + cls._misses

            hit_rate = (
                round(
                    cls._hits / total_requests * 100,
                    2
                )
                if total_requests else 0.0
            )

            unique_repositories = {
                key[0] for key in cls._cache
            }

            return {
                "cached_repositories": len(unique_repositories),
                "cached_snapshots": len(cls._cache),
                "cache_hits": cls._hits,
                "cache_misses": cls._misses,
                "total_cache_requests": total_requests,
                "cache_hit_rate": hit_rate,
                "max_repositories": cls.MAX_REPOSITORIES,
                "max_snapshots": cls.MAX_REPOSITORIES,
                "ttl_seconds": cls.TTL_SECONDS,
                "eviction_policy": "LRU",
                "storage_type": "in_memory",
                "snapshot_isolation": True
            }
