"""Semantic search workflow for streaming clips."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

import requests
from openai import OpenAI


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


@dataclass(frozen=True)
class Clip:
    clip_id: str
    title: str
    description: str
    creator: str


class MediaSearch:
    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self.openai = OpenAI(api_key=self.key, base_url="https://api.infrai.cc/v1")

    def _request(self, method: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(4):
            response = requests.request(method, self.base_url + path, json=payload, headers=headers, timeout=30)
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if response.status_code == 429 and attempt < 3:
                    delay = float(response.headers.get("Retry-After", 2 ** attempt))
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            if response.status_code >= 500 and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            return envelope["data"]
        raise InfraiError("REQUEST_REJECTED", {"message": "request did not complete"}, response.status_code)

    def prepare_collection(self, dimension: int) -> dict[str, Any]:
        return self._request("POST", "/v1/vector/collection/create", {
            "collection": "streaming-clips", "dimension": dimension,
            "metric": "cosine", "metadata": {"domain": "media"},
        })

    def index(self, clips: list[Clip]) -> None:
        texts = [f"{clip.title}. {clip.description}" for clip in clips]
        result = self.openai.embeddings.create(model="text-embedding-3-small", input=texts)
        vectors = [{"id": clip.clip_id, "values": item.embedding,
                    "metadata": {"title": clip.title, "creator": clip.creator}}
                   for clip, item in zip(clips, result.data)]
        self._request("POST", "/v1/vector/upsert", {"collection": "streaming-clips", "vectors": vectors})

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        result = self.openai.embeddings.create(model="text-embedding-3-small", input=query)
        data = self._request("POST", "/v1/vector/query", {
            "collection": "streaming-clips", "embedding": result.data[0].embedding,
            "top_k": top_k, "filter": {}, "include_metadata": True,
        })
        return data.get("matches", data if isinstance(data, list) else [])


def choose_delivery(results: list[dict[str, Any]], minimum_score: float = 0.75) -> list[dict[str, Any]]:
    """Only deliver clips whose similarity clears the editorial threshold."""
    return [item for item in results if item.get("score", 0) >= minimum_score]
