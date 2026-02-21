from __future__ import annotations

import json
from pathlib import Path
import random
import socket
import subprocess
import time
from urllib import request

import pytest


def _post(url: str, payload: dict, token: str | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get(url: str, token: str) -> list | dict:
    req = request.Request(url, method="GET")
    req.add_header("Authorization", f"Bearer {token}")
    with request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _wait_until_ready(base_url: str, timeout_seconds: float = 20.0) -> None:
    deadline = time.time() + timeout_seconds
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            req = request.Request(f"{base_url}/openapi.json", method="GET")
            with request.urlopen(req, timeout=2):
                return
        except Exception as exc:  # pragma: no cover
            last_error = exc
            time.sleep(0.3)
    raise RuntimeError(f"API did not become ready: {last_error}")


def _postgres_available() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 5432), timeout=0.5):
            return True
    except OSError:
        return False


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.mark.integration
def test_e2e_register_workspace_project_inbox_ai() -> None:
    if not _postgres_available():
        pytest.skip("PostgreSQL not reachable on localhost:5432")

    port = _pick_free_port()
    proc = subprocess.Popen(
        ["python", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(Path(__file__).resolve().parents[2]),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        base_root = f"http://127.0.0.1:{port}"
        base = f"{base_root}/api/v1"
        time.sleep(0.3)
        if proc.poll() is not None:
            stderr = proc.stderr.read() if proc.stderr else ""
            raise RuntimeError(f"Uvicorn exited early: {stderr}")
        _wait_until_ready(base_root)

        email = f"pytest_smoke_{random.randint(10000, 99999)}@example.com"
        reg = _post(
            f"{base}/auth/register",
            {"email": email, "full_name": "Pytest Smoke", "password": "Password123!"},
        )
        assert reg["email"] == email
        assert isinstance(reg["access_token"], str) and reg["access_token"]
        token = reg["access_token"]

        ws = _post(f"{base}/workspaces", {"name": "Pytest Workspace"}, token)
        assert ws["name"] == "Pytest Workspace"
        assert "id" in ws

        pr = _post(f"{base}/workspaces/{ws['id']}/projects", {"name": "Pytest Project"}, token)
        assert pr["name"] == "Pytest Project"
        assert pr["workspace_id"] == ws["id"]
        assert "id" in pr

        inbox = _post(
            f"{base}/projects/{pr['id']}/inbox-items",
            {
                "source_type": "chat",
                "source_ref": f"chat:{time.time()}",
                "content": "supplier: Acme item: Kabelgoot status: pending",
            },
            token,
        )
        assert inbox["project_id"] == pr["id"]
        assert inbox["source_type"] == "chat"

        ai_run = _post(f"{base}/projects/{pr['id']}/ai/run", {}, token)
        assert ai_run["status"] == "ok"
        assert "details" in ai_run
        assert ai_run["details"]["scanned"] >= 1

        suggestions = _get(f"{base}/projects/{pr['id']}/suggestions", token)
        assert isinstance(suggestions, list)
        assert len(suggestions) >= 1
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)
