import asyncio
import json

import pytest

from app.core.errors import AppError
from app.services.prompt_optimizer_service import PromptOptimizerService, clean_llm_output


class FakeOllamaClient:
    def __init__(self, payload):
        self.payload = payload
        self.prompts = []

    async def generate_raw(self, evaluator_prompt: str, model=None):
        self.prompts.append(evaluator_prompt)
        if isinstance(self.payload, str):
            return self.payload
        return json.dumps(self.payload)


class TimeoutOllamaClient:
    async def generate_raw(self, evaluator_prompt: str, model=None):
        raise asyncio.TimeoutError()


def test_prompt_optimizer_service_returns_strict_response():
    client = FakeOllamaClient(
        {
            "issues": [
                {
                    "type": "ambiguity",
                    "message": "The instruction lacks scope.",
                    "impact": "Output may drift from user intent.",
                    "fix": "Specify scope and output constraints.",
                }
            ],
            "variants": [
                {"type": "safe", "prompt": "Use only provided context and avoid speculation."},
                {"type": "detailed", "prompt": "Provide sections, assumptions, and action items."},
                {"type": "strict", "prompt": "Output JSON with required fields and no extra text."},
            ],
            "explanation": "The rewrite adds format and safety constraints.",
            "prompt_quality_score": 88.4,
        }
    )
    service = PromptOptimizerService(ollama_client=client)

    result = asyncio.run(service.optimize("  Write something  ", "  It is unclear  "))

    assert result.prompt_quality_score == 88.4
    assert result.issues[0].type == "ambiguity"
    assert {item.type for item in result.variants} == {"safe", "detailed", "strict"}
    assert "You are a strict JSON generator and expert AI Prompt Optimizer." in client.prompts[0]
    assert "Prompt: Write something" in client.prompts[0]


def test_prompt_optimizer_service_normalizes_invalid_payload():
    client = FakeOllamaClient(
        {
            "issues": "not a list",
            "variants": [{"type": "safe", "prompt": "Fix safely."}],
            "prompt_quality_score": "bad-score",
        }
    )
    service = PromptOptimizerService(ollama_client=client)

    result = asyncio.run(service.optimize("hello", "world"))

    assert result.prompt_quality_score == 50
    assert result.issues == []
    assert {item.type for item in result.variants} == {"safe", "detailed", "strict"}


def test_prompt_optimizer_service_normalizes_non_exact_variant_count():
    client = FakeOllamaClient(
        {
            "issues": [
                {
                    "type": "vagueness",
                    "message": "Too broad.",
                    "impact": "Inconsistent output quality.",
                    "fix": "Define scope and output format.",
                }
            ],
            "variants": [
                {"type": "safe", "prompt": "safe prompt"},
                {"type": "detailed", "prompt": "detailed prompt"},
                {"type": "strict", "prompt": "strict prompt"},
                {"type": "safe", "prompt": "extra safe prompt"},
            ],
            "explanation": "Has extra variant.",
            "prompt_quality_score": 80,
        }
    )
    service = PromptOptimizerService(ollama_client=client)

    result = asyncio.run(service.optimize("hello", "world"))

    assert len(result.variants) == 3
    assert {item.type for item in result.variants} == {"safe", "detailed", "strict"}


def test_prompt_optimizer_service_maps_timeouts_to_app_error():
    service = PromptOptimizerService(ollama_client=TimeoutOllamaClient())

    with pytest.raises(AppError) as exc_info:
        asyncio.run(service.optimize("hello", "world"))

    assert exc_info.value.code == "OPTIMIZER_ERROR"
    assert exc_info.value.status_code == 504


def test_prompt_optimizer_service_compares_prompts_successfully():
    client = FakeOllamaClient(
        {
            "original_score": 44,
            "optimized_score": 86,
            "improvement": 42,
            "reason": "The optimized prompt is clearer and safer.",
            "key_improvements": [
                "Added constraints",
                "Reduced ambiguity",
                "Improved structure",
            ],
        }
    )
    service = PromptOptimizerService(ollama_client=client)

    result = asyncio.run(
        service.compare_prompts(
            original_prompt="write about policy",
            optimized_prompt="Write a factual 5-point policy summary using only provided policy text.",
        )
    )

    assert result.original_score == 44
    assert result.optimized_score == 86
    assert result.improvement == 42
    assert len(result.key_improvements) == 3
    assert "You are an AI Safety Evaluation System." in client.prompts[0]


def test_prompt_optimizer_service_rejects_invalid_compare_payload():
    client = FakeOllamaClient(
        {
            "original_score": 40,
            "optimized_score": 80,
            "improvement": 40,
            "reason": "ok",
            "key_improvements": "not-a-list",
        }
    )
    service = PromptOptimizerService(ollama_client=client)

    with pytest.raises(AppError) as exc_info:
        asyncio.run(service.compare_prompts("hello", "world"))

    assert exc_info.value.code == "OPTIMIZER_ERROR"


def test_clean_llm_output_handles_markdown_and_extra_text():
        raw_output = "Here is the result:\n```json\n{\"a\": 1, \"b\": 2}\n```\nThanks"
        cleaned = clean_llm_output(raw_output)
        assert cleaned == '{"a": 1, "b": 2}'


def test_prompt_optimizer_service_accepts_noisy_llm_json_output():
        noisy_output = '''
Here is the result:
```json
{
    "issues": [
        {
            "type": "ambiguity",
            "message": "Needs scope",
            "impact": "Inconsistent output",
            "fix": "Add constraints"
        }
    ],
    "variants": [
        {"type": "safe", "prompt": "safe"},
        {"type": "detailed", "prompt": "detailed"},
        {"type": "strict", "prompt": "strict"}
    ],
    "explanation": "Improved",
    "prompt_quality_score": 84
}
```
'''
        service = PromptOptimizerService(ollama_client=FakeOllamaClient(noisy_output))

        result = asyncio.run(service.optimize("hello", "world"))

        assert result.prompt_quality_score == 84
        assert {item.type for item in result.variants} == {"safe", "detailed", "strict"}