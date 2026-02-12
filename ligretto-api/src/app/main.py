from __future__ import annotations

import asyncio
import multiprocessing
import os
import secrets
import sys
import time
from dataclasses import dataclass
from typing import Dict, Optional, Set, List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, Header

from game.exception import NotAllowedException
from game.game import Game
from game.message_bus import EventBus
from pydantic import TypeAdapter
from jose import jwt

from app.api.schemas.v1 import (
    StateV1,
    SessionCreateV1,
    SessionCreatedV1,
    ErrorV1,
    MoveReqV1,
    LobbyCreateV1,
    LobbyGameV1,
    LobbyListV1,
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
MAX_PLAYERS = 5
AUTH_MODE = os.getenv("AUTH_MODE", "none").lower()
KEYCLOAK_JWKS_URL = os.getenv("KEYCLOAK_JWKS_URL", "")
KEYCLOAK_ISSUER = os.getenv("KEYCLOAK_ISSUER", "")
KEYCLOAK_AUDIENCE = os.getenv("KEYCLOAK_AUDIENCE", "")
JWKS_TTL_SECONDS = 3600

_jwks_cache = {"keys": None, "fetched_at": 0.0}


@dataclass(frozen=True)
class SessionInfo:
    uuid: str
    room_id: str


@dataclass
class GameRoom:
    id: str
    name: str
    started: bool
    game: Game
    players: Dict[str, str]
    rounds: List[Dict[str, object]]
    round_index: int
    scored_round_index: Optional[int]

    def to_lobby_game(self) -> LobbyGameV1:
        return LobbyGameV1(
            id=self.id,
            name=self.name,
            maxPlayers=MAX_PLAYERS,
            currentPlayers=len(self.game.players),
            started=self.started,
        )


class Lobby:
    def __init__(self):
        self._rooms: Dict[str, GameRoom] = {}

    def list_rooms(self) -> List[GameRoom]:
        return list(self._rooms.values())

    def get_room(self, room_id: str) -> Optional[GameRoom]:
        return self._rooms.get(room_id)

    def create_room(self, name: str, started: bool = False) -> GameRoom:
        room_id = secrets.token_urlsafe(6)
        room = GameRoom(
            id=room_id,
            name=name,
            started=started,
            game=Game([], EventBus(event_queue)),
            players={},
            rounds=[],
            round_index=1,
            scored_round_index=None,
        )
        self._rooms[room_id] = room
        return room


lobby = Lobby()
legacy_room = lobby.create_room("Standard", started=True)


def _load_jwks():
    if not KEYCLOAK_JWKS_URL:
        raise HTTPException(status_code=500, detail="KEYCLOAK_JWKS_URL not configured")
    now = time.time()
    if _jwks_cache["keys"] and (now - _jwks_cache["fetched_at"] < JWKS_TTL_SECONDS):
        return _jwks_cache["keys"]
    import httpx

    res = httpx.get(KEYCLOAK_JWKS_URL, timeout=5.0)
    if res.status_code != 200:
        raise HTTPException(status_code=502, detail="Failed to fetch JWKS")
    data = res.json()
    if "keys" not in data:
        raise HTTPException(status_code=502, detail="Invalid JWKS response")
    _jwks_cache["keys"] = data["keys"]
    _jwks_cache["fetched_at"] = now
    return data["keys"]


def _verify_bearer_token(authorization: Optional[str]) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1]
    headers = jwt.get_unverified_header(token)
    kid = headers.get("kid")
    if not kid:
        raise HTTPException(status_code=401, detail="Invalid token header")
    keys = _load_jwks()
    key = next((k for k in keys if k.get("kid") == kid), None)
    if not key:
        raise HTTPException(status_code=401, detail="Unknown signing key")
    options = {"verify_aud": bool(KEYCLOAK_AUDIENCE)}
    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=[headers.get("alg", "RS256")],
            audience=KEYCLOAK_AUDIENCE or None,
            issuer=KEYCLOAK_ISSUER or None,
            options=options,
        )
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
    sub = claims.get("sub")
    if not sub:
        raise HTTPException(status_code=401, detail="Token missing sub")
    return sub


