from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app


def test_liveness_does_not_require_database() -> None:
    with patch("app.api.health.get_engine") as get_engine:
        response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    get_engine.assert_not_called()


def test_readiness_checks_vector_extension() -> None:
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.scalar_one.return_value = True

    with patch("app.api.health.get_engine", return_value=engine):
        response = TestClient(app).get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readiness_rejects_missing_vector_extension() -> None:
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.scalar_one.return_value = False

    with patch("app.api.health.get_engine", return_value=engine):
        response = TestClient(app).get("/health/ready")

    assert response.status_code == 503


def test_readiness_handles_database_failure() -> None:
    with patch(
        "app.api.health.get_engine",
        side_effect=OperationalError("connect", {}, Exception("unavailable")),
    ):
        response = TestClient(app).get("/health/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is unavailable"
