
import re
import hashlib

from collections import defaultdict
from rank_bm25 import BM25Okapi


class HybridRetriever:

    def __init__(
        self,
        documents,
        vector_store,
        rrf_constant=60,
        dense_weight=1.0,
        sparse_weight=1.0
    ):

        if not documents:
            raise ValueError("Documents cannot be empty")

        self.documents = documents
        self.vector_store = vector_store
        self.rrf_constant = rrf_constant
        self.dense_weight = dense_weight
        self.sparse_weight = sparse_weight

        self.tokenized_corpus = [
            self.tokenize(doc.page_content)
            for doc in documents
        ]

        self.bm25 = BM25Okapi(
            self.tokenized_corpus
        )

        print(
            f"[HybridRetriever] Initialized with "
            f"{len(documents)} documents",
            flush=True
        )

    @staticmethod
    def tokenize(text):

        text = re.sub(
            r"([a-z0-9])([A-Z])",
            r"\1 \2",
            text
        )

        text = text.replace("_", " ")

        return re.findall(
            r"[a-zA-Z0-9]+",
            text.lower()
        )

    @staticmethod
    def document_id(document):

        metadata = document.metadata

        identity = (
            f"{metadata.get('file', '')}:"
            f"{metadata.get('start_line', '')}:"
            f"{metadata.get('end_line', '')}:"
            f"{document.page_content}"
        )

        return hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()

    def dense_search(self, query, k=20):

        results = (
            self.vector_store.similarity_search_with_score(
                query,
                k=min(k, len(self.documents))
            )
        )

        return [
            {
                "document": document,
                "rank": rank,
                "dense_distance": float(distance)
            }
            for rank, (document, distance)
            in enumerate(results, start=1)
        ]

    def sparse_search(self, query, k=20):

        query_tokens = self.tokenize(query)

        if not query_tokens:
            return []

        scores = self.bm25.get_scores(
            query_tokens
        )

        query_terms = set(query_tokens)

        candidates = [
            index
            for index, tokens
            in enumerate(self.tokenized_corpus)
            if query_terms.intersection(tokens)
        ]

        ranked_indices = sorted(
            candidates,
            key=lambda index: (
                -float(scores[index]),
                index
            )
        )[:k]

        return [
            {
                "document": self.documents[index],
                "rank": rank,
                "bm25_score": float(scores[index])
            }
            for rank, index
            in enumerate(ranked_indices, start=1)
        ]

    def reciprocal_rank_fusion(
        self,
        dense_results,
        sparse_results
    ):

        fused_scores = defaultdict(float)
        evidence = {}

        for result in dense_results:

            document = result["document"]
            doc_id = self.document_id(document)

            fused_scores[doc_id] += (
                self.dense_weight /
                (self.rrf_constant + result["rank"])
            )

            evidence[doc_id] = {
                "document": document,
                "dense_rank": result["rank"],
                "dense_distance": result["dense_distance"],
                "sparse_rank": None,
                "bm25_score": None
            }

        for result in sparse_results:

            document = result["document"]
            doc_id = self.document_id(document)

            fused_scores[doc_id] += (
                self.sparse_weight /
                (self.rrf_constant + result["rank"])
            )

            if doc_id not in evidence:

                evidence[doc_id] = {
                    "document": document,
                    "dense_rank": None,
                    "dense_distance": None,
                    "sparse_rank": None,
                    "bm25_score": None
                }

            evidence[doc_id]["sparse_rank"] = (
                result["rank"]
            )

            evidence[doc_id]["bm25_score"] = (
                result["bm25_score"]
            )

        ranked_ids = sorted(
            fused_scores,
            key=lambda doc_id: (
                -fused_scores[doc_id],
                doc_id
            )
        )

        results = []

        for rank, doc_id in enumerate(
            ranked_ids, start=1
        ):

            result = evidence[doc_id]

            result["rrf_score"] = fused_scores[doc_id]
            result["final_rank"] = rank

            results.append(result)

        return results

    def search(
        self,
        query,
        k=8,
        candidate_k=20,
        mode="hybrid"
    ):

        if not query.strip():
            raise ValueError("Query cannot be empty")

        if k <= 0 or candidate_k <= 0:
            raise ValueError(
                "Retrieval limits must be positive"
            )

        if mode not in {
            "dense",
            "sparse",
            "hybrid"
        }:
            raise ValueError(
                f"Unsupported retrieval mode: {mode}"
            )

        candidate_k = max(k, candidate_k)

        dense_results = []
        sparse_results = []

        if mode in {"dense", "hybrid"}:

            dense_results = self.dense_search(
                query,
                k=candidate_k
            )

        if mode in {"sparse", "hybrid"}:

            sparse_results = self.sparse_search(
                query,
                k=candidate_k
            )

        results = self.reciprocal_rank_fusion(
            dense_results,
            sparse_results
        )[:k]

        print(
            f"[HybridRetriever] Mode: {mode}",
            flush=True
        )

        print(
            f"[HybridRetriever] Dense candidates: "
            f"{len(dense_results)}",
            flush=True
        )

        print(
            f"[HybridRetriever] Sparse candidates: "
            f"{len(sparse_results)}",
            flush=True
        )

        print(
            f"[HybridRetriever] Final results: "
            f"{len(results)}",
            flush=True
        )

        return results
