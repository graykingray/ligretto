<script setup>
const props = defineProps({
  playerName: { type: String, required: true },
  ligrettoSize: { type: [Number, String], required: true },
  players: { type: Array, default: () => [] },
  currentUserId: { type: String, required: true },
  currentPoints: { type: [Number, String], required: true },
});

const emit = defineEmits(["logout"]);

const initials = (name = "") =>
  name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("") || "?";

const isMe = (player) => player?.id === props.currentUserId;
</script>

<template>
  <div class="game-header">
    <div class="topline">
      <div class="me">
        <span
          >Spieler: <b>{{ playerName }}</b></span
        >
        <span class="dot">•</span>
        <span
          >Ligretto-Rest: <b>{{ ligrettoSize }}</b></span
        >
        <span class="dot">•</span>
        <span
          >Punkte: <b>{{ currentPoints }}</b></span
        >
      </div>

      <button class="small-btn" @click="emit('logout')">Logout</button>
    </div>

    <div v-if="players.length" class="players">
      <div
        v-for="player in players"
        :key="player.id"
        class="player-chip"
        :class="{ me: isMe(player) }"
      >
        <div class="avatar">{{ initials(player.name) }}</div>
        <div class="name">
          {{ player.name }}
          <span class="ligretto-size">({{ player.ligrettoSize }})</span>
          <span v-if="isMe(player)" class="tag">du</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.game-header {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 14px;
  background: rgba(0, 0, 0, 0.25);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.1);
}

.topline {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
}

.me {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.dot {
  opacity: 0.6;
}

.small-btn {
  padding: 6px 10px;
  border-radius: 10px;
  border: none;
  cursor: pointer;
  font-weight: bold;
}

/* Spielerleiste */
.players {
  display: flex;
  gap: 10px;
  overflow-x: auto;
  padding-bottom: 4px;
}

.player-chip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
  min-width: 150px;
}

.player-chip.me {
  background: rgba(46, 204, 113, 0.14);
  border-color: rgba(46, 204, 113, 0.35);
}

.avatar {
  width: 34px;
  height: 34px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  font-weight: 900;
  background: rgba(255, 255, 255, 0.14);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18);
}

.name {
  font-weight: 800;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.ligretto-size {
  margin-left: 6px;
  font-weight: 700;
  opacity: 0.85;
}

.tag {
  margin-left: 8px;
  font-size: 0.8rem;
  font-weight: 900;
  opacity: 0.85;
}

@media (max-width: 680px) {
  .topline {
    flex-direction: column;
    align-items: flex-start;
  }

  .player-chip {
    min-width: 130px;
  }

  .avatar {
    width: 30px;
    height: 30px;
    border-radius: 10px;
  }
}
</style>
