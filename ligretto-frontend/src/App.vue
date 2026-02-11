<script setup>
import { onMounted, ref, toRaw, watch } from "vue";
import { useGame } from "./composables/useGame";

import Playfield from "./components/Playfield.vue";
import GameHeader from "./components/GameHeader.vue";
import PlayerHand from "./components/PlayerHand.vue";

const { gameState, isConnected, registerError, sessionId, createSession, sendMove, connect } =
  useGame();

const playerNameInput = ref(
  localStorage.getItem("ligretto_name") || "Spieler_" + Math.floor(Math.random() * 100),
);

const activeDropZone = ref(null);

const joinGame = async () => {
  if (!playerNameInput.value.trim()) return;

  try {
    const name = playerNameInput.value.trim();
    if (name.length < 8) {
      registerError.value = "Name zu kurz (mindestens 8 Zeichen).";
      return;
    }
    localStorage.setItem("ligretto_name", name);

    // 1. Hier ist die Session noch null (Logik ist okay)
    await createSession(name, name);

    // 2. ERST HIER ist die Session gefüllt!
    console.log("Session nach Login:", sessionId.value);
  } catch (e) {
    console.error("Fehler beim Beitreten:", e);
  }
};

const handleDragStart = (evt, sourceIndex) => {
  evt.dataTransfer.effectAllowed = "move";
  evt.dataTransfer.setData("sourceIndex", sourceIndex.toString());
  evt.currentTarget.style.opacity = "0.4";
};

const handleDragEnd = (evt) => {
  evt.currentTarget.style.opacity = "1";
  activeDropZone.value = null;
};

const handleDragOver = (evt, targetIndex) => {
  evt.preventDefault();
  activeDropZone.value = targetIndex;
};

const handleDragLeave = () => {
  activeDropZone.value = null;
};

const handleNativeDrop = (evt, targetIndex, newStack = false) => {
  evt.preventDefault();
  activeDropZone.value = null;

  const sourceIdx = evt.dataTransfer.getData("sourceIndex");
  if (sourceIdx !== "") {
    sendMove(sessionId.value, { source: sourceIdx, target: targetIndex, new: newStack });
  }
};

const logout = () => {
  localStorage.removeItem("ligretto_sid");
  window.location.reload();
  sessionId.value = null;
};

const gameVersion = ref(0);
watch(
  () => gameState.hand,
  () => gameVersion.value++,
  { deep: true },
);

watch(
  () => gameState,
  (state) => {
    const raw = toRaw(state);
    console.log("GAME STATE:", raw);
  },
  { deep: true },
);
onMounted(() => {
  if (sessionId.value && !gameState.value) {
    // Falls wir eine ID haben, verbinden wir den Socket sofort wieder
    console.log("sessionId");
    connect(sessionId.value);
  }
});
</script>

<template>
  <!-- GAME OVER -->
  <div v-if="isConnected && gameState.winner" class="winner-overlay">
    <div class="winner-box">
      <div class="winner-title">🎉 Spiel beendet</div>
      <div class="winner-name">
        Gewinner: <b>{{ gameState.winner }}</b>
      </div>

      <div class="winner-actions">
        <button @click="sendMove('reset')" class="danger-btn">Neues Spiel</button>
        <button @click="logout" class="small-btn">Logout</button>
      </div>
    </div>
  </div>

  <div class="ligretto-container">
    <!-- LOGIN -->
    <div v-if="!isConnected" class="login-overlay">
      <div class="login-box">
        <h1>Ligretto Online</h1>
        <input v-model="playerNameInput" @keyup.enter="joinGame" />
        <button @click="joinGame">Beitreten</button>

        <p v-if="registerError" class="login-error">
          {{ registerError }}
          <span v-if="slotsInfo?.maxPlayers != null && slotsInfo?.currentPlayers != null">
            ({{ slotsInfo.currentPlayers }}/{{ slotsInfo.maxPlayers }})
          </span>
        </p>
      </div>
    </div>

    <template v-else>
      <GameHeader
        :playerName="playerNameInput"
        :ligrettoSize="gameState.ligrettoSize"
        :playerNames="gameState.playerNames || []"
        @logout="logout"
      />

      <!-- Spielfläche -->
      <Playfield
        :gameStacks="gameState.table"
        :activeDropZone="activeDropZone"
        @dragover="handleDragOver"
        @dragleave="handleDragLeave"
        @drop="handleNativeDrop"
        @new="() => sendMove(sessionId, { source: 0, new: true })"
      />

      <hr />

      <!-- Spieler-Hand (ausgelagert) -->
      <PlayerHand
        :myCards="gameState.hand || []"
        :ligrettoSize="gameState.ligrettoSize"
        :gameVersion="gameVersion"
        @dragstart="handleDragStart"
        @dragend="handleDragEnd"
        @next="() => sendMove(sessionId, { commands: 'n', new: true })"
        @refill="() => sendMove(sessionId, { commands: 'l', new: true })"
      />

      <div class="footer-controls">
        <button @click="sendMove('reset')" class="danger-btn">Reset</button>
      </div>
    </template>
  </div>
</template>

<style scoped>
/* empfehlenswert, damit 100% Breite + padding nie überläuft */
.ligretto-container {
  box-sizing: border-box;

  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 20px;

  background: #1a4a1a;
  min-height: 100vh;
  color: white;
  user-select: none;
}

/* Footer bleibt hier, weil globales Layout */
.footer-controls {
  display: flex;
  gap: 10px;
  justify-content: center;
  padding-bottom: 10px;
}

/* Login gehört in App.vue */
.login-overlay {
  position: fixed;
  inset: 0;
  background: #2c3e50;
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 100;
}

.login-box {
  background: white;
  padding: 30px;
  border-radius: 12px;
  color: #333;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

button {
  padding: 10px 15px;
  border-radius: 10px;
  border: none;
  cursor: pointer;
  font-weight: bold;
}

.danger-btn {
  background: #c0392b;
  color: white;
}

input {
  padding: 10px;
  border-radius: 10px;
  border: 1px solid #ccc;
}

hr {
  width: 100%;
  border: none;
  border-top: 1px solid rgba(255, 255, 255, 0.22);
}

.winner-overlay {
  position: fixed;
  inset: 0;
  background: rgba(10, 20, 10, 0.75);
  backdrop-filter: blur(6px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 200; /* über login (100) */
}

.winner-box {
  width: min(520px, calc(100vw - 40px));
  background: rgba(255, 255, 255, 0.95);
  color: #222;
  border-radius: 18px;
  padding: 22px 18px;
  box-shadow: 0 18px 50px rgba(0, 0, 0, 0.45);
  border: 2px solid rgba(255, 255, 255, 0.6);
  text-align: center;
}

.winner-title {
  font-size: 1.6rem;
  font-weight: 900;
  margin-bottom: 10px;
}

.winner-name {
  font-size: 1.2rem;
  margin-bottom: 16px;
}

.winner-actions {
  display: flex;
  gap: 10px;
  justify-content: center;
  flex-wrap: wrap;
}

.login-error {
  margin: 0;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(192, 57, 43, 0.12);
  color: #c0392b;
  border: 1px solid rgba(192, 57, 43, 0.25);
  font-weight: 700;
}
</style>
