<script setup>
import { computed, onMounted, ref, toRaw, watch } from "vue";
import { useGame } from "./composables/useGame";

import Playfield from "./components/Playfield.vue";
import GameHeader from "./components/GameHeader.vue";
import PlayerHand from "./components/PlayerHand.vue";

const {
  gameState,
  isConnected,
  registerError,
  lobbyError,
  lobbyGames,
  sessionId,
  joinGame,
  listGames,
  createGame,
  startGame,
  resetRound,
  sendMove,
  connect,
} = useGame();

const playerNameInput = ref(
  localStorage.getItem("ligretto_name") || "Spieler_" + Math.floor(Math.random() * 100),
);
const lobbyGameName = ref("");
const currentRoomId = ref(localStorage.getItem("ligretto_room"));
const isLoggedIn = ref(Boolean(window.keycloak?.authenticated));

const activeDropZone = ref(null);
const selectedSource = ref(null);
const enableDrag = ref(true);

const login = async () => {
  if (!playerNameInput.value.trim()) return;

  try {
    const name = playerNameInput.value.trim();
    localStorage.setItem("ligretto_name", name);
    isLoggedIn.value = true;
    await listGames();
  } catch (e) {
    console.error("Fehler beim Beitreten:", e);
  }
};

const refreshLobby = async () => {
  await listGames();
};

const handleCreateGame = async () => {
  const name = lobbyGameName.value.trim();
  if (!name) return;
  const game = await createGame(name);
  lobbyGameName.value = "";
  if (game) {
    await handleJoinGame(game.id);
  }
};

const handleJoinGame = async (roomId) => {
  if (!playerNameInput.value.trim()) return;
  const name = playerNameInput.value.trim();
  await joinGame(roomId, name, name);
  currentRoomId.value = roomId;
  localStorage.setItem("ligretto_room", roomId);
};

const handleStartGame = async (roomId) => {
  await startGame(roomId);
};

const handleResetRound = async () => {
  if (!currentRoomId.value) return;
  await resetRound(currentRoomId.value);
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
    selectedSource.value = null;
  }
};

const selectSource = (sourceIndex) => {
  selectedSource.value = selectedSource.value === sourceIndex ? null : sourceIndex;
};

const handleTapTarget = (targetIndex, newStack = false) => {
  if (selectedSource.value == null) return;
  if (newStack) {
    sendMove(sessionId.value, { source: selectedSource.value, new: true });
  } else {
    sendMove(sessionId.value, { source: selectedSource.value, target: targetIndex });
  }
  selectedSource.value = null;
};

