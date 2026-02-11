from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_move_smoke():
    # Neues Spiel / Session
    r = client.post("/session", json={"name": "Ray", "uuid": "some_uuid"})
    assert r.status_code == 200, f"Fehler: {r.json()}"

    session = r.json()["session"]

    # Einfacher Move (source=0 → new stack simulieren)
    move = {"session": session, "source": 0, "new": True}

    r2 = client.post("/move", json=move)
    assert r2.status_code == 200
    assert r2.json()["ok"] is True


def test_move_next_hand_smoke():
    # Neues Spiel / Session
    r = client.post("/session", json={"name": "Ray", "uuid": "some_uuid"})
    assert r.status_code == 200, f"Fehler: {r.json()}"

    session = r.json()["session"]

    # Einfacher Move (source=0 → new stack simulieren)
    move = {"session": session, "command": "n", "new": True}

    r2 = client.post("/move", json=move)
    assert r2.status_code == 200, f"Fehler: {r2.json()}"
    assert r2.json()["ok"] is True
