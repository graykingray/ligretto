from __future__ import annotations

import asyncio
import multiprocessing
import secrets
import sys
from typing import Dict, Optional, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query

from game.exception import NotAllowedException
from game.game import Game
from game.message_bus import EventBus
from pydantic import TypeAdapter

from app.api.schemas.v1 import (
    StateV1,
    SessionCreateV1,
    SessionCreatedV1,
    ErrorV1,
    MoveReqV1,
)
from app.api.schemas.ws_v1 import WsServerMessageV1, WsClientMessageV1
from fastapi.middleware.cors import CORSMiddleware

import logging

# Logger konfigurieren
# Konfiguriere das Logging global für dein Skript
logging.basicConfig(level=logging.DEBUG, format="%(levelname)s:     %(message)s", stream=sys.stdout)
logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="Ligretto API", version="0.1.0")
# CORS Middleware hinzufügen
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Erlaubt alle Quellen (für Dev-Zwecke ok)
    allow_credentials=True,
    allow_methods=["*"],  # Erlaubt POST, OPTIONS, GET, etc.
    allow_headers=["*"],  # Erlaubt Content-Type, Authorization, etc.
)

event_queue = multiprocessing.Queue()
event_bus = EventBus(event_queue)

game = Game([], event_bus)

MAX_PLAYERS = 5


def reset_game() -> None:
    global _players, _table, _winner
    _players = {}
    _table = []
    _winner = None


# ----------------------------
# WS Connection Manager
# ----------------------------


class Hub:
    def __init__(self):
        self._sessions: Dict[str, str] = {}  # sid -> uuid
        self._active_connections: Dict[str, Set[WebSocket]] = {}  # uuid -> {ws1, ws2}

    def create_session(self, uuid: str) -> str:
        sid = secrets.token_urlsafe(16)
        self._sessions[sid] = uuid
        return sid

    def get_uuid(self, sid: str) -> Optional[str]:
        return self._sessions.get(sid)

    async def connect(self, sid: str, ws: WebSocket) -> str:
        uuid = self.get_uuid(sid)
        if not uuid:
            raise ValueError("Invalid Session")
        await ws.accept()
        self._active_connections.setdefault(uuid, set()).add(ws)
        return uuid

    async def disconnect(self, sid: str, ws: WebSocket):
        uuid = self.get_uuid(sid)
        if uuid and uuid in self._active_connections:
            self._active_connections[uuid].discard(ws)

    async def broadcast_state(self):
        for uuid, sockets in self._active_connections.items():
            if not sockets:
                continue
            # State direkt vom Game holen
            payload = game.get_game_state_for(uuid)
            # Alle Tabs des Users gleichzeitig updaten
            await asyncio.gather(*[s.send_json(payload) for s in sockets], return_exceptions=True)


hub = Hub()


# ----------------------------
# HTTP Endpoints (OpenAPI!)
# ----------------------------


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/session", response_model=SessionCreatedV1)
async def create_session(req: SessionCreateV1):
    try:
        # 1. Spieler in Game-Logik registrieren
        game.register_player(req.name, req.uuid)

        # 2. Session im Hub erstellen
        session_id = hub.create_session(req.uuid)

        # 3. State für den neuen Spieler holen
        state = game.get_game_state_for(req.uuid)

        # 4. WICHTIG: Alle anderen über den neuen Spieler informieren
        # Da der neue Spieler noch keine WS-Verbindung hat,
        # schickt dieser Broadcast nur Updates an die bereits verbundenen Spieler.
        await hub.broadcast_state()

        return {"session": session_id, "state": state}

    except NotAllowedException as e:
        logger.error(f"Registrierung fehlgeschlagen: {e}")
        raise HTTPException(status_code=409, detail=str(e))


@app.post("/move")
async def move(req: MoveReqV1):
    player_uuid = hub.get_uuid(req.session)
    logger.error(f"Player UUID: {player_uuid} {req.session} {hub._sessions}")
    print(f"Player UUID: {player_uuid}")
    if not player_uuid:
        raise HTTPException(status_code=401)

    if req.commands:
        move_message = req.commands
    elif req.new:
        move_message = str(req.source)
    elif req.target is not None:
        move_message = f"{req.source}{req.target}"
    else:
        move_message = None

    game.move(move_message, player_uuid)
    await hub.broadcast_state()
    return {"ok": True}


@app.post("/reset")
async def reset():
    reset_game()
    await hub.broadcast_state()
    return {"ok": True}


# ----------------------------
# WebSocket (State Stream)
# ----------------------------


@app.websocket("/ws")
async def ws_state_stream(ws: WebSocket, session: str = Query(...)):
    # 1. Prüfen, ob die Session existiert (gibt die UUID zurück)
    player_uuid = hub.get_uuid(session)

    if not player_uuid:
        await ws.accept()
        await ws.send_json(ErrorV1(code="INVALID_SESSION", message="Session unknown").model_dump())
        await ws.close()
        return

    # 2. Verbindung im Hub registrieren (accept() passiert im Hub)
    await hub.connect(session, ws)

    # 3. Den ersten State sofort senden (UUID nutzen!)
    initial_state = game.get_game_state_for(player_uuid)
    await ws.send_json(initial_state)

    try:
        # Keep-alive Loop
        while True:
            await asyncio.sleep(10)
    except WebSocketDisconnect:
        pass
    finally:
        # 4. Sauberes Cleanup im Hub
        await hub.disconnect(session, ws)


@app.get("/contracts/index.json")
def contracts_index():
    return {
        "state": [
            {"version": 1, "schema": "/contracts/state.v1.json"},
        ],
        "ws": {
            "server_to_client": [
                {"version": 1, "schema": "/contracts/ws.server.v1.json"},
            ],
            "client_to_server": [
                {"version": 1, "schema": "/contracts/ws.client.v1.json"},
            ],
        },
    }


@app.get("/contracts/state.v1.json")
def contract_state_v1():
    # JSON Schema aus Pydantic generiert
    return StateV1.model_json_schema()


@app.get("/contracts/ws.server.v1.json")
def contract_ws_server_v1():
    # Union -> Schema via TypeAdapter (Pydantic v2)
    return TypeAdapter(WsServerMessageV1).json_schema()


@app.get("/contracts/ws.client.v1.json")
def contract_ws_client_v1():
    return TypeAdapter(WsClientMessageV1).json_schema()


@app.get("/_schema", response_model=StateV1, include_in_schema=False)
def get_state_schema():
    return None

@app.websocket("/ws")
async def ws_stream(ws: WebSocket, session: str = Query(...)):
    try:
        while True:
            await asyncio.sleep(10)  # Keep-alive
    except Exception:
        await ws.close(code=1008)
    finally:
        await hub.disconnect(session, ws)