const logout = () => {
  localStorage.removeItem("ligretto_sid");
  localStorage.removeItem("ligretto_room");
  localStorage.removeItem("ligretto_token");
  const keycloak = window.keycloak;
  if (keycloak?.logout) {
    const base = window.location.origin;
    keycloak.logout({ redirectUri: `${base}/ligretto/` });
    return;
  }
  gameState.value = null;
  isLoggedIn.value = false;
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
onMounted(async () => {
  if (window.keycloak?.authenticated) {
    const keycloakName = localStorage.getItem("ligretto_name");
    if (keycloakName) {
      playerNameInput.value = keycloakName;
    }
    isLoggedIn.value = true;
  }
  if (sessionId.value && !gameState.value) {
    // Falls wir eine ID haben, verbinden wir den Socket sofort wieder
    console.log("sessionId");
    isLoggedIn.value = true;
    connect(sessionId.value);
  }
  if (isLoggedIn.value) {
    await listGames();
  }
  if (window.matchMedia) {
    enableDrag.value = !window.matchMedia("(pointer: coarse)").matches;
  }
});

const showGame = computed(
  () => isConnected.value && gameState.value && gameState.value.meta?.started,
);
const showLobby = computed(() => isLoggedIn.value && !showGame.value);
const currentPlayerName = computed(() => {
  const state = gameState.value;
  if (!state?.players?.length) return playerNameInput.value;
  const me = state.players.find((player) => player.id === state.youId);
  return me?.name || playerNameInput.value;
});
const currentPlayerPoints = computed(() => {
  const state = gameState.value;
  if (!state?.players?.length) return 0;
  const me = state.players.find((player) => player.id === state.youId);
  return me?.points ?? 0;
});
const winnerId = computed(() => gameState.value?.meta?.winnerId || null);
const winnerName = computed(() => {
  const state = gameState.value;
  if (!state?.players?.length || !winnerId.value) return null;
  const winner = state.players.find((player) => player.id === winnerId.value);
  return winner?.name || winnerId.value;
});
const rounds = computed(() => gameState.value?.meta?.rounds || []);
const scoreGrid = computed(() => {
  const players = gameState.value?.players || [];
  return `minmax(70px, 1fr) repeat(${players.length}, minmax(0, 1fr))`;
});
const scoreTotals = computed(() => {
  const totals = {};
  const players = gameState.value?.players || [];
  for (const player of players) {
    totals[player.id] = 0;
  }
  for (const round of rounds.value) {
    for (const player of players) {
      totals[player.id] += round.scores?.[player.id] || 0;
    }
  }
  return totals;
});
</script>

<template>
  <!-- GAME OVER -->
  <div v-if="isConnected && winnerId" class="winner-overlay">
    <div class="winner-box">
      <div class="winner-title">🎉 Spiel beendet</div>
      <div class="winner-name">
        Gewinner: <b>{{ winnerName }}</b>
      </div>

      <div class="winner-table">
        <div class="winner-row winner-head" :style="{ gridTemplateColumns: scoreGrid }">
          <div>Runde</div>
          <div v-for="player in gameState.players || []" :key="player.id">
            {{ player.name }}
          </div>
        </div>
        <div
          v-for="round in rounds"
          :key="round.index"
          class="winner-row"
          :style="{ gridTemplateColumns: scoreGrid }"
        >
          <div>R{{ round.index }}</div>
          <div v-for="player in gameState.players || []" :key="player.id">
            {{ round.scores?.[player.id] ?? 0 }}
          </div>
        </div>
        <div class="winner-row winner-sum" :style="{ gridTemplateColumns: scoreGrid }">
          <div>Summe</div>
          <div v-for="player in gameState.players || []" :key="player.id">
            {{ scoreTotals[player.id] ?? 0 }}
          </div>
        </div>
      </div>

      <div class="winner-actions">
        <button @click="handleResetRound" class="danger-btn">Neue Runde</button>
        <button @click="logout" class="small-btn">Logout</button>
      </div>
    </div>
  </div>

  <div class="ligretto-container">
    <!-- LOGIN -->
    <div v-if="!isLoggedIn && !showGame" class="login-overlay">
      <div class="login-box">
        <h1>Ligretto Online</h1>
        <input v-model="playerNameInput" @keyup.enter="login" />
        <button @click="login">Weiter</button>

        <p v-if="registerError" class="login-error">
          {{ registerError }}
        </p>
      </div>
    </div>

    <template v-else-if="showLobby">
      <div class="lobby">
        <div class="lobby-header">
          <div>
            <h2>Lobby</h2>
            <div class="lobby-subtitle">
              Eingeloggt als <b>{{ playerNameInput }}</b>
            </div>
          </div>
          <div class="lobby-header-actions">
            <button class="small-btn" @click="refreshLobby">Aktualisieren</button>
            <button class="small-btn" @click="logout">Logout</button>
          </div>
        </div>

        <div class="lobby-create">
          <input
            v-model="lobbyGameName"
            placeholder="Spielname"
            @keyup.enter="handleCreateGame"
          />
          <button @click="handleCreateGame">Neues Spiel</button>
        </div>

        <p v-if="lobbyError" class="login-error">{{ lobbyError }}</p>
        <p v-if="registerError" class="login-error">{{ registerError }}</p>

        <div class="game-list">
          <div v-for="game in lobbyGames" :key="game.id" class="game-card">
            <div class="game-title">{{ game.name }}</div>
            <div class="game-meta">
              {{ game.currentPlayers }}/{{ game.maxPlayers }} Spieler ·
              {{ game.started ? "Läuft" : "Wartet" }}
            </div>
            <div class="game-actions">
              <button
                class="small-btn"
                @click="handleJoinGame(game.id)"
                :disabled="game.currentPlayers >= game.maxPlayers"
              >
                Beitreten
              </button>
              <button
                v-if="currentRoomId === game.id && !game.started"
                class="small-btn"
                @click="handleStartGame(game.id)"
              >
                Starten
              </button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <template v-else>
      <GameHeader
        :playerName="currentPlayerName"
        :ligrettoSize="gameState.ligrettoSize"
        :players="gameState.players || []"
        :currentUserId="gameState.youId"
        :currentPoints="currentPlayerPoints"
        @logout="logout"
      />

      <!-- Spielfläche -->
      <Playfield
        :gameStacks="gameState.table"
        :activeDropZone="activeDropZone"
        @dragover="handleDragOver"
        @dragleave="handleDragLeave"
        @drop="handleNativeDrop"
        @tap="handleTapTarget"
      />

      <hr />

      <!-- Spieler-Hand (ausgelagert) -->
      <PlayerHand
        :myCards="gameState.hand || []"
        :ligrettoSize="gameState.ligrettoSize"
        :gameVersion="gameVersion"
        :selectedSource="selectedSource"
        :enableDrag="enableDrag"
        @select="selectSource"
        @dragstart="handleDragStart"
        @dragend="handleDragEnd"
        @next="() => sendMove(sessionId, { commands: 'n', new: true })"
        @refill="() => sendMove(sessionId, { commands: 'l', new: true })"
      />

      <div class="footer-controls">
        <button @click="handleResetRound" class="danger-btn">Neue Runde</button>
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
  width: min(420px, calc(100vw - 40px));
}

