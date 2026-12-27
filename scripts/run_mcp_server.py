"""Start the MCP server (Streamable HTTP). Run: python scripts/run_mcp_server.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.mcp_server.server import main  # noqa: E402

if __name__ == "__main__":
    main()
