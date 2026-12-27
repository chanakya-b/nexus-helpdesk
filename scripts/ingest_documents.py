"""Ingest policy PDFs into ChromaDB. Run: python scripts/ingest_documents.py [--rebuild]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.rag.ingestion import ingest  # noqa: E402

if __name__ == "__main__":
    print(ingest(rebuild="--rebuild" in sys.argv))
