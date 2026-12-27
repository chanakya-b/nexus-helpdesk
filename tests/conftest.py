import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


@pytest.fixture(scope="session")
def mcp_server():
    """Start a real MCP server subprocess on a test port (needs PostgreSQL initialised)."""
    port = 8799
    env = {**os.environ, "MCP_PORT": str(port), "MCP_SERVER_URL": f"http://127.0.0.1:{port}/mcp", "LC_ALL": "en_US.UTF-8"}
    proc = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "run_mcp_server.py")], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if _port_open(port):
            break
        time.sleep(0.5)
    else:
        proc.kill()
        pytest.skip("MCP server did not start (is PostgreSQL initialised?)")
    os.environ["MCP_SERVER_URL"] = env["MCP_SERVER_URL"]
    from app.config import get_settings
    get_settings.cache_clear()
    yield env["MCP_SERVER_URL"]
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture(scope="session")
def ollama_ready():
    from app.agent.llm import check_ollama
    ok, msg = check_ollama()
    if not ok:
        pytest.skip(msg)


EMP = {
    "E102": {"id": "E102", "role": "employee", "email": "priya.nair@northstar-demo.example"},
    "E101": {"id": "E101", "role": "employee", "email": "aarav.mehta@northstar-demo.example"},
    "E104": {"id": "E104", "role": "admin", "email": "meera.kapoor@northstar-demo.example"},
}
