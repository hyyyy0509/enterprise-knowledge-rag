from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies import get_rag_service
from app.main import app
from app.models import KnowledgeDocument


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine)
Base.metadata.create_all(engine)


class FakeRAGService:
    def ingest(self, _path, _document_id: int) -> int:
        return 3

    def answer(self, _question: str):
        return (
            "员工满一年后可以享受带薪年假。[来源1]",
            [{"filename": "handbook.md", "chunk_index": 0, "content": "正式员工连续工作满一年后可享受带薪年假。"}],
        )


def override_db() -> Generator[Session, None, None]:
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
app.dependency_overrides[get_rag_service] = lambda: FakeRAGService()
client = TestClient(app)


def setup_function() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_upload_and_chat() -> None:
    upload = client.post(
        "/api/documents",
        files={"file": ("handbook.md", b"# handbook", "text/markdown")},
    )
    assert upload.status_code == 201
    assert upload.json()["chunk_count"] == 3

    response = client.post(
        "/api/chat",
        json={"question": "员工什么时候有年假？", "session_id": "test-session"},
    )
    assert response.status_code == 200
    assert response.json()["sources"][0]["filename"] == "handbook.md"


def test_chat_requires_document() -> None:
    response = client.post("/api/chat", json={"question": "年假有几天？"})
    assert response.status_code == 400
    assert "先上传资料" in response.json()["detail"]

