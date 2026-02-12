from __future__ import annotations

from enum import Enum
from typing import List, Optional, Literal, Dict
from pydantic import BaseModel, Field, ConfigDict

ColorV1 = Literal["red", "blue", "green", "yellow"]
BackColorV1 = Literal["red", "blue", "green", "yellow", "gold"]


class CardV1(BaseModel):
    model_config = ConfigDict(extra="forbid")
    number: int = Field(ge=1, le=10)
    color: ColorV1
    backColor: BackColorV1


class PlayerInfoV1(BaseModel):
    """
    id: stabile Identität (später Keycloak 'sub')
    name: Display-Name (kann sich ändern)
    """

    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=32)
    color: BackColorV1
    ligrettoSize: int = Field(ge=0)
    points: int
    totalPoints: int


class RoundResultV1(BaseModel):
    model_config = ConfigDict(extra="forbid")
    index: int = Field(ge=1)
    winnerId: Optional[str] = Field(default=None, min_length=8, max_length=128)
    scores: Dict[str, int]


class MetaV1(BaseModel):
    model_config = ConfigDict(extra="forbid")
    maxPlayers: int = Field(ge=1)
    currentPlayers: int = Field(ge=0)
    winnerId: Optional[str] = Field(default=None, min_length=8, max_length=128)
    started: bool = False
    round: int = Field(ge=1)
    rounds: List[RoundResultV1] = Field(default_factory=list)


class StateV1(BaseModel):
    """
    Contract v1: personalisierter State.
    - youId ist die stabile Identität des aktuellen Clients.
    - hand ist IMMER 7 Slots (null erlaubt).
    """

    model_config = ConfigDict(extra="forbid")

    type: Literal["state"] = "state"
    version: Literal[1] = 1

    youId: str = Field(min_length=8, max_length=128)
    meta: MetaV1

    players: List[PlayerInfoV1]
    table: List[Optional[CardV1]]
    hand: List[Optional[CardV1]] = Field(min_length=7, max_length=7)
    ligrettoSize: int = Field(ge=0)


class ErrorV1(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["error"] = "error"
    version: Literal[1] = 1

    code: str
    message: str


class SessionCreateV1(BaseModel):
    name: str = Field(min_length=1, max_length=24)
    uuid: str = Field(min_length=8, max_length=128)


class SessionCreatedV1(BaseModel):
    type: Literal["session"] = "session"
    session: str
    state: StateV1


class LobbyCreateV1(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=32)


class LobbyGameV1(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=6, max_length=64)
    name: str = Field(min_length=1, max_length=32)
    maxPlayers: int = Field(ge=1)
    currentPlayers: int = Field(ge=0)
    started: bool


class LobbyListV1(BaseModel):
    model_config = ConfigDict(extra="forbid")
    games: List[LobbyGameV1]


class CommandsV1(str, Enum):
    NEXT_STACK = "n"
    LIGRETTO_STACK = "l"


class MoveReqV1(BaseModel):
    session: str
    source: Optional[int] = Field(default=None, ge=0, le=6)
    target: Optional[int] = Field(default=None, ge=0)
    new: bool = False
    commands: Optional[CommandsV1] = None