button {
  padding: 10px 15px;
  border-radius: 10px;
  border: none;
  cursor: pointer;
  font-weight: bold;
}

.small-btn {
  padding: 8px 12px;
  font-size: 0.85rem;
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

.winner-table {
  margin: 16px 0;
  display: grid;
  gap: 6px;
  width: 100%;
  overflow-x: auto;
  padding-bottom: 4px;
}

.winner-row {
  display: grid;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 10px;
  background: rgba(0, 0, 0, 0.05);
  text-align: left;
  font-weight: 700;
  align-items: center;
}

.winner-head {
  background: rgba(0, 0, 0, 0.1);
  font-weight: 900;
}

.winner-sum {
  background: rgba(0, 0, 0, 0.12);
  font-weight: 900;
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

.lobby {
  width: min(900px, calc(100vw - 40px));
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.lobby-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.lobby-subtitle {
  font-size: 0.95rem;
  opacity: 0.85;
  margin-top: 4px;
}

.lobby-header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.lobby-create {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.game-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.game-card {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.16);
  border-radius: 12px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.game-title {
  font-weight: 800;
  font-size: 1.1rem;
}

.game-meta {
  font-size: 0.9rem;
  opacity: 0.85;
}

.game-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

@media (max-width: 900px) {
  .ligretto-container {
    padding: 16px;
  }

  .game-list {
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  }
}

@media (max-width: 680px) {
  .ligretto-container {
    padding: 12px;
    gap: 12px;
  }

  .login-box {
    padding: 22px;
  }

  .lobby {
    width: calc(100vw - 24px);
  }

  .game-list {
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  }
}

@media (max-width: 480px) {
  .ligretto-container {
    padding: 10px;
  }

  .login-box {
    padding: 18px;
  }

  .lobby {
    width: calc(100vw - 20px);
  }

  .game-list {
    grid-template-columns: 1fr;
  }
}
</style>
