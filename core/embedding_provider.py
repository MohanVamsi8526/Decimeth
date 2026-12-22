import math
import os
import re
import time

from functools import lru_cache

import requests
from langchain_core.embeddings import Embeddings

from config import LOCAL_EMBEDDING_MODEL


CLOUDFLARE_MODEL = "@cf/baai/bge-small-en-v1.5"


def embedding_provider_name():

    provider = os.getenv(
        "EMBEDDING_PROVIDER", "local"
    ).strip().lower()

    if provider not in {
        "local",
        "nvidia",
        "cloudflare"
    }:

        raise ValueError(
            "EMBEDDING_PROVIDER must be "
            "local, nvidia or cloudflare"
        )

    return provider


def cloud_embedding_enabled():

    return embedding_provider_name() in {
        "nvidia",
        "cloudflare"
    }


def embedding_model_name():

    provider = embedding_provider_name()

    if provider == "cloudflare":

        return CLOUDFLARE_MODEL

    if provider == "nvidia":

        return os.getenv(
            "NVIDIA_EMBEDDING_MODEL",
            "nvidia/nemotron-3.5-embed-1b"
        ).strip()

    return LOCAL_EMBEDDING_MODEL


def embedding_cache_key():

    provider = embedding_provider_name()

    return (
        provider,
        embedding_model_name(),
        "cls-normalized-v1"
        if provider == "cloudflare"
        else "normalized-v1"
    )


def normalize_vector(vector):

    if not isinstance(vector, list) or not vector:

        raise RuntimeError(
            "Invalid embedding returned"
        )

    vector = [
        float(value)
        for value in vector
    ]

    if not all(
        math.isfinite(value)
        for value in vector
    ):

        raise RuntimeError(
            "Non-finite embedding returned"
        )

    norm = math.sqrt(
        math.fsum(
            value * value
            for value in vector
        )
    )

    if not math.isfinite(norm) or norm <= 0:

        raise RuntimeError(
            "Invalid embedding norm"
        )

    return [
        value / norm
        for value in vector
    ]


class EmbeddingHTTPError(RuntimeError):

    def __init__(
        self,
        provider,
        status,
        length_error=False
    ):

        super().__init__(
            f"{provider} embedding request "
            f"failed (HTTP {status})"
        )

        self.status = status

        self.length_error = length_error


def is_length_error(status, body):

    if status == 413:

        return True

    if status not in {200, 400, 422}:

        return False

    text = body.lower()

    return (
        "too long" in text
        or "too many tokens" in text
        or "token limit" in text
        or "input length" in text
        or "sequence length" in text
        or "maximum context" in text
        or (
            "512" in text
            and (
                "token" in text
                or "length" in text
            )
        )
    )


def request_json(
    provider,
    url,
    headers,
    payload
):

    retryable = {
        429, 500, 502, 503, 504
    }

    for attempt in range(3):

        try:

            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=(10, 60),
                allow_redirects=False
            )

        except requests.RequestException:

            if attempt == 2:

                raise RuntimeError(
                    f"{provider} embedding API "
                    "is unreachable"
                ) from None

            time.sleep(
                2 ** (attempt + 1)
            )

            continue

        status = response.status_code

        if (
            status in retryable
            and attempt < 2
        ):

            delay = 2 ** (attempt + 1)

            retry_after = response.headers.get(
                "Retry-After"
            )

            if retry_after:

                try:

                    wait = float(retry_after)

                except (ValueError, TypeError):

                    raise RuntimeError(
                        f"{provider} requested a retry; "
                        "try again later"
                    ) from None

                if (
                    not math.isfinite(wait)
                    or wait > 60
                ):

                    raise RuntimeError(
                        f"{provider} rate limit reached; "
                        "try again later"
                    )

                delay = max(delay, wait)

            time.sleep(delay)

            continue

        if status != 200:

            raise EmbeddingHTTPError(
                provider,
                status,
                is_length_error(
                    status,
                    response.text
                )
            )

        try:

            data = response.json()

        except ValueError:

            raise RuntimeError(
                f"{provider} returned invalid JSON"
            ) from None

        if not isinstance(data, dict):

            raise RuntimeError(
                f"{provider} returned an invalid response"
            )

        return data

    raise RuntimeError(
        f"{provider} embedding request "
        "failed after retries"
    )


# ==========================================
# CLOUDFLARE EMBEDDING PROVIDER
# ==========================================

