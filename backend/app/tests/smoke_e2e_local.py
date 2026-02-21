from __future__ import annotations

import subprocess
import time
from urllib import request
import json
import random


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


def main() -> None:
    proc = subprocess.Popen(
        ["python", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001"],
        cwd="backend",
    )
    try:
        time.sleep(3)
        base = "http://127.0.0.1:8001/api/v1"
        email = f"smoke_{random.randint(10000, 99999)}@example.com"
        reg = _post(
            f"{base}/auth/register",
            {"email": email, "full_name": "Smoke User", "password": "Password123!"},
        )
        token = reg["access_token"]
        ws = _post(f"{base}/workspaces", {"name": "Smoke Workspace"}, token)
        pr = _post(f"{base}/workspaces/{ws['id']}/projects", {"name": "Smoke Project"}, token)
        _post(
            f"{base}/projects/{pr['id']}/inbox-items",
            {
                "source_type": "chat",
                "source_ref": f"chat:{time.time()}",
                "content": "supplier: Acme item: Kabelgoot status: pending",
            },
            token,
        )
        ai = _post(f"{base}/projects/{pr['id']}/ai/run", {}, token)
        sugs = _get(f"{base}/projects/{pr['id']}/suggestions", token)
        print("REGISTER_OK", reg["email"])
        print("WORKSPACE_OK", ws["id"])
        print("PROJECT_OK", pr["id"])
        print("AI_RUN_OK", ai.get("details", {}))
        print("SUGGESTIONS_COUNT", len(sugs))
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    main()
