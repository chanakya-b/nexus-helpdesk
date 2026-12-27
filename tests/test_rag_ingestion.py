"""Real PDF generation + ingestion into a throwaway ChromaDB (uses the real embedding model)."""
import importlib
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("POLICY_DIR", str(tmp_path / "policies"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    from app.config import get_settings
    from app.rag import vectorstore
    get_settings.cache_clear()
    vectorstore.reset_client()
    sys.path.insert(0, str(ROOT / "scripts"))
    gen = importlib.import_module("generate_policies")
    out = tmp_path / "policies"
    out.mkdir()
    yield gen, out
    vectorstore.reset_client()
    get_settings.cache_clear()


def test_generate_ingest_idempotent_and_update(env):
    gen, out = env
    from app.rag.ingestion import ingest
    for p in gen.POLICIES:
        gen.build(p, out)
    assert len(list(out.glob("*.pdf"))) == 7
    first = ingest()
    assert len(first["added"]) == 7 and first["chunks"] > 7
    again = ingest()
    assert len(again["skipped"]) == 7 and again["added"] == [] and again["chunks"] == 0
    # modify one PDF -> only that file is re-ingested
    changed = dict(gen.POLICIES[0], sections=[(t, b + (["Extra synthetic sentence for the test."] if i == 0 else []))
                                               for i, (t, b) in enumerate(gen.POLICIES[0]["sections"])])
    gen.build(changed, out)
    third = ingest()
    assert third["updated"] == ["01_HR_Leave_Policy.pdf"] and len(third["skipped"]) == 6
    # deleting a file removes its chunks
    (out / "02_HR_Attendance_and_Working_Hours_Policy.pdf").unlink()
    assert ingest()["removed"] == ["02_HR_Attendance_and_Working_Hours_Policy.pdf"]


def test_pdf_shape_and_chunk_token_limit(env):
    gen, out = env
    import pymupdf
    from app.rag.chunking import chunk_document, token_count
    for p in gen.POLICIES:
        path = gen.build(p, out)
        with pymupdf.open(path) as d:
            assert 2 <= len(d) <= 3
            assert "Demonstration policy" in d[0].get_text()
        chunks = chunk_document(path)
        assert all(token_count(c.text) <= 450 + 5 for c in chunks)
    vpn = chunk_document(out / "05_IT_VPN_and_Remote_Access_Policy.pdf")
    headings = [c.section for c in vpn]
    assert not any(h.startswith(("4. Approve", "5. Wait")) for h in headings)   # numbered steps are not headings
    assert any(h == "3. Connecting to the VPN" for h in headings)
