from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document


SUPPORTED_SUFFIXES = {".txt", ".md", ".pdf"}


def load_document(path: Path) -> list[Document]:
    """Load a supported file into LangChain Document objects."""
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(f"不支持的文件类型：{suffix}，仅支持 PDF、TXT、MD")

    if suffix == ".pdf":
        documents = PyPDFLoader(str(path)).load()
    else:
        documents = TextLoader(str(path), encoding="utf-8", autodetect_encoding=True).load()

    for document in documents:
        document.metadata["filename"] = path.name
    return documents

