from pathlib import Path

import pytest

from app.rag.document_loader import load_document


def test_load_markdown(tmp_path: Path) -> None:
    file_path = tmp_path / "handbook.md"
    file_path.write_text("# 年假\n正式员工每年享有带薪年假。", encoding="utf-8")

    documents = load_document(file_path)

    assert len(documents) == 1
    assert "带薪年假" in documents[0].page_content
    assert documents[0].metadata["filename"] == "handbook.md"


def test_reject_unsupported_file(tmp_path: Path) -> None:
    file_path = tmp_path / "data.csv"
    file_path.write_text("a,b", encoding="utf-8")

    with pytest.raises(ValueError, match="不支持的文件类型"):
        load_document(file_path)

