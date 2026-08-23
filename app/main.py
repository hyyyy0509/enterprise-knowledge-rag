import json
import shutil
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import create_tables, get_db
from app.dependencies import get_rag_service
from app.models import ChatRecord, KnowledgeDocument
from app.rag.document_loader import SUPPORTED_SUFFIXES
from app.rag.service import RAGService
from app.schemas import AnswerResponse, DocumentResponse, HealthResponse, QuestionRequest


settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_tables()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse("app/static/index.html")


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    configured = bool(settings.llm_api_key and settings.llm_api_key != "replace-with-your-api-key")
    return HealthResponse(status="ok", app=settings.app_name, model_configured=configured)


@app.get("/api/documents", response_model=list[DocumentResponse])
def list_documents(db: Session = Depends(get_db)) -> list[KnowledgeDocument]:
    return list(db.scalars(select(KnowledgeDocument).order_by(KnowledgeDocument.id.desc())))


@app.post("/api/documents", response_model=DocumentResponse, status_code=201)
def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db), rag: RAGService = Depends(get_rag_service)) -> KnowledgeDocument:
    original_name = Path(file.filename or "unknown").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise HTTPException(status_code=400, detail="仅支持 PDF、TXT、MD 文件")

    stored_path = settings.upload_dir / f"{uuid4().hex}{suffix}"
    document = KnowledgeDocument(filename=original_name, file_type=suffix.lstrip("."), status="processing")
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        with stored_path.open("wb") as target:
            shutil.copyfileobj(file.file, target)
        document.chunk_count = rag.ingest(stored_path, document.id)
        document.status = "ready"
        db.commit()
        db.refresh(document)
        return document
    except (ValueError, RuntimeError) as exc:
        document.status = "failed"
        db.commit()
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        document.status = "failed"
        db.commit()
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="文档处理失败，请检查服务日志") from exc


@app.post("/api/chat", response_model=AnswerResponse)
def chat(request: QuestionRequest, db: Session = Depends(get_db), rag: RAGService = Depends(get_rag_service)) -> AnswerResponse:
    ready_id = db.scalar(select(KnowledgeDocument.id).where(KnowledgeDocument.status == "ready").limit(1))
    if ready_id is None:
        raise HTTPException(status_code=400, detail="知识库中还没有可用文档，请先上传资料")
    try:
        answer, sources = rag.answer(request.question)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="问答生成失败，请检查模型配置或服务日志") from exc

    db.add(ChatRecord(session_id=request.session_id, question=request.question, answer=answer, sources_json=json.dumps(sources, ensure_ascii=False)))
    db.commit()
    return AnswerResponse(answer=answer, sources=sources)

