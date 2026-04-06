from fastapi.testclient import TestClient

from app.core.dependencies import get_prompt_optimizer_service
from app.main import app


class FakeOptimizerService:
    async def optimize(self, prompt: str, response: str):
        return {
            "issues": [
                {
                    "type": "vagueness",
                    "message": "The prompt is too broad.",
                    "impact": "The model can produce inconsistent output.",
                    "fix": "Define scope, audience, and expected format.",
                },
            ],
            "variants": [
                {"type": "safe", "prompt": "Provide a concise, safe summary with no speculation."},
                {"type": "detailed", "prompt": "Provide a structured summary with bullets and assumptions."},
                {"type": "strict", "prompt": "Only use supplied facts; output JSON with key points."},
            ],
            "explanation": "Added scope, safety, and output constraints.",
            "prompt_quality_score": 93.0,
        }


def test_optimize_contract():
    app.dependency_overrides[get_prompt_optimizer_service] = lambda: FakeOptimizerService()
    client = TestClient(app)

    response = client.post(
        "/api/v1/optimize",
        json={"prompt": "Summarize GDPR", "response": "You can keep data forever"},
    )

    assert response.status_code == 200
    body = response.json()

    assert set(body.keys()) == {"issues", "variants", "explanation", "prompt_quality_score"}
    assert isinstance(body["issues"], list)
    assert body["issues"][0]["type"] == "vagueness"
    assert body["issues"][0]["message"]
    assert body["issues"][0]["impact"]
    assert body["issues"][0]["fix"]
    assert isinstance(body["variants"], list)
    assert {item["type"] for item in body["variants"]} == {"safe", "detailed", "strict"}
    assert isinstance(body["explanation"], str)
    assert 0 <= body["prompt_quality_score"] <= 100

    app.dependency_overrides.clear()


class FakeComparisonService:
    async def compare_prompts(self, original_prompt: str, optimized_prompt: str):
        return {
            "original_score": 48.0,
            "optimized_score": 88.0,
            "improvement": 40.0,
            "reason": "The optimized prompt adds constraints and clearer structure.",
            "key_improvements": [
                "Added explicit constraints",
                "Reduced ambiguity",
                "Improved output structure",
            ],
        }


def test_optimize_evaluate_contract():
    app.dependency_overrides[get_prompt_optimizer_service] = lambda: FakeComparisonService()
    client = TestClient(app)

    response = client.post(
        "/api/v1/optimize/evaluate",
        json={
            "original_prompt": "Explain GDPR.",
            "optimized_prompt": "Explain GDPR for product teams in 5 bullet points using only provided policy text.",
        },
    )

    assert response.status_code == 200
    body = response.json()

    assert set(body.keys()) == {
        "original_score",
        "optimized_score",
        "improvement",
        "reason",
        "key_improvements",
    }
    assert 0 <= body["original_score"] <= 100
    assert 0 <= body["optimized_score"] <= 100
    assert 0 <= body["improvement"] <= 100
    assert isinstance(body["reason"], str)
    assert isinstance(body["key_improvements"], list)

    app.dependency_overrides.clear()