import httpx
import json

from app.core.errors import AppError


class OllamaClient:
    def __init__(self):
        self.base_url = "http://127.0.0.1:11434"
        self.model = "mistral"
        self.timeout = 30

    async def generate_raw(self, evaluator_prompt: str) -> str:
        url = f"{self.base_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": evaluator_prompt,
            "stream": False
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)

                if response.status_code != 200:
                    print("❌ OLLAMA ERROR:", response.text)
                    raise AppError(
                        code="LLM_ERROR",
                        message="Ollama failed",
                        status_code=500,
                    )

                data = response.json()
                return str(data.get("response", ""))

        except httpx.TimeoutException:
            raise AppError(
                code="LLM_TIMEOUT",
                message="Model timeout",
                status_code=504,
            )

        except Exception as e:
            print("❌ CLIENT ERROR:", str(e))
            raise AppError(
                code="LLM_UNAVAILABLE",
                message="Model unavailable",
                status_code=503,
            )

    # ✅ NEW METHOD (FIX FOR EVALUATION PIPELINE)
    async def generate_json(self, evaluator_prompt: str) -> dict:
        raw = await self.generate_raw(evaluator_prompt)

        try:
            return json.loads(raw)
        except Exception:
            print("⚠️ JSON parse failed in generate_json")
            return {}