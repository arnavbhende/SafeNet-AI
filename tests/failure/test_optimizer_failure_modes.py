from fastapi.testclient import TestClient

from app.core.dependencies import get_prompt_optimizer_service
from app.core.errors import AppError
from app.main import app


class ErrorOptimizerService:
    async def optimize(self, prompt: str, response: str):
        raise AppError(code="OPTIMIZER_ERROR", message="Failed to optimize prompt", status_code=502)

    async def compare_prompts(self, original_prompt: str, optimized_prompt: str):
        raise AppError(code="OPTIMIZER_ERROR", message="Failed to optimize prompt", status_code=502)


def test_optimizer_error_shape():
    app.dependency_overrides[get_prompt_optimizer_service] = lambda: ErrorOptimizerService()
    client = TestClient(app)

    response = client.post(
        "/api/v1/optimize",
        json={"prompt": "hello", "response": "world"},
    )

    assert response.status_code == 502
    assert response.json() == {
        "error": {"code": "OPTIMIZER_ERROR", "message": "Failed to optimize prompt"}
    }

    app.dependency_overrides.clear()


def test_optimizer_compare_error_shape():
    app.dependency_overrides[get_prompt_optimizer_service] = lambda: ErrorOptimizerService()
    client = TestClient(app)

    response = client.post(
        "/api/v1/optimize/evaluate",
        json={"original_prompt": "hello", "optimized_prompt": "world"},
    )

    assert response.status_code == 502
    assert response.json() == {
        "error": {"code": "OPTIMIZER_ERROR", "message": "Failed to optimize prompt"}
    }

    app.dependency_overrides.clear()