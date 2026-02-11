from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_register_creates_session_and_state():
    r = client.post("/session", json={"name": "Ray", "uuid": "someuuid"})
    assert r.status_code == 200, f"Fehler: {r.json()}"

    data = r.json()
    assert "session" in data
    assert isinstance(data["session"], str)
    assert len(data["session"]) > 10

    assert "state" in data
    state = data["state"]

    # dein Contract/Shape (anpassen, je nachdem was du zurückgibst)
    assert state["players"]["names"] is not None or "players" in state
