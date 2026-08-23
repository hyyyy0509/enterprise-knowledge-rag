from pathlib import Path
from uuid import uuid4

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import Settings
from app.rag.document_loader import load_document
from app.rag.prompts import SYSTEM_PROMPT, USER_PROMPT


class RAGService:
    """Coordinates ingestion, retrieval and answer generation."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._vector_store: Chroma | None = None

    def _require_api_key(self) -> None:
        if not self.settings.llm_api_key or self.settings.llm_api_key == "replace-with-your-api-key":
            raise RuntimeError("尚未配置 LLM_API_KEY，请先复制 .env.example 为 .env 并填写模型密钥")

    def _embeddings(self) -> OpenAIEmbeddings:
        self._require_api_key()
        return OpenAIEmbeddings(
            model=self.settings.embedding_model,
            api_key=self.settings.llm_api_key,
            base_url=self.settings.llm_base_url,
        )

    def _store(self) -> Chroma:
        if self._vector_store is None:
            self._vector_store = Chroma(
                collection_name="enterprise_knowledge",
                embedding_function=self._embeddings(),
                persist_directory=str(self.settings.chroma_dir),
            )
        return self._vector_store

    def ingest(self, path: Path, document_id: int) -> int:
        documents = load_document(path)
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
            separators=["\n\n", "\n", "。", "！", "？", ";", "；", " ", ""],
        )
        chunks = splitter.split_documents(documents)
        ids: list[str] = []
        for index, chunk in enumerate(chunks):
            chunk.metadata.update(
                {
                    "document_id": document_id,
                    "chunk_index": index,
                    "filename": path.name,
                }
            )
            ids.append(str(uuid4()))
        self._store().add_documents(chunks, ids=ids)
        return len(chunks)

    def retrieve(self, question: str) -> list[Document]:
        return self._store().similarity_search(question, k=self.settings.top_k)

    def answer(self, question: str) -> tuple[str, list[dict[str, object]]]:
        documents = self.retrieve(question)
        if not documents:
            return "根据当前知识库资料，我无法回答这个问题。", []

        context_parts = []
        sources = []
        for number, document in enumerate(documents, start=1):
            context_parts.append(f"[来源{number}] {document.page_content}")
            sources.append(
                {
                    "filename": str(document.metadata.get("filename", "未知文件")),
                    "chunk_index": int(document.metadata.get("chunk_index", 0)),
                    "content": document.page_content[:300],
                }
            )

        llm = ChatOpenAI(
            model=self.settings.llm_model,
            api_key=self.settings.llm_api_key,
            base_url=self.settings.llm_base_url,
            temperature=0,
        )
        prompt = USER_PROMPT.format(context="\n\n".join(context_parts), question=question)
        response = llm.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
        return str(response.content), sources

