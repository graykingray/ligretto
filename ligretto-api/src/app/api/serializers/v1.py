from app.api.schemas.v1 import StateV1
from game.game import Game


def serialize_state_v1(game: Game, uuid: str) -> dict:
    payload = game.get_game_state_for(uuid)  # <- dein Adapter aus game.update_game_state()
    # Guardrail: bricht sofort, wenn du den Contract versehentlich verletzt
    return StateV1.model_validate(payload).model_dump()
