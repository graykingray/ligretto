<script setup>
import Card from "./Card.vue";
import CardBack from "@/components/CardBack.vue";

defineProps({
  myCards: { type: Array, required: true },
  ligrettoSize: { type: [Number, String], required: true },
  gameVersion: { type: [Number, String], default: 0 },
  selectedSource: { type: [Number, String, null], default: null },
  enableDrag: { type: Boolean, default: true },
});

const emit = defineEmits(["dragstart", "dragend", "next", "refill", "select"]);
</script>

<template>
  <div class="row player-hand" :key="gameVersion">
    <!-- Obere Reihe: Front + Ligretto -->
    <div class="hand-row fronts">
      <!-- Front (1–5) -->
      <div v-for="n in 5" :key="n" class="card-slot">
        <label>F{{ n }}</label>

        <Card
          v-if="myCards && myCards[n]"
          :color="myCards[n].color"
          :number="myCards[n].number"
          :class="{ 'is-selected': selectedSource === n }"
          :draggable="enableDrag"
          @click="() => emit('select', n)"
          @dragstart="(e) => emit('dragstart', e, n)"
          @dragend="(e) => emit('dragend', e)"
        />
        <Card v-else placeholder />
      </div>

      <!-- Ligretto (6) -->
      <div class="card-slot ligretto-slot">
        <label>Ligretto</label>

        <div class="ligretto-click action-card">
          <Card
            v-if="myCards && myCards[6]"
            ligretto
            :color="myCards[6].color"
            :number="myCards[6].number"
            :class="{ 'is-selected': selectedSource === 6 }"
            :draggable="enableDrag"
            @click="() => emit('select', 6)"
            @dragstart="(e) => emit('dragstart', e, 6)"
            @dragend="(e) => emit('dragend', e)"
          />
          <Card v-else placeholder />
        </div>

        <div class="badge">{{ ligrettoSize }}</div>
        <button class="action-btn" @click="emit('refill')">Auffüllen</button>
      </div>
    </div>

    <!-- Untere Reihe: Hand -->
    <div class="hand-row hand-only">
      <div class="card-slot hand-slot">
        <label>Hand</label>

        <div class="hand-stack" :class="{ 'is-empty': !(myCards && myCards[0]) }">
          <!-- Backcards -->
          <div v-if="myCards && myCards[0]" class="backcard back-1" aria-hidden="true"></div>
          <div v-if="myCards && myCards[0]" class="backcard back-2" aria-hidden="true"></div>

          <!-- Top Card -->
          <Card
            v-if="myCards && myCards[0]"
            class="top-card action-card"
            :color="myCards[0].color"
            :number="myCards[0].number"
            :class="{ 'is-selected': selectedSource === 0 }"
            :draggable="enableDrag"
            @click="() => emit('select', 0)"
            @dragstart="(e) => emit('dragstart', e, 0)"
            @dragend="(e) => emit('dragend', e)"
          />
          <CardBack v-else empty @click="emit('next')" />
        </div>
        <button class="action-btn" @click="emit('next')">Nächste</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.row {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  background: rgba(0, 0, 0, 0.18);
  padding: 15px;
  border-radius: 15px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.hand-row {
  display: flex;
  gap: 15px;
  justify-content: center;
  align-items: flex-end;
  flex-wrap: wrap;
}

.hand-row.fronts {
  margin-bottom: 12px;
}

.hand-row.hand-only {
  justify-content: center;
  padding-top: 6px;
  border-top: 1px dashed rgba(255, 255, 255, 0.25);
}

.card-slot {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

/* Badge */
.badge {
  background: #e74c3c;
  color: white;
  border-radius: 50%;
  padding: 2px 8px;
  margin-top: -10px;
  font-weight: bold;
  z-index: 10;
}

/* Ligretto: immer klickbar */
.ligretto-click {
  cursor: pointer;
}

/* === Hand-Deck: Single Source of Truth === */
.hand-stack {
  --cw: var(--card-width, 75px);
  --ch: var(--card-height, 110px);
  --cr: var(--card-radius, 12px);
  --cb: var(--card-border, 3px);

  position: relative;
  width: var(--cw);
  height: var(--ch);
  overflow: visible;
}

/* Backcards: exakt gleiche Außenbox wie Card.vue */
.backcard {
  width: var(--cw);
  height: var(--ch);

  position: absolute;
  top: 0;
  left: 0;

  box-sizing: border-box; /* <-- WICHTIG */
  border-radius: var(--cr);
  border: var(--cb) solid rgba(255, 255, 255, 0.95);

  pointer-events: none;

  background:
    radial-gradient(circle at 30% 25%, rgba(255, 255, 255, 0.2), transparent 45%),
    radial-gradient(circle at 70% 70%, rgba(255, 255, 255, 0.12), transparent 50%),
    rgba(20, 40, 90, 0.9);

  box-shadow:
    0 8px 18px rgba(0, 0, 0, 0.28),
    0 2px 6px rgba(0, 0, 0, 0.18);
}

/* Innenoutline wie bei deiner Card */
.backcard::after {
  content: "";
  position: absolute;
  inset: calc(var(--cb) * 2);
  box-sizing: border-box; /* <-- auch hier */
  border-radius: 8px;
  border: 2px solid rgba(255, 255, 255, 0.85);
  pointer-events: none;
}

/* Sichtbarer Stapel: backcards leicht versetzt */
.back-1 {
  transform: translate(-10px, -12px) rotate(-5deg);
  opacity: 0.85;
  z-index: 1;
}

.back-2 {
  transform: translate(-5px, -6px) rotate(-3deg);
  opacity: 0.92;
  z-index: 2;
}

/* Top-Card immer oben */
.hand-stack :deep(.card.top-card) {
  position: relative;
  z-index: 3;
}

/* Klickbar */
.hand-slot :deep(.card.top-card) {
  cursor: pointer;
}

/* Klickbar */
.hand-slot :deep(.card.top-card) {
  cursor: pointer;
}

/* === ACTION GLOW === */

@keyframes soft-pulse {
  0% {
    box-shadow:
      0 0 0 rgba(255, 255, 255, 0),
      0 0 0 rgba(0, 0, 0, 0);
  }
  50% {
    box-shadow:
      0 0 14px rgba(255, 255, 255, 0.35),
      0 0 24px rgba(255, 255, 255, 0.15);
  }
  100% {
    box-shadow:
      0 0 0 rgba(255, 255, 255, 0),
      0 0 0 rgba(0, 0, 0, 0);
  }
}

/* Hand + Ligretto */
.action-card :deep(.card),
.action-card.card {
  animation: soft-pulse 2.8s ease-in-out infinite;
}

/* Hover: direkteres Feedback */
.action-card :deep(.card:hover),
.action-card.card:hover {
  animation: none;
  box-shadow:
    0 0 0 2px rgba(255, 255, 255, 0.6),
    0 0 22px rgba(255, 255, 255, 0.45);
}

/* Click: kurzer “Push” */
.action-card :deep(.card:active),
.action-card.card:active {
  transform: scale(0.96);
}

.action-btn {
  margin-top: 6px;
  padding: 6px 10px;
  border-radius: 10px;
  border: none;
  font-weight: 700;
  cursor: pointer;
  color: white;
  background: rgba(255, 255, 255, 0.18);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2);
}

.action-btn:active {
  transform: scale(0.97);
}

:deep(.card.is-selected) {
  outline: 3px solid rgba(255, 255, 255, 0.85);
  outline-offset: 2px;
  box-shadow:
    0 0 0 3px rgba(46, 204, 113, 0.5),
    0 10px 22px rgba(0, 0, 0, 0.45);
}

@media (max-width: 680px) {
  .row {
    padding: 10px;
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    justify-items: center;
    align-items: start;
  }

  .hand-row {
    gap: 8px;
    display: contents;
  }

  .card-slot {
    gap: 4px;
    width: 100%;
  }

  .action-btn {
    padding: 5px 6px;
    font-size: 0.75rem;
  }
}

@media (max-width: 480px) {
  .row {
    padding: 8px;
    gap: 6px;
  }
}
</style>