class CloudflareEmbeddings(Embeddings):

    def __init__(self, model):

        account = os.getenv(
            "CLOUDFLARE_ACCOUNT_ID", ""
        ).strip()

        token = os.getenv(
            "CLOUDFLARE_API_TOKEN", ""
        ).strip()

        if not re.fullmatch(
            r"[a-fA-F0-9]{32}", account
        ):

            raise RuntimeError(
                "Missing or invalid CLOUDFLARE_ACCOUNT_ID"
            )

        if not token:

            raise RuntimeError(
                "CLOUDFLARE_API_TOKEN is required"
            )

        self.url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{account}/ai/run/{model}"
        )

        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json"
        }

        self.batch_size = 8

    def _request_batch(self, texts):

        data = request_json(
            "Cloudflare",
            self.url,
            self.headers,
            {
                "text": texts,
                "pooling": "cls"
            }
        )

        if data.get("success") is not True:

            raise EmbeddingHTTPError(
                "Cloudflare",
                200,
                is_length_error(
                    200,
                    str(data.get("errors", ""))
                )
            )

        result = data.get("result")

        if not isinstance(result, dict):

            raise RuntimeError(
                "Cloudflare returned an invalid result"
            )

        vectors = result.get("data")

        if (
            not isinstance(vectors, list)
            or len(vectors) != len(texts)
        ):

            raise RuntimeError(
                "Cloudflare returned the wrong "
                "number of embeddings"
            )

        if result.get("pooling") not in {
            None, "cls"
        }:

            raise RuntimeError(
                "Cloudflare did not use CLS pooling"
            )

        output = []

        for vector in vectors:

            vector = normalize_vector(vector)

            if len(vector) != 384:

                raise RuntimeError(
                    "Cloudflare returned an unexpected "
                    "embedding dimension"
                )

            output.append(vector)

        return output

    def _embed_with_length_fallback(self, texts):

        try:

            return self._request_batch(texts)

        except EmbeddingHTTPError as error:

            if not error.length_error:

                raise

            # Split oversized batches.

            if len(texts) > 1:

                middle = len(texts) // 2

                return (
                    self._embed_with_length_fallback(
                        texts[:middle]
                    )
                    +
                    self._embed_with_length_fallback(
                        texts[middle:]
                    )
                )

            # Shorten only embedding input if necessary.
            # Original repository evidence remains intact.

            text = texts[0]

            if len(text) <= 64:

                raise

            shorter = text[:len(text) // 2]

            print(
                "[Embeddings] Cloudflare input too long; "
                "shortening the embedding input only",
                flush=True
            )

            return self._embed_with_length_fallback(
                [shorter]
            )

    def embed_documents(self, texts):

        results = []

        for start in range(
            0,
            len(texts),
            self.batch_size
        ):

            results.extend(
                self._embed_with_length_fallback(
                    texts[
                        start:start + self.batch_size
                    ]
                )
            )

        return results

    def embed_query(self, text):

        return self._embed_with_length_fallback(
            [text]
        )[0]


# ==========================================
# OPTIONAL NVIDIA EMBEDDING PROVIDER
# ==========================================

class NVIDIAEmbeddings(Embeddings):

    API_URL = (
        "https://integrate.api.nvidia.com/v1/embeddings"
    )

    def __init__(self, model):

        self.model = model

        self.api_key = os.getenv(
            "NVIDIA_API_KEY", ""
        ).strip()

        if not self.api_key:

            raise RuntimeError(
                "NVIDIA_API_KEY is required"
            )

        self.batch_size = int(
            os.getenv(
                "NVIDIA_EMBEDDING_BATCH_SIZE",
                "8"
            )
        )

        if not 1 <= self.batch_size <= 32:

            raise ValueError(
                "NVIDIA_EMBEDDING_BATCH_SIZE "
                "must be between 1 and 32"
            )

        self._dimension = None

    def _request_batch(self, texts, input_type):

        response = request_json(
            "NVIDIA",
            self.API_URL,
            {
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json"
            },
            {
                "model": self.model,
                "input": texts,
                "input_type": input_type,
                "encoding_format": "float",
                "truncate": "END"
            }
        )

        data = response.get("data")

        if (
            not isinstance(data, list)
            or len(data) != len(texts)
        ):

            raise RuntimeError(
                "NVIDIA returned the wrong "
                "number of embeddings"
            )

        ordered = sorted(
            data,
            key=lambda item: item["index"]
        )

        if [
            item["index"] for item in ordered
        ] != list(range(len(texts))):

            raise RuntimeError(
                "NVIDIA returned unexpected "
                "embedding indexes"
            )

        vectors = []

        for item in ordered:

            vector = normalize_vector(
                item["embedding"]
            )

            if self._dimension is None:

                self._dimension = len(vector)

            elif len(vector) != self._dimension:

                raise RuntimeError(
                    "NVIDIA embedding dimension changed"
                )

            vectors.append(vector)

        return vectors

    def embed_documents(self, texts):

        results = []

        for start in range(
            0,
            len(texts),
            self.batch_size
        ):

            results.extend(
                self._request_batch(
                    texts[
                        start:start + self.batch_size
                    ],
                    "passage"
                )
            )

        return results

    def embed_query(self, text):

        return self._request_batch(
            [text],
            "query"
        )[0]


# ==========================================
# EMBEDDING PROVIDER SELECTION
# ==========================================

@lru_cache(maxsize=1)
def _get_embeddings(provider, model):

    if provider == "cloudflare":

        print(
            f"[Embeddings] Using Cloudflare "
            f"hosted model: {model}",
            flush=True
        )

        return CloudflareEmbeddings(model)

    if provider == "nvidia":

        print(
            f"[Embeddings] Using NVIDIA "
            f"hosted model: {model}",
            flush=True
        )

        return NVIDIAEmbeddings(model)

    # Original local research model.
    # PyTorch is imported only in local mode.

    from langchain_huggingface import HuggingFaceEmbeddings

    print(
        "[Embeddings] Loading local model...",
        flush=True
    )

    return HuggingFaceEmbeddings(
        model_name=model,
        model_kwargs={
            "device": "cpu"
        },
        encode_kwargs={
            "normalize_embeddings": True,
            "batch_size": 32
        }
    )


def get_embeddings():

    return _get_embeddings(
        embedding_provider_name(),
        embedding_model_name()
    )


get_embeddings.cache_clear = _get_embeddings.cache_clear
get_embeddings.cache_info = _get_embeddings.cache_info