<template>
  <div class="card" :class="[color, { empty, placeholder, ligretto }]" v-bind="$attrs">
    <!-- Placeholder / Empty -->
    <template v-if="placeholder">
      <span class="symbol plus">+</span>
    </template>

    <template v-else-if="empty">
      <span class="symbol dash">-</span>
    </template>

    <!-- Normale Karte -->
    <template v-else>
      <span class="number center">{{ number }}</span>

      <span class="number corner top-left">{{ number }}</span>
      <span class="number corner top-right">{{ number }}</span>
      <span class="number corner bottom-left">{{ number }}</span>
      <span class="number corner bottom-right">{{ number }}</span>
    </template>
  </div>
</template>

<script setup>
defineOptions({ inheritAttrs: false });

defineProps({
  color: { type: String, default: "" },
  number: { type: [Number, String], default: "" },

  empty: { type: Boolean, default: false },
  placeholder: { type: Boolean, default: false },
  ligretto: { type: Boolean, default: false },
});
</script>

<style scoped>
.card {
  width: var(--card-width, 75px);
  height: var(--card-height, 110px);
  border-radius: var(--card-radius, 12px);
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  box-sizing: border-box;

  background: white;
  color: white;

  /* äußerer weißer Kartenrand */
  border: var(--card-border, 3px) solid white;

  box-shadow:
    0 8px 18px rgba(0, 0, 0, 0.35),
    0 2px 6px rgba(0, 0, 0, 0.25);

  cursor: grab;
  user-select: none;
  transition:
    transform 120ms ease,
    box-shadow 120ms ease;
}

/* Innerer Outline + Glanz */
.card:not(.empty):not(.placeholder)::before {
  content: "";
  position: absolute;
  inset: calc(var(--card-border, 3px) * 2);
  border-radius: calc(var(--card-radius, 12px) - 4px);

  border: 2px solid rgba(255, 255, 255, 0.85);

  background: linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.25) 0%,
    rgba(255, 255, 255, 0.05) 40%,
    rgba(0, 0, 0, 0.08) 100%
  );

  pointer-events: none;
}

/* Hover Lift */
.card:not(.empty):not(.placeholder):hover {
  transform: translateY(-2px);
  box-shadow:
    0 10px 22px rgba(0, 0, 0, 0.45),
    0 3px 8px rgba(0, 0, 0, 0.3);
}

/* Farben */
.red {
  background: #e74c3c;
}

.blue {
  background: #3498db;
}

.green {
  background: #2ecc71;
}

.yellow {
  background: #f1c40f;
}

/* Zahlen */
.number {
  font-weight: 900;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.45);
}

.center {
  font-size: 2.4rem;
}

.corner {
  position: absolute;
  font-size: 0.85rem;
}

.top-left {
  top: 6px;
  left: 8px;
}
.top-right {
  top: 6px;
  right: 8px;
}
.bottom-left {
  bottom: 6px;
  left: 8px;
}
.bottom-right {
  bottom: 6px;
  right: 8px;
  transform: rotate(180deg);
}

/* Empty */
.card.empty {
  background: rgba(255, 255, 255, 0.9);
  color: #666;
  border: var(--card-border, 3px) solid rgba(255, 255, 255, 0.9);
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.25);
  cursor: default;
}

.symbol {
  font-weight: 900;
  line-height: 1;
}

.symbol.dash {
  font-size: 2.2rem;
  color: #666;
}

/* Placeholder */
.card.placeholder {
  background: rgba(0, 0, 0, 0.05);
  border: var(--card-border, 3px) dashed #27ae60;
  box-shadow: none;
  cursor: pointer;
}

.symbol.plus {
  font-size: 2.6rem;
  color: #27ae60;
}

/* Ligretto Stack */
.card.ligretto {
  box-shadow:
    4px 4px 0 rgba(255, 255, 255, 0.25),
    8px 8px 0 rgba(0, 0, 0, 0.2),
    0 12px 26px rgba(0, 0, 0, 0.45);
}
</style>
