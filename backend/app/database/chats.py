"""Transactional chat persistence with ownership checks."""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.dependencies import CurrentUser
from app.chat.messages import (
    DEFAULT_THREAD_TITLE,
    row_to_ui_message,
    title_from_user_message,
    ui_message_to_insert,
)
from app.database.models import ChatMessage, ChatThread, MessageCitation, MessageRole
from app.database.session import get_session
from app.schemas.chat import CitationPart, ThreadResponse, UIMessage


@dataclass(frozen=True, slots=True)
class ThreadRow:
    id: UUID
    user_id: UUID
    title: str


def _owned_thread(
    session: Session, thread_id: UUID, user_id: UUID, *, lock: bool = False
) -> ChatThread:
    query = select(ChatThread).where(
        ChatThread.id == thread_id, ChatThread.user_id == user_id
    )
    if lock:
        query = query.with_for_update()
    thread = session.scalar(query)
    if thread is None:
        raise HTTPException(status_code=404, detail="Thread not found")
    return thread


def _response(thread: ChatThread) -> ThreadResponse:
    return ThreadResponse(
        id=thread.id,
        title=thread.title,
        created_at=thread.created_at,
        updated_at=thread.updated_at,
    )


def require_thread_access(thread_id: UUID, user: CurrentUser) -> ThreadRow:
    with get_session() as session:
        thread = _owned_thread(session, thread_id, user.id)
        return ThreadRow(id=thread.id, user_id=thread.user_id, title=thread.title)


def list_threads(user: CurrentUser) -> list[ThreadResponse]:
    with get_session() as session:
        threads = session.scalars(
            select(ChatThread)
            .where(ChatThread.user_id == user.id)
            .order_by(ChatThread.updated_at.desc())
        )
        return [_response(thread) for thread in threads]


def create_thread(user: CurrentUser, *, title: str | None = None) -> ThreadResponse:
    with get_session() as session:
        thread = ChatThread(user_id=user.id, title=title or DEFAULT_THREAD_TITLE)
        session.add(thread)
        session.commit()
        return _response(thread)


def delete_thread(thread_id: UUID, user: CurrentUser) -> None:
    with get_session() as session:
        thread = _owned_thread(session, thread_id, user.id, lock=True)
        session.delete(thread)
        session.commit()


def load_messages(thread_id: UUID, user: CurrentUser) -> list[UIMessage]:
    with get_session() as session:
        _owned_thread(session, thread_id, user.id)
        messages = session.scalars(
            select(ChatMessage)
            .where(ChatMessage.thread_id == thread_id)
            .order_by(ChatMessage.sequence)
        )
        return [
            row_to_ui_message(
                {
                    "id": message.id,
                    "role": message.role.value,
                    "parts": message.parts,
                    "content": message.content,
                }
            )
            for message in messages
        ]


def append_grounded_turn(
    *,
    thread_id: UUID,
    user_id: UUID,
    user_message: UIMessage,
    assistant_message: UIMessage,
) -> None:
    with get_session() as session:
        thread = _owned_thread(session, thread_id, user_id, lock=True)
        sequence = (
            session.scalar(
                select(func.coalesce(func.max(ChatMessage.sequence), -1)).where(
                    ChatMessage.thread_id == thread_id
                )
            )
            + 1
        )
        messages = []
        for offset, message in enumerate((user_message, assistant_message)):
            row = ui_message_to_insert(
                message,
                thread_id=thread_id,
                sequence=sequence + offset,
                message_id=UUID(message.id) if offset and message.id else uuid4(),
            )
            messages.append(
                ChatMessage(
                    id=UUID(row["id"]),
                    thread_id=thread_id,
                    role=MessageRole(row["role"]),
                    content=row["content"],
                    parts=row["parts"],
                    sequence=row["sequence"],
                )
            )
        session.add_all(messages)
        for part in assistant_message.parts:
            if isinstance(part, CitationPart):
                data = part.data
                messages[1].citations.append(
                    MessageCitation(
                        chunk_id=data.chunk_id,
                        citation_index=data.citation_index,
                        excerpt=data.excerpt,
                        ticker=data.ticker,
                        company_name=data.company_name,
                        form=data.form,
                        filing_date=data.filing_date,
                        page=data.page,
                        section=data.section,
                    )
                )
        if thread.title == DEFAULT_THREAD_TITLE:
            thread.title = title_from_user_message(user_message)
        thread.updated_at = datetime.now(UTC)
        session.commit()
