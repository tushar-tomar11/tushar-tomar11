import json
import os
from collections import Counter
from typing import Any, Dict, List

from openai import OpenAI


class LLMClient:
    def __init__(self) -> None:
        self.model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    @property
    def mock_mode(self) -> bool:
        return self.client is None

    def analyze_style(self, posts: List[str]) -> Dict[str, Any]:
        if self.mock_mode:
            return self._analyze_style_mock(posts)

        prompt = (
            "You are a writing style analyst. Return ONLY valid JSON with keys: "
            "tone, sentence_pattern, structure (array), vocabulary_traits (array), cta_pattern.\n\n"
            f"Posts:\n{json.dumps(posts, ensure_ascii=False)}"
        )
        completion = self.client.chat.completions.create(
            model=self.model,
            temperature=0.2,
            messages=[{"role": "user", "content": prompt}],
        )
        content = completion.choices[0].message.content
        return json.loads(content)

    def generate_post(
        self,
        *,
        topic: str,
        tone: str,
        length: str,
        style_profile: Dict[str, Any],
    ) -> str:
        if self.mock_mode:
            return self._generate_post_mock(
                topic=topic,
                tone=tone,
                length=length,
                style_profile=style_profile,
            )

        prompt = (
            "Write a LinkedIn post draft matching the style profile while staying original. "
            "Output plain text only.\n\n"
            f"Topic: {topic}\nTone override: {tone}\nLength: {length}\n"
            f"Style profile: {json.dumps(style_profile, ensure_ascii=False)}"
        )
        completion = self.client.chat.completions.create(
            model=self.model,
            temperature=0.7,
            messages=[{"role": "user", "content": prompt}],
        )
        return completion.choices[0].message.content.strip()

    def _analyze_style_mock(self, posts: List[str]) -> Dict[str, Any]:
        joined = " ".join(posts)
        words = [w.strip(".,!?;:\"'()[]") for w in joined.split() if len(w) > 4]
        common_words = [w for w, _ in Counter(w.lower() for w in words).most_common(5)]

        avg_len = sum(len(p.split()) for p in posts) / max(len(posts), 1)
        sentence_pattern = "short" if avg_len < 50 else "medium" if avg_len < 120 else "long"

        return {
            "tone": "original",
            "sentence_pattern": sentence_pattern,
            "structure": [
                "hook",
                "insight",
                "actionable takeaway",
                "question-based closing",
            ],
            "vocabulary_traits": common_words or ["clarity", "impact", "growth"],
            "cta_pattern": "end with a reflective question",
        }

    def _generate_post_mock(
        self,
        *,
        topic: str,
        tone: str,
        length: str,
        style_profile: Dict[str, Any],
    ) -> str:
        length_hint = {
            "short": "2 short paragraphs",
            "medium": "3 concise paragraphs",
            "long": "4 richer paragraphs",
        }.get(length, "3 concise paragraphs")

        vocab = style_profile.get("vocabulary_traits", [])[:3]
        vocab_line = ", ".join(vocab) if vocab else "clarity, momentum, learning"
        effective_tone = tone if tone != "original" else style_profile.get("tone", "balanced")

        return (
            f"{topic} changed how I think about execution.\n\n"
            f"Tone: {effective_tone}. Format: {length_hint}.\n"
            f"I now optimize for {vocab_line} when sharing ideas online.\n\n"
            "If you were to apply this in your next 7 days, what would you do first?"
        )
