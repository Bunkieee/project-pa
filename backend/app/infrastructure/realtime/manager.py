from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class ProjectWebSocketHub:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, project_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[project_id].add(websocket)

    def disconnect(self, project_id: str, websocket: WebSocket) -> None:
        if project_id not in self._connections:
            return
        self._connections[project_id].discard(websocket)
        if not self._connections[project_id]:
            del self._connections[project_id]

    async def broadcast(self, project_id: str, event_type: str, payload: dict[str, Any]) -> None:
        if project_id not in self._connections:
            return
        message = json.dumps({"type": event_type, "payload": payload}, default=str)
        closed: list[WebSocket] = []
        for ws in self._connections[project_id]:
            try:
                await ws.send_text(message)
            except Exception:
                closed.append(ws)
        for ws in closed:
            self.disconnect(project_id, ws)


ws_hub = ProjectWebSocketHub()