def get_request_user_id(authorization: Optional[str]) -> Optional[str]:
    if AUTH_MODE != "keycloak":
        return None
    if not KEYCLOAK_ISSUER:
        raise HTTPException(status_code=500, detail="KEYCLOAK_ISSUER not configured")
    return _verify_bearer_token(authorization)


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
        self._sessions: Dict[str, SessionInfo] = {}  # sid -> session info
        self._active_connections: Dict[str, Set[WebSocket]] = {}  # sid -> {ws1, ws2}
        self._room_sessions: Dict[str, Set[str]] = {}  # room_id -> {sid}

    def create_session(self, uuid: str, room_id: str) -> str:
        sid = secrets.token_urlsafe(16)
        self._sessions[sid] = SessionInfo(uuid=uuid, room_id=room_id)
        self._room_sessions.setdefault(room_id, set()).add(sid)
        return sid

    def get_session(self, sid: str) -> Optional[SessionInfo]:
        return self._sessions.get(sid)

    def get_uuid(self, sid: str) -> Optional[str]:
        session = self._sessions.get(sid)
        return session.uuid if session else None

    def get_room_id(self, sid: str) -> Optional[str]:
        session = self._sessions.get(sid)
        return session.room_id if session else None

    async def connect(self, sid: str, ws: WebSocket) -> str:
        session = self.get_session(sid)
        if not session:
            raise ValueError("Invalid Session")
        await ws.accept()
        self._active_connections.setdefault(sid, set()).add(ws)
        return session.uuid

    async def disconnect(self, sid: str, ws: WebSocket):
        if sid in self._active_connections:
            self._active_connections[sid].discard(ws)

    def get_room_sessions(self, room_id: str) -> Set[str]:
        return self._room_sessions.get(room_id, set())


hub = Hub()

