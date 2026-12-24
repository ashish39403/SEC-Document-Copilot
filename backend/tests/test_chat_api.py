from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from app.api.chat import get_current_user
from app.auth.dependencies import CurrentUser
from app.main import app


def test_answer_route_returns_typed_json_with_citations(monkeypatch) -> None:
    user = CurrentUser(id=uuid.uuid4(), email="reader@example.com")
    thread_id = uuid.uuid4()
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: user)
    monkeypatch.setattr("app.api.chat.require_thread_access", lambda *_: None)

    async def fake_run_turn(**_kwargs):
        yield 'data: {"type":"text-delta","delta":"Revenue grew. "}\n\n'
        yield (
            'data: {"type":"data-citation","data":{"citationIndex":1,'
            f'"chunkId":"{uuid.uuid4()}","excerpt":"Revenue grew",'
            '"ticker":"AAPL","companyName":"Apple Inc.","form":"10-K",'
            '"filingDate":"2025-10-31","page":"22","section":"Results"}}\n\n'
        )

    monkeypatch.setattr("app.api.chat.run_turn", fake_run_turn)
    try:
        response = TestClient(app).post(
            "/chat/answer",
            json={
                "threadId": str(thread_id),
                "messages": [
                    {"role": "user", "parts": [{"type": "text", "text": "Revenue?"}]}
                ],
            },
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    assert response.json()["threadId"] == str(thread_id)
    assert response.json()["answer"] == "Revenue grew."
    assert response.json()["citations"][0]["ticker"] == "AAPL"
