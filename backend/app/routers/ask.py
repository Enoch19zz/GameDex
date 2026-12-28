from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.recommendations import ModelUnavailable, find_matches, ground_criteria, interpret

router = APIRouter(prefix="/api", tags=["Ask GameAtlas"])


class GameQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@router.post("/ask")
def ask(request: GameQuestion):
    try:
        criteria = ground_criteria(request.question, interpret(request.question))
    except ModelUnavailable as error:
        raise HTTPException(503, str(error)) from None
    return {"criteria": criteria, **find_matches(criteria)}
