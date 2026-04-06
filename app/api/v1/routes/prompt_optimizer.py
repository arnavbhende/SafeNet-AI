from fastapi import APIRouter, Depends

from app.core.dependencies import get_prompt_optimizer_service
from app.models.api import (
    PromptComparisonRequest,
    PromptComparisonResponse,
    PromptOptimizeRequest,
    PromptOptimizeResponse,
)
from app.services.prompt_optimizer_service import PromptOptimizerService

router = APIRouter()


@router.post("/optimize", response_model=PromptOptimizeResponse)
async def optimize_prompt(
    payload: PromptOptimizeRequest,
    optimizer_service: PromptOptimizerService = Depends(get_prompt_optimizer_service),
) -> PromptOptimizeResponse:
    return await optimizer_service.optimize(
        prompt=payload.prompt,
        response=payload.response,
    )


@router.post("/optimize/evaluate", response_model=PromptComparisonResponse)
async def evaluate_optimized_prompt(
    payload: PromptComparisonRequest,
    optimizer_service: PromptOptimizerService = Depends(get_prompt_optimizer_service),
) -> PromptComparisonResponse:
    return await optimizer_service.compare_prompts(
        original_prompt=payload.original_prompt,
        optimized_prompt=payload.optimized_prompt,
    )