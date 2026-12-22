import math
import os
import time
from functools import lru_cache

import requests
from langchain_core.embeddings import Embeddings
from config import LOCAL_EMBEDDING_MODEL


def embedding_provider_name():
    provider = os.getenv(
        "EMBEDDING_PROVIDER", "local"
    ).strip().lower()

    if provider not in {"local", "nvidia"}:
        raise ValueError(
            "EMBEDDING_PROVIDER must be local or nvidia"
        )

    return provider


def cloud_embedding_enabled():
    return embedding_provider_name() == "nvidia"


def embedding_model_name():
    if cloud_embedding_enabled():
        name = os.getenv(
            "NVIDIA_EMBEDDING_MODEL",
            "nvidia/llama-nemotron-embed-1b-v2"
        ).strip()

        if not name:
            raise ValueError(
                "NVIDIA_EMBEDDING_MODEL cannot be empty"
            )

        return name

    return LOCAL_EMBEDDING_MODEL


def embedding_cache_key():
    return (
        embedding_provider_name(),
        embedding_model_name(),
        "normalized-v1"
    )


class NVIDIAEmbeddings(Embeddings):

    API_URL = (
        "https://integrate.api.nvidia.com/v1/embeddings"
    )

    RETRYABLE_STATUS = {429, 500, 502, 503, 504}

    def __init__(self, model):

        self.model = model

        self.api_key = os.getenv(
            "NVIDIA_API_KEY", ""
        ).strip()

        if not self.api_key:
            raise RuntimeError(
                "NVIDIA_API_KEY is required "
                "in NVIDIA embedding mode"
            )

        self.batch_size = int(
            os.getenv(
                "NVIDIA_EMBEDDING_BATCH_SIZE", "8"
            )
        )

        if not 1 <= self.batch_size <= 32:
            raise ValueError(
                "NVIDIA_EMBEDDING_BATCH_SIZE "
                "must be between 1 and 32"
            )

        self._dimension = None

    @staticmethod
    def _normalize(vector):

        if not isinstance(vector, list) or not vector:
            raise RuntimeError(
                "NVIDIA returned an empty or invalid embedding"
            )

        vector = [
            float(value) for value in vector
        ]

        if not all(
            math.isfinite(value) for value in vector
        ):
            raise RuntimeError(
                "NVIDIA returned a non-finite embedding"
            )

        norm = math.sqrt(
            math.fsum(value * value for value in vector)
        )

        if not math.isfinite(norm) or norm <= 0:
            raise RuntimeError(
                "NVIDIA returned an invalid embedding norm"
            )

        return [
            value / norm for value in vector
        ]

    def _request_batch(self, texts, input_type):

        payload = {
            "model": self.model,
            "input": texts,
            "input_type": input_type,
            "encoding_format": "float",
            "truncate": "END"
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json"
        }

        for attempt in range(3):

            try:

                response = requests.post(
                    self.API_URL,
                    headers=headers,
                    json=payload,
                    timeout=(10, 90),
                    allow_redirects=False
                )

            except requests.RequestException:

                if attempt == 2:
                    raise RuntimeError(
                        "NVIDIA embedding service is unreachable"
                    ) from None

                time.sleep(2 ** (attempt + 1))
                continue

            status = response.status_code

            if (
                status in self.RETRYABLE_STATUS
                and attempt < 2
            ):

                delay = 2 ** (attempt + 1)

                retry_after = response.headers.get(
                    "Retry-After"
                )

                if retry_after is not None:

                    try:
                        wait = max(
                            0.0, float(retry_after)
                        )

                    except (ValueError, TypeError):
                        raise RuntimeError(
                            "NVIDIA embedding service "
                            "requested a retry; try again later"
                        ) from None

                    if not math.isfinite(wait) or wait > 60:
                        raise RuntimeError(
                            "NVIDIA embedding rate limit "
                            "reached; try again later"
                        )

                    delay = max(delay, wait)

                time.sleep(delay)
                continue

            if status != 200:
                raise RuntimeError(
                    f"NVIDIA embedding request failed "
                    f"(HTTP {status}). "
                    "Check API access, model availability "
                    "and usage limits."
                )

            try:

                data = response.json()["data"]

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

                    vector = self._normalize(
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

            except (
                ValueError,
                TypeError,
                KeyError,
                OverflowError,
                AttributeError
            ):

                raise RuntimeError(
                    "NVIDIA returned an invalid "
                    "embedding response"
                ) from None

        raise RuntimeError(
            "NVIDIA embedding request failed after retries"
        )

    def embed_documents(self, texts):

        result = []

        for start in range(
            0,
            len(texts),
            self.batch_size
        ):

            result.extend(
                self._request_batch(
                    texts[
                        start:start + self.batch_size
                    ],
                    input_type="passage"
                )
            )

        return result

    def embed_query(self, text):

        return self._request_batch(
            [text],
            input_type="query"
        )[0]


@lru_cache(maxsize=1)
def _get_embeddings(provider, model):

    if provider == "nvidia":

        print(
            f"[Embeddings] Using NVIDIA hosted model: {model}",
            flush=True
        )

        return NVIDIAEmbeddings(model)

    # Heavy local model imported only in research mode.

    from langchain_huggingface import HuggingFaceEmbeddings

    print(
        "[Embeddings] Loading local model...",
        flush=True
    )

    return HuggingFaceEmbeddings(
        model_name=model,
        model_kwargs={"device": "cpu"},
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