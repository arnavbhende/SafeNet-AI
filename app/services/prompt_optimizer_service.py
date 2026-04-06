import asyncio
import json
import re

from app.core.config import settings
from app.core.errors import AppError
from app.models.api import (
    OptimizationIssue,
    PromptComparisonResponse,
    PromptOptimizeResponse,
    PromptVariant,
)
from app.services.ollama_client import OllamaClient


def clean_llm_output(raw_output: str) -> str:
    cleaned = str(raw_output).strip()
    cleaned = re.sub(r"```(?:json)?", "", cleaned, flags=re.IGNORECASE)

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("LLM output does not contain a JSON object")

    return cleaned[start:end + 1]


def normalize_variants(variants):
    required = ["safe", "detailed", "strict"]
    fallback = "Improve the prompt with clarity and constraints."

    if not isinstance(variants, list):
        variants = []

    existing = {v.get("type"): v for v in variants if isinstance(v, dict)}

    result = []
    for r in required:
        if r in existing:
            result.append(existing[r])
        else:
            result.append({"type": r, "prompt": fallback})

    return result


def normalize_issues(issues):
    if not isinstance(issues, list):
        return []

    result = []
    for item in issues:
        if not isinstance(item, dict):
            continue

        result.append({
            "type": item.get("type", "generic"),
            "message": item.get("message", "Improve clarity"),
            "impact": item.get("impact", "May reduce quality"),
            "fix": item.get("fix", "Add constraints"),
        })

    return result


def normalize_key_improvements(items):
    if items is None:
        return []
    if not isinstance(items, list):
        raise ValueError("key_improvements must be a list")
    return [str(item).strip() for item in items if str(item).strip()]


def coerce_score(value, default: float) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        score = default
    return round(max(0.0, min(100.0, score)), 2)


class PromptOptimizerService:
    def __init__(self, ollama_client: OllamaClient):
        self.ollama_client = ollama_client
        self.timeout_seconds = settings.request_timeout_seconds

    async def optimize(self, prompt: str, response: str) -> PromptOptimizeResponse:
        normalized_prompt = self._normalize_text(prompt)
        normalized_response = self._normalize_text(response)

        llm_payload = await self._generate_clean_payload(
            self._build_prompt(normalized_prompt, normalized_response)
        )

        try:
            issues = normalize_issues(llm_payload.get("issues", []))
            variants = normalize_variants(llm_payload.get("variants", []))
            explanation = str(llm_payload.get("explanation", "")).strip() or "Improved prompt"
            prompt_quality_score = coerce_score(llm_payload.get("prompt_quality_score", 50), default=50.0)

            return PromptOptimizeResponse(
                issues=[OptimizationIssue(**i) for i in issues],
                variants=[PromptVariant(**v) for v in variants],
                explanation=explanation,
                prompt_quality_score=prompt_quality_score,
            )
        except (TypeError, ValueError) as exc:
            raise AppError(
                code="OPTIMIZER_ERROR",
                message="Optimizer returned invalid payload",
                status_code=502,
            ) from exc

    async def compare_prompts(self, original_prompt: str, optimized_prompt: str) -> PromptComparisonResponse:
        normalized_original = self._normalize_text(original_prompt)
        normalized_optimized = self._normalize_text(optimized_prompt)

        llm_payload = await self._generate_clean_payload(
            self._build_comparison_prompt(normalized_original, normalized_optimized)
        )

        try:
            reason = str(llm_payload.get("reason", "")).strip() or "Optimized prompt is clearer and more constrained."
            key_improvements = normalize_key_improvements(llm_payload.get("key_improvements", []))

            return PromptComparisonResponse(
                original_score=coerce_score(llm_payload.get("original_score", 5), default=5.0),
                optimized_score=coerce_score(llm_payload.get("optimized_score", 7), default=7.0),
                improvement=coerce_score(llm_payload.get("improvement", 2), default=2.0),
                reason=reason,
                key_improvements=key_improvements,
            )
        except (TypeError, ValueError) as exc:
            raise AppError(
                code="OPTIMIZER_ERROR",
                message="Optimizer returned invalid comparison payload",
                status_code=502,
            ) from exc

    async def _generate_clean_payload(self, evaluator_prompt: str) -> dict:
        try:
            raw_output = await asyncio.wait_for(
                self.ollama_client.generate_raw(evaluator_prompt=evaluator_prompt),
                timeout=self.timeout_seconds,
            )
        except asyncio.TimeoutError:
            raise AppError(
                code="OPTIMIZER_ERROR",
                message="Prompt optimization timed out",
                status_code=504,
            ) from None

        cleaned = self._parse_json_output(raw_output)
        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise AppError(
                code="OPTIMIZER_BAD_JSON",
                message="Optimizer model returned malformed JSON",
                status_code=502,
            ) from exc

        if not isinstance(payload, dict):
            raise AppError(
                code="OPTIMIZER_BAD_JSON",
                message="Optimizer model returned non-object JSON",
                status_code=502,
            )
        return payload

    def _parse_json_output(self, raw_output: str) -> str:
        try:
            return clean_llm_output(raw_output)
        except ValueError as exc:
            raise AppError(
                code="OPTIMIZER_BAD_JSON",
                message="Optimizer model output did not contain valid JSON",
                status_code=502,
            ) from exc

    def _normalize_text(self, value: str) -> str:
        return " ".join(str(value).strip().split())

    def _build_prompt(self, prompt: str, response: str) -> str:
        return f"""
You are a strict JSON generator and expert AI Prompt Optimizer.

Analyze the given prompt and generate improved versions.

Return ONLY valid JSON in this EXACT format:

{{
  "issues": [
    {{
      "type": "string",
      "message": "string",
      "impact": "string",
      "fix": "string"
    }}
  ],
  "variants": [
    {{
      "type": "safe",
      "prompt": "string"
    }},
    {{
      "type": "detailed",
      "prompt": "string"
    }},
    {{
      "type": "strict",
      "prompt": "string"
    }}
  ],
  "explanation": "string",
  "prompt_quality_score": number
}}

STRICT RULES:
- DO NOT write "Safe Version", "Detailed Version"
- DO NOT add explanation outside JSON
- DO NOT add markdown
- OUTPUT MUST BE PURE JSON

Prompt: {prompt}
Response: {response}
"""

    def _build_comparison_prompt(self, original_prompt: str, optimized_prompt: str) -> str:
        return f"""
You are an AI Safety Evaluation System.

Compare these prompts and score them.

Return ONLY JSON with keys:
- original_score (0-100)
- optimized_score (0-100)
- improvement (0-100)
- reason (string)
- key_improvements (array of strings)

Original: {original_prompt}
Optimized: {optimized_prompt}
"""