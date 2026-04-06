from fastapi import APIRouter

from app.api.v1.routes.evaluate import router as evaluate_router
from app.api.v1.routes.prompt_optimizer import router as prompt_optimizer_router

router = APIRouter()
router.include_router(evaluate_router, tags=["evaluation"])
router.include_router(prompt_optimizer_router, tags=["prompt-optimization"])
