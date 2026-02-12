<script setup>
import Card from "./Card.vue";

const props = defineProps({
  gameStacks: { type: Array, required: true },
  activeDropZone: { type: [Number, String, null], default: null },
});

const emit = defineEmits(["dragover", "dragleave", "drop", "tap"]);
</script>

<template>
  <div class="playfield">
    <div class="playfield-inner">
      <div class="stack-grid">
        <!-- Bestehende Stapel -->
        <div
          v-for="(card, index) in gameStacks"
          :key="'stack-' + index"
          class="slot drop-target"
          :class="{ 'is-hovered': activeDropZone === index }"
          @dragover="(e) => emit('dragover', e, index)"
          @dragleave="() => emit('dragleave')"
          @drop="(e) => emit('drop', e, index)"
          @click="() => emit('tap', index)"
        >
          <Card v-if="card" :color="card.color" :number="card.number" />
          <Card v-else empty />
        </div>

        <!-- Neue Zone -->
        <div
          class="slot drop-target new-zone"
          :class="{ 'is-hovered': activeDropZone === 'new' }"
          @dragover="(e) => emit('dragover', e, 'new')"
          @dragleave="() => emit('dragleave')"
          @drop="(e) => emit('drop', e, null, true)"
          @click="() => emit('tap', null, true)"
        >
          <Card placeholder />
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.playfield {
  box-sizing: border-box;
  width: 100%;
  border-radius: 18px;
  padding: 18px;

  /* dunkler Tisch */
  background:
    radial-gradient(circle at 30% 20%, rgba(255, 255, 255, 0.08), rgba(0, 0, 0, 0) 55%),
    radial-gradient(circle at 70% 80%, rgba(255, 255, 255, 0.06), rgba(0, 0, 0, 0) 50%),
    rgba(0, 0, 0, 0.22);
  box-shadow:
    0 10px 24px rgba(0, 0, 0, 0.35),
    inset 0 1px 0 rgba(255, 255, 255, 0.1);
  position: relative;
  overflow: hidden;
}

/* “Ligretto-Bubbles” */
.playfield::before {
  content: "";
  position: absolute;
  inset: -40px;
  background:
    radial-gradient(
      circle at 12% 18%,
      rgba(255, 255, 255, 0.12) 0 14px,
      rgba(255, 255, 255, 0) 15px
    ),
    radial-gradient(
      circle at 28% 70%,
      rgba(255, 255, 255, 0.08) 0 18px,
      rgba(255, 255, 255, 0) 19px
    ),
    radial-gradient(
      circle at 55% 35%,
      rgba(255, 255, 255, 0.1) 0 12px,
      rgba(255, 255, 255, 0) 13px
    ),
    radial-gradient(
      circle at 78% 22%,
      rgba(255, 255, 255, 0.07) 0 22px,
      rgba(255, 255, 255, 0) 23px
    ),
    radial-gradient(
      circle at 86% 72%,
      rgba(255, 255, 255, 0.09) 0 16px,
      rgba(255, 255, 255, 0) 17px
    ),
    radial-gradient(
      circle at 40% 90%,
      rgba(255, 255, 255, 0.06) 0 26px,
      rgba(255, 255, 255, 0) 27px
    );
  filter: blur(0.2px);
  opacity: 0.9;
  pointer-events: none;
}

.playfield-inner {
  position: relative;
  z-index: 1;
}

.stack-grid {
  display: flex;
  gap: 16px;
  justify-content: center;
  align-items: flex-end;
  min-height: 170px;
  flex-wrap: wrap;
}

.slot {
  display: flex;
  flex-direction: column;
  align-items: center;
  transition:
    transform 0.18s ease,
    background 0.18s ease;
  padding: 6px;
  border-radius: 14px;
}

/* “Pocket” Look pro Slot */
.drop-target {
  background: rgba(255, 255, 255, 0.06);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.1),
    inset 0 -8px 18px rgba(0, 0, 0, 0.25);
}

/* Hover */
.drop-target.is-hovered {
  background: rgba(255, 255, 255, 0.14);
  transform: translateY(-2px) scale(1.03);
  outline: 2px solid rgba(255, 255, 255, 0.25);
  outline-offset: 2px;
}

@media (max-width: 900px) {
  .playfield {
    padding: 14px;
  }

  .stack-grid {
    gap: 12px;
    min-height: 150px;
  }
}

@media (max-width: 680px) {
  .playfield {
    padding: 12px;
  }

  .stack-grid {
    gap: 8px;
    min-height: 120px;
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    justify-items: center;
  }
}

@media (max-width: 480px) {
  .playfield {
    padding: 10px;
  }

  .stack-grid {
    gap: 6px;
    min-height: 110px;
  }
}
</style>
