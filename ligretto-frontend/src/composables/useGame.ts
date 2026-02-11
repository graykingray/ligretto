import { ref } from "vue";
import type { components } from "@/types/api";

// Typen extrahieren
type GameState = components["schemas"]["StateV1"];
type MoveReq = components["schemas"]["MoveReqV1"];
type SessionCreate = components["schemas"]["SessionCreateV1"];
type SessionResponse = components["schemas"]["SessionCreatedV1"];

const API_BASE = "http://localhost:8004";
const WS_BASE = "ws://localhost:8004";

export function useGame() {
  const gameState = ref<GameState | null>(null);
  const isConnected = ref(false);
  const sessionId = ref<string | null>(localStorage.getItem("ligretto_sid"));
  let socket: WebSocket | null = null;

  const registerError = ref<string | null>(null);

  async function createSession(name: string, uuid: string) {
    registerError.value = null; // Reset vor neuem Versuch

    try {
      const res = await fetch(`${API_BASE}/session`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, uuid }),
      });

      if (!res.ok) {
        // Hier holen wir die "detail"-Nachricht aus deinem HTTPException(status_code=409)
        const errorData = await res.json();
        throw new Error(errorData.detail || "Registrierung fehlgeschlagen");
      }

      const data: SessionResponse = await res.json();
      localStorage.setItem("ligretto_sid", data.session);
      sessionId.value = data.session;
      gameState.value = data.state;
      connect(data.session);
      return data.session;
    } catch (e: any) {
      // Das füllt dein "registerError" für die UI
      registerError.value = e.message;
      console.error("Login Error:", e.message);
      throw e; // Weiterwerfen, falls die Komponente es auch wissen muss
    }
  }

  // 2. State-Updates empfangen (WebSocket)
  function connect(sessionId: string) {
    socket = new WebSocket(`${WS_BASE}/ws?session=${sessionId}`);

    socket.onopen = () => {
      isConnected.value = true;
    };
    socket.onclose = () => {
      isConnected.value = false;
    };
    socket.onmessage = (event) => {
      // Das Backend schickt hier direkt das StateV1 Objekt
      gameState.value = JSON.parse(event.data);
    };
  }

  // 3. Spielzug machen (HTTP)
  async function sendMove(sessionId: string, move: Omit<MoveReq, "session">) {
    console.log(move);
    const payload: MoveReq = { ...move, session: sessionId };
    await fetch(`${API_BASE}/move`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    // Wir warten nicht auf die Antwort; der neue State kommt via WebSocket!
  }

  return {
    gameState,
    isConnected,
    registerError,
    sessionId,
    createSession,
    sendMove,
    connect,
  };
}
