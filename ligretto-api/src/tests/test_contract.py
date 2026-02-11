from fastapi.testclient import TestClient
from app.main import app

from app.api.schemas.v1 import StateV1

client = TestClient(app)


def test_contract_endpoints_exist():
    r = client.get("/contracts/index.json")
    assert r.status_code == 200
    data = r.json()
    assert "state" in data
    assert "ws" in data


def test_state_schema_endpoint():
    r = client.get("/contracts/state.v1.json")
    assert r.status_code == 200
    schema = r.json()
    # sehr grobe sanity checks:
    assert schema.get("title") in ("StateV1", "StateV1")  # je nach Pydantic naming
    assert schema.get("type") == "object" or "properties" in schema
    assert "properties" in schema
    assert "hand" in schema["properties"]


def test_ws_server_schema_endpoint():
    r = client.get("/contracts/ws.server.v1.json")
    assert r.status_code == 200
    schema = r.json()
    assert "oneOf" in schema or "anyOf" in schema


def test_state_v1_validation_guardrail():
    payload = {
        "type": "state",
        "version": 1,
        "you": "Ray",
        "meta": {"maxPlayers": 5, "currentPlayers": 1, "winner": None},
        "players": [{"name": "Ray", "ligrettoSize": 10}],
        "table": [],
        "hand": [None, None, None, None, None, None, None],
    }
    StateV1.model_validate(payload)  # darf nicht werfen
