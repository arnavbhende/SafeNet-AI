import asyncio
import json
import re

from pydantic import ValidationError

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
        raise ValueError("Invalid JSON")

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


class PromptOptimizerService:
    def __init__(self, ollama_client: OllamaClient):
        self.ollama_client = ollama_client
        self.timeout_seconds = settings.request_timeout_seconds

    async def optimize(self, prompt: str, response: str) -> PromptOptimizeResponse:
        llm_payload = await self._generate_clean_payload(
            self._build_prompt(prompt, response)
        )

        issues = normalize_issues(llm_payload.get("issues", []))
        variants = normalize_variants(llm_payload.get("variants", []))

        return PromptOptimizeResponse(
            issues=[OptimizationIssue(**i) for i in issues],
            variants=[PromptVariant(**v) for v in variants],
            explanation=llm_payload.get("explanation", "Improved prompt"),
            prompt_quality_score=int(float(llm_payload.get("prompt_quality_score", 50)) * 10),
        )

    async def compare_prompts(self, original_prompt: str, optimized_prompt: str) -> PromptComparisonResponse:
        llm_payload = await self._generate_clean_payload(
            self._build_comparison_prompt(original_prompt, optimized_prompt)
        )

        return PromptComparisonResponse(
            original_score=int(float(llm_payload.get("original_score", 5)) * 10),
            optimized_score=int(float(llm_payload.get("optimized_score", 7)) * 10),
            improvement=int(float(llm_payload.get("improvement", 2)) * 10),
            reason=llm_payload.get("reason", ""),
            key_improvements=llm_payload.get("key_improvements", []),
        )

    async def _generate_clean_payload(self, evaluator_prompt: str) -> dict:
        try:
            raw_output = await asyncio.wait_for(
                self.ollama_client.generate_raw(evaluator_prompt=evaluator_prompt),
                timeout=self.timeout_seconds,
            )

            print("RAW OUTPUT:", raw_output)

            try:
                cleaned = clean_llm_output(raw_output)
                parsed = json.loads(cleaned)
                return parsed

            except Exception:
                print("⚠️ JSON parse failed → using fallback")

                return {
                    "issues": [],
                    "variants": [
                        {"type": "safe", "prompt": "Rewrite clearly."},
                        {"type": "detailed", "prompt": "Add structure."},
                        {"type": "strict", "prompt": "Add constraints."}
                    ],
                    "explanation": "Fallback response",
                    "prompt_quality_score": 50
                }

        except asyncio.TimeoutError:
            return {
                "issues": [],
                "variants": [
                    {"type": "safe", "prompt": "Rewrite clearly."},
                    {"type": "detailed", "prompt": "Add structure."},
                    {"type": "strict", "prompt": "Add constraints."}
                ],
                "explanation": "Timeout fallback",
                "prompt_quality_score": 50
            }

        except Exception:
            return {
                "issues": [],
                "variants": [
                    {"type": "safe", "prompt": "Rewrite clearly."},
                    {"type": "detailed", "prompt": "Add structure."},
                    {"type": "strict", "prompt": "Add constraints."}
                ],
                "explanation": "Error fallback",
                "prompt_quality_score": 50
            }

    # ✅ FIXED: Properly placed function
    def _build_prompt(self, prompt: str, response: str) -> str:
        return f"""
You are a strict JSON generator.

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
Compare these prompts and score them.

Return JSON:
original_score, optimized_score, improvement, reason, key_improvements

Original: {original_prompt}
Optimized: {optimized_prompt}
"""