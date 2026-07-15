from fastapi import APIRouter, Depends, HTTPException

from app.core.deps import get_current_user
from app.models.chat import ChatRequest, ChatResponse
from app.models.user import PublicUser
from app.services import rag_service

router = APIRouter(prefix="/tel-ai", tags=["tel-ai"])


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, user: PublicUser = Depends(get_current_user)):
    if not body.message or not body.message.strip():
        raise HTTPException(400, "Message must not be empty.")

    try:
        result = await rag_service.handle_chat(
            message=body.message,
            conversation_id=body.conversationId,
            history=[h.model_dump() for h in body.history],
            user_id=user.id,
        )
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))

    return ChatResponse(**result)


@router.get("/suggestions", response_model=list[str])
async def suggestions(user: PublicUser = Depends(get_current_user)):
    return rag_service.get_suggestions()