def get_room_or_404(room_id: str) -> GameRoom:
    room = lobby.get_room(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Game not found")
    return room


def compute_total_points(room: GameRoom) -> Dict[str, int]:
    totals: Dict[str, int] = {}
    for round_result in room.rounds:
        scores = round_result.get("scores", {})
        for player_id, points in scores.items():
            totals[player_id] = totals.get(player_id, 0) + int(points)
    return totals


def finalize_round_if_winner(room: GameRoom):
    winner_id = room.game.get_winner_id()
    if not winner_id:
        return
    if room.scored_round_index == room.round_index:
        return
    scores = room.game.get_points_map()
    room.rounds.append(
        {
            "index": room.round_index,
            "winnerId": winner_id,
            "scores": scores,
        }
    )
    room.scored_round_index = room.round_index


async def broadcast_room_state(room: GameRoom):
    finalize_round_if_winner(room)
    totals = compute_total_points(room)
    for sid in hub.get_room_sessions(room.id):
        uuid = hub.get_uuid(sid)
        if not uuid:
            continue
        sockets = hub._active_connections.get(sid, set())
        if not sockets:
            continue
        payload = room.game.get_game_state_for(
            uuid,
            started=room.started,
            round_index=room.round_index,
            rounds=room.rounds,
            total_points=totals,
        )
        await asyncio.gather(*[s.send_json(payload) for s in sockets], return_exceptions=True)


# ----------------------------
# HTTP Endpoints (OpenAPI!)
# ----------------------------


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/session", response_model=SessionCreatedV1)
async def create_session(req: SessionCreateV1, authorization: Optional[str] = Header(default=None)):
    try:
        auth_user = get_request_user_id(authorization)
        uuid = auth_user or req.uuid
        # Legacy-Flow: sofort in den Standard-Raum einsteigen
        legacy_room.game.register_player(req.name, uuid)
        legacy_room.players[uuid] = req.name

        session_id = hub.create_session(uuid, legacy_room.id)

        totals = compute_total_points(legacy_room)
        state = legacy_room.game.get_game_state_for(
            uuid,
            started=legacy_room.started,
            round_index=legacy_room.round_index,
            rounds=legacy_room.rounds,
            total_points=totals,
        )

        await broadcast_room_state(legacy_room)

        return {"session": session_id, "state": state}

    except NotAllowedException as e:
        logger.error(f"Registrierung fehlgeschlagen: {e}")
        raise HTTPException(status_code=409, detail=str(e))


@app.get("/lobby/games", response_model=LobbyListV1)
def list_games(authorization: Optional[str] = Header(default=None)):
    get_request_user_id(authorization)
    return {"games": [room.to_lobby_game() for room in lobby.list_rooms()]}


@app.post("/lobby/games", response_model=LobbyGameV1)
def create_game(req: LobbyCreateV1, authorization: Optional[str] = Header(default=None)):
    get_request_user_id(authorization)
    room = lobby.create_room(req.name)
    return room.to_lobby_game()


@app.post("/lobby/games/{room_id}/join", response_model=SessionCreatedV1)
async def join_game(
    room_id: str, req: SessionCreateV1, authorization: Optional[str] = Header(default=None)
):
    room = get_room_or_404(room_id)
    try:
        auth_user = get_request_user_id(authorization)
        uuid = auth_user or req.uuid
        room.game.register_player(req.name, uuid)
        room.players[uuid] = req.name
        session_id = hub.create_session(uuid, room.id)
        totals = compute_total_points(room)
        state = room.game.get_game_state_for(
            uuid,
            started=room.started,
            round_index=room.round_index,
            rounds=room.rounds,
            total_points=totals,
        )
        await broadcast_room_state(room)
        return {"session": session_id, "state": state}
    except NotAllowedException as e:
        logger.error(f"Registrierung fehlgeschlagen: {e}")
        raise HTTPException(status_code=409, detail=str(e))


@app.post("/lobby/games/{room_id}/start", response_model=LobbyGameV1)
async def start_game(room_id: str, authorization: Optional[str] = Header(default=None)):
    get_request_user_id(authorization)
    room = get_room_or_404(room_id)
    room.started = True
    await broadcast_room_state(room)
    return room.to_lobby_game()

@app.post("/lobby/games/{room_id}/reset", response_model=LobbyGameV1)
async def reset_game_round(room_id: str, authorization: Optional[str] = Header(default=None)):
    get_request_user_id(authorization)
    room = get_room_or_404(room_id)
    room.round_index += 1
    room.scored_round_index = None
    room.started = True
    room.game = Game([], EventBus(event_queue))
    for player_id, name in room.players.items():
        room.game.register_player(name, player_id)
    await broadcast_room_state(room)
    return room.to_lobby_game()


@app.post("/move")
async def move(req: MoveReqV1, authorization: Optional[str] = Header(default=None)):
    session = hub.get_session(req.session)
    if not session:
        raise HTTPException(status_code=401)
    auth_user = get_request_user_id(authorization)
    if auth_user and auth_user != session.uuid:
        raise HTTPException(status_code=403, detail="Session does not belong to user")
    room = get_room_or_404(session.room_id)
    if not room.started:
        raise HTTPException(status_code=409, detail="Game has not started yet")

    if req.commands:
        move_message = req.commands
    elif req.new:
        move_message = str(req.source)
    elif req.target is not None:
        move_message = f"{req.source}{req.target}"
    else:
        move_message = None

    room.game.move(move_message, session.uuid)
    await broadcast_room_state(room)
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
    session_info = hub.get_session(session)
    if not session_info:
        await ws.accept()
        await ws.send_json(ErrorV1(code="INVALID_SESSION", message="Session unknown").model_dump())
        await ws.close()
        return
    room = lobby.get_room(session_info.room_id)
    if not room:
        await ws.accept()
        await ws.send_json(ErrorV1(code="INVALID_ROOM", message="Game unknown").model_dump())
        await ws.close()
        return

    # 2. Verbindung im Hub registrieren (accept() passiert im Hub)
    await hub.connect(session, ws)

    # 3. Den ersten State sofort senden (UUID nutzen!)
    totals = compute_total_points(room)
    initial_state = room.game.get_game_state_for(
        session_info.uuid,
        started=room.started,
        round_index=room.round_index,
        rounds=room.rounds,
        total_points=totals,
    )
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
