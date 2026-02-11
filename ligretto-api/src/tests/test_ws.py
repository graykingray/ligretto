from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_ws_connect_receives_initial_state():
    # optional: reset endpoint, falls vorhanden
    try:
        client.post("/reset")
    except Exception:
        pass

    # session erstellen
    r = client.post("/session", json={"name": "Ray", "uuid": "someuuid"})
    assert r.status_code == 200
    session = r.json()["session"]

    # websocket connect
    with client.websocket_connect(f"/ws?session={session}") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "state"
        assert msg["youId"] == "someuuid"
        assert "players" in msg
        assert "hand" in msg
        assert len(msg["hand"]) == 7
