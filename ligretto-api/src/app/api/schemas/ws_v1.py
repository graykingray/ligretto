from __future__ import annotations

from typing import Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field

from .v1 import StateV1, ErrorV1


# -------------------------
# Server -> Client Messages
# -------------------------
WsServerMessageV1 = Union[StateV1, ErrorV1]


# -------------------------
# Client -> Server Messages
# (optional; falls du Commands über WS erlauben willst)
# -------------------------


class WsCommandMoveV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["move"] = "move"
    version: Literal[1] = 1

    # optional: Session / playerId falls du WS-Commands ohne HTTP nutzt
    session: Optional[str] = Field(default=None, min_length=8, max_length=256)

    source: int = Field(ge=0, le=6)
    target: Optional[int] = Field(default=None, ge=0)
    new: bool = False


class WsCommandNextV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["next"] = "next"
    version: Literal[1] = 1
    session: Optional[str] = Field(default=None, min_length=8, max_length=256)


class WsCommandRefillV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["refill"] = "refill"
    version: Literal[1] = 1
    session: Optional[str] = Field(default=None, min_length=8, max_length=256)


WsClientMessageV1 = Union[WsCommandMoveV1, WsCommandNextV1, WsCommandRefillV1]
