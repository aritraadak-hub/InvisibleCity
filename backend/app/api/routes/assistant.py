"""Optional rule-based data intelligence assistant endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import User
from app.schemas.domain import AssistantQueryRequest, AssistantQueryResponse
from app.services.assistant_service import answer_question

router = APIRouter(prefix="/assistant", tags=["Assistant"])


@router.post("/query", response_model=AssistantQueryResponse)
def query_assistant(
    payload: AssistantQueryRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assistant:use")),
) -> AssistantQueryResponse:
    return AssistantQueryResponse(**answer_question(db, payload.question))
