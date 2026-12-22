import io
import time
import zipfile
import tempfile
import gc
import requests

from contextlib import contextmanager
from pathlib import PurePosixPath

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

from core.embedding_provider import (
    get_embeddings,
    cloud_embedding_enabled,
    embedding_provider_name,
    embedding_model_name
)

from core.hybrid_retriever import HybridRetriever
from core.repository_cache import RepositoryCache

from config import GITHUB_TOKEN


class RepositoryRetriever:

    MAX_CLOUD_ARCHIVE_BYTES = 20 * 1024 * 1024
    MAX_CLOUD_SOURCE_BYTES = 4 * 1024 * 1024
    MAX_CLOUD_ARCHIVE_ENTRIES = 20000
    MAX_CHUNKS = 500

    SUPPORTED_EXTENSIONS = {
        ".py", ".js", ".jsx", ".ts", ".tsx",
        ".java", ".go", ".cpp", ".c", ".h",
        ".cs", ".rb", ".php", ".sql",
        ".json", ".yaml", ".yml", ".md"
    }

    IGNORED_FOLDERS = {
        "node_modules", ".git", ".venv",
        "venv", "dist", "build",
        "__pycache__", "vendor"
    }

    def __init__(self):

        self.embeddings = None
        self.vector_store = None
        self.hybrid_retriever = None

        self.files = {}
        self.documents = []
        self.last_retrieval_results = []

        self.repo_url = None
        self.commit_sha = None
        self.cache_hit = False
        self.snapshot_mode = "latest"

        self.cache_metrics = {
            "commit_lookup_seconds": 0.0,
            "repository_load_seconds": 0.0,
            "index_build_seconds": 0.0
        }

    @contextmanager
    def _download_archive(self, url, headers):

        # Local research mode.

        if not cloud_embedding_enabled():

            response = requests.get(
                url,
                headers=headers,
                timeout=90
            )

            response.raise_for_status()

            with zipfile.ZipFile(
                io.BytesIO(response.content)
            ) as archive:

                yield archive

            return

        # Cloud mode: stream repository ZIP
        # to temporary disk rather than RAM.

        with tempfile.TemporaryFile(
            mode="w+b"
        ) as temporary_file:

            with requests.get(
                url,
                headers=headers,
                timeout=(10, 90),
                stream=True
            ) as response:

                response.raise_for_status()

                size = 0

                content_length = response.headers.get(
                    "Content-Length"
                )

                if content_length:

                    try:

                        reported_size = int(
                            content_length
                        )

                    except (ValueError, TypeError):

                        reported_size = 0

                    if (
                        reported_size >
                        self.MAX_CLOUD_ARCHIVE_BYTES
                    ):

                        raise ValueError(
                            "Repository archive is too large "
                            "for cloud mode "
                            "(20 MiB download limit)"
                        )

                for chunk in response.iter_content(
                    chunk_size=64 * 1024
                ):

                    if not chunk:
                        continue

                    size += len(chunk)

                    if size > self.MAX_CLOUD_ARCHIVE_BYTES:

                        raise ValueError(
                            "Repository archive is too large "
                            "for cloud mode "
                            "(20 MiB download limit)"
                        )

                    temporary_file.write(chunk)

            temporary_file.seek(0)

            with zipfile.ZipFile(
                temporary_file
            ) as archive:

                if (
                    len(archive.infolist()) >
                    self.MAX_CLOUD_ARCHIVE_ENTRIES
                ):

                    raise ValueError(
                        "Repository contains too many "
                        "archive entries for cloud mode"
                    )

                yield archive

    def load_repository(self, repo_url, commit_sha=None):

        start_time = time.perf_counter()

        self.repo_url = RepositoryCache.normalize_url(
            repo_url
        )

        self.files = {}
        self.documents = []
        self.embeddings = None
        self.vector_store = None
        self.hybrid_retriever = None
        self.last_retrieval_results = []

        self.cache_hit = False
        self.commit_sha = None

        self.cache_metrics = {
            "commit_lookup_seconds": 0.0,
            "repository_load_seconds": 0.0,
            "index_build_seconds": 0.0
        }

        commit_start = time.perf_counter()

        # Historical snapshot support.

        if commit_sha is not None:

            self.commit_sha = (
                RepositoryCache.validate_commit_sha(
                    commit_sha
                )
            )

            self.snapshot_mode = "historical"

            if cloud_embedding_enabled():

                RepositoryCache.verify_public_repository(
                    self.repo_url
                )

            print(
                "[Repository] Using specified commit",
                flush=True
            )

        else:

            self.snapshot_mode = "latest"

            print(
                "[Repository] Checking latest commit...",
                flush=True
            )

            self.commit_sha = (
                RepositoryCache.get_latest_commit(
                    self.repo_url
                )
            )

        self.cache_metrics[
            "commit_lookup_seconds"
        ] = round(
            time.perf_counter() - commit_start,
            3
        )

        print(
            f"[Repository] Commit: "
            f"{self.commit_sha[:12]}",
            flush=True
        )

        print(
            f"[Repository] Snapshot mode: "
            f"{self.snapshot_mode}",
            flush=True
        )

        cached = RepositoryCache.get(
            self.repo_url,
            self.commit_sha
        )

        if cached is not None:

            self.files = cached["files"].copy()

            self.documents = list(
                cached["documents"]
            )

            self.embeddings = cached["embeddings"]

            self.vector_store = cached["vector_store"]

            self.hybrid_retriever = cached[
                "hybrid_retriever"
            ]

            self.cache_hit = True

            self.cache_metrics[
                "repository_load_seconds"
            ] = round(
                time.perf_counter() - start_time,
                3
            )

            print(
                "[Repository] Reusing cached repository",
                flush=True
            )

            print(
                f"[Repository] Loaded "
                f"{len(self.files)} cached files",
                flush=True
            )

            return self.files

        # Release previous cloud index before
        # allocating a new repository snapshot.

        if cloud_embedding_enabled():

            RepositoryCache.prepare_for_build()

            gc.collect()

        owner, repo = self.repo_url.split("/")[-2:]

        headers = {
            "Accept": "application/vnd.github+json"
        }

        if GITHUB_TOKEN:

            headers["Authorization"] = (
                f"Bearer {GITHUB_TOKEN}"
            )

        # Download exact requested commit.

        url = (
            f"https://api.github.com/repos/"
            f"{owner}/{repo}/zipball/{self.commit_sha}"
        )

        print(
            "[Repository] Downloading repository snapshot...",
            flush=True
        )

        source_bytes = 0

        with self._download_archive(
            url,
            headers
        ) as archive:

            for item in archive.infolist():

                if item.is_dir():
                    continue

                parts = PurePosixPath(
                    item.filename
                ).parts[1:]

                if not parts:
                    continue

                path = "/".join(parts)

                if any(
                    part in self.IGNORED_FOLDERS
                    for part in parts
                ):

                    continue

                if any(
                    part.startswith(".env")
                    for part in parts
                ):

                    continue

                if path.endswith((
                    "package-lock.json",
                    "composer.lock"
                )):

                    continue

                extension = PurePosixPath(
                    path
                ).suffix.lower()

                if extension not in self.SUPPORTED_EXTENSIONS:
                    continue

                if item.file_size > 100_000:
                    continue

                if (
                    cloud_embedding_enabled()
                    and source_bytes + item.file_size >
                    self.MAX_CLOUD_SOURCE_BYTES
                ):

                    raise ValueError(
                        "Repository source exceeds "
                        "the 4 MiB cloud indexing limit"
                    )

                raw_content = archive.read(item)

                content = raw_content.decode(
                    "utf-8",
                    errors="replace"
                )

                if content.strip():

                    self.files[path] = content

                    source_bytes += len(
                        raw_content
                    )

                    if (
                        cloud_embedding_enabled()
                        and len(self.files) > self.MAX_CHUNKS
                    ):

                        raise ValueError(
                            "Repository exceeds the "
                            "500-chunk cloud indexing limit"
                        )

        if not self.files:

            raise ValueError(
                "No supported source files found"
            )

        self.cache_metrics[
            "repository_load_seconds"
        ] = round(
            time.perf_counter() - start_time,
            3
        )

        print(
            f"[Repository] Loaded "
            f"{len(self.files)} files",
            flush=True
        )

        return self.files

    def build_index(self):

        start_time = time.perf_counter()

        if (
            self.cache_hit
            and self.vector_store is not None
            and self.hybrid_retriever is not None
        ):

            print(
                "[FAISS] Reusing cached vector index",
                flush=True
            )

            print(
                "[BM25] Reusing cached sparse index",
                flush=True
            )

            self.cache_metrics[
                "index_build_seconds"
            ] = 0.0

            return

        if not self.files:

            raise ValueError(
                "Load repository before building indexes"
            )

        self.documents = []
        self.vector_store = None
        self.hybrid_retriever = None

        chunk_size = 60
        overlap = 10

        for path, content in sorted(
            self.files.items()
        ):

            lines = content.splitlines()

            for start in range(
                0,
                len(lines),
                chunk_size - overlap
            ):

                end = min(
                    start + chunk_size,
                    len(lines)
                )

                chunk = "\n".join(
                    lines[start:end]
                )

                if not chunk.strip():
                    continue

                document = Document(
                    page_content=f"File: {path}\n{chunk}",
                    metadata={
                        "file": path,
                        "start_line": start + 1,
                        "end_line": end,
                        "commit_sha": self.commit_sha
                    }
                )

                self.documents.append(document)

                if len(self.documents) > self.MAX_CHUNKS:

                    raise ValueError(
                        "Repository exceeds current "
                        "500-chunk indexing limit"
                    )

                if end == len(lines):
                    break

        if not self.documents:

            raise ValueError(
                "No documents available for indexing"
            )

        if len(self.documents) > self.MAX_CHUNKS:

            raise ValueError(
                "Repository exceeds current "
                "500-chunk indexing limit"
            )

        print(
            f"[Repository] Created "
            f"{len(self.documents)} chunks",
            flush=True
        )

        self.embeddings = get_embeddings()

        print(
            "[FAISS] Building dense vector index...",
            flush=True
        )

        self.vector_store = FAISS.from_documents(
            self.documents,
            self.embeddings
        )

        print(
            "[BM25] Building sparse index...",
            flush=True
        )

        self.hybrid_retriever = HybridRetriever(
            documents=self.documents,
            vector_store=self.vector_store,
            rrf_constant=60,
            dense_weight=1.0,
            sparse_weight=1.0
        )

        self.cache_metrics[
            "index_build_seconds"
        ] = round(
            time.perf_counter() - start_time,
            3
        )

        if self.repo_url and self.commit_sha:

            RepositoryCache.store(
                self.repo_url,
                self.commit_sha,
                {
                    "files": self.files.copy(),
                    "documents": list(self.documents),
                    "embeddings": self.embeddings,
                    "vector_store": self.vector_store,
                    "hybrid_retriever": self.hybrid_retriever
                }
            )

        print(
            "[Repository] Hybrid indexes ready",
            flush=True
        )

    def retrieve(
        self,
        parsed_decision,
        k=8,
        mode="hybrid"
    ):

        if self.hybrid_retriever is None:

            raise ValueError(
                "Build repository indexes first"
            )

        query = " ".join([
            parsed_decision.intent,
            parsed_decision.category,
            *parsed_decision.entities,
            *parsed_decision.constraints,
            *parsed_decision.search_terms
        ])

        results = self.hybrid_retriever.search(
            query=query,
            k=k,
            candidate_k=max(20, k * 3),
            mode=mode
        )

        self.last_retrieval_results = []

        documents = []

        for result in results:

            document = result["document"]

            metadata = {
                **document.metadata,

                "retrieval_mode": mode,

                "embedding_provider":
                    embedding_provider_name(),

                "embedding_model":
                    embedding_model_name(),

                "dense_rank":
                    result["dense_rank"],

                "sparse_rank":
                    result["sparse_rank"],

                "dense_distance":
                    result["dense_distance"],

                "bm25_score":
                    result["bm25_score"],

                "rrf_score":
                    result["rrf_score"],

                "retrieval_rank":
                    result["final_rank"],

                "commit_sha":
                    self.commit_sha,

                "cache_hit":
                    self.cache_hit,

                "snapshot_mode":
                    self.snapshot_mode
            }

            enriched_document = Document(
                page_content=document.page_content,
                metadata=metadata
            )

            documents.append(
                enriched_document
            )

            self.last_retrieval_results.append(
                metadata.copy()
            )

            score = result["rrf_score"]

            score_text = (
                f"{score:.6f}"
                if score is not None
                else "N/A"
            )

            print(
                f"[Retrieval] Rank "
                f"{result['final_rank']} | "
                f"{metadata['file']} | "
                f"RRF: {score_text}",
                flush=True
            )

        return documents

    def get_retrieval_diagnostics(self):

        return [
            result.copy()
            for result in self.last_retrieval_results
        ]

    def get_cache_statistics(self):

        return {
            "repository": self.repo_url,

            "commit_sha": self.commit_sha,

            "snapshot_mode": self.snapshot_mode,

            "cache_hit": self.cache_hit,

            "embedding_provider":
                embedding_provider_name(),

            "embedding_model":
                embedding_model_name(),

            "performance":
                self.cache_metrics.copy(),

            "global_cache_statistics": (
                RepositoryCache.get_statistics()
            )
        }