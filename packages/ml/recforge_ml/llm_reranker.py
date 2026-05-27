from __future__ import annotations

import json
import logging
from typing import Any

import httpx


logger = logging.getLogger(__name__)


class OpenRouterReranker:
    def __init__(
        self,
        api_key: str | None,
        model: str,
        base_url: str,
        timeout_seconds: int = 12,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def rerank(
        self,
        user_profile: dict[str, Any],
        candidates: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        if not self.api_key or not candidates:
            return None

        prompt = {
            "task": "rerank_recommendations",
            "rules": [
                "Rank only the provided candidate ids.",
                "Do not invent facts not present in the metadata.",
                "Keep each rationale under 20 words.",
                "Return strict JSON only.",
            ],
            "user_profile": user_profile,
            "candidates": [
                {
                    "id": c["id"],
                    "title": c["title"],
                    "genres": c.get("genres", []),
                    "overview": c.get("overview", ""),
                    "tags": c.get("tags", []),
                }
                for c in candidates
            ],
            "response_schema": {
                "ranked_ids": ["candidate ids in best-to-worst order"],
                "rationale_by_id": {"candidate_id": "short rationale"},
            },
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a careful recommendation reranker. Return strict JSON only.",
                },
                {"role": "user", "content": json.dumps(prompt)},
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                response.raise_for_status()
            raw_content = response.json()["choices"][0]["message"]["content"]
            parsed = json.loads(raw_content)
            candidate_ids = {str(c["id"]) for c in candidates}
            ranked_ids = [int(item_id) for item_id in parsed.get("ranked_ids", []) if str(item_id) in candidate_ids]
            if not ranked_ids:
                return None
            rationale_by_id = {
                str(item_id): parsed.get("rationale_by_id", {}).get(str(item_id), "")
                for item_id in ranked_ids
            }
            return {"ranked_ids": ranked_ids, "rationale_by_id": rationale_by_id}
        except Exception as exc:
            logger.warning("OpenRouter rerank failed: %s", exc)
            return None

