<template>
  <div class="card-back" v-bind="$attrs">
    <div class="badge">LIGRETTO</div>
  </div>
</template>

<script setup>
defineOptions({ inheritAttrs: false });
</script>

<style scoped>
.card-back {
  width: var(--card-width, 75px);
  height: var(--card-height, 110px);
  border-radius: var(--card-radius, 12px);
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  box-sizing: border-box;

  background:
    radial-gradient(circle at 25% 20%, rgba(255, 255, 255, 0.18), transparent 45%),
    radial-gradient(circle at 70% 75%, rgba(255, 255, 255, 0.1), transparent 50%),
    linear-gradient(135deg, #0b4aa2, #0a2f6d);
  color: #c62828;

  border: var(--card-border, 3px) solid white;

  box-shadow:
    0 8px 18px rgba(0, 0, 0, 0.35),
    0 2px 6px rgba(0, 0, 0, 0.25);

  user-select: none;
}

.card-back::before {
  content: "";
  position: absolute;
  inset: calc(var(--card-border, 3px) * 2);
  border-radius: calc(var(--card-radius, 12px) - 4px);
  border: 2px solid rgba(255, 255, 255, 0.85);
  background: repeating-linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.08) 0,
    rgba(255, 255, 255, 0.08) 6px,
    rgba(0, 0, 0, 0.06) 6px,
    rgba(0, 0, 0, 0.06) 12px
  );
  pointer-events: none;
}

.badge {
  position: relative;
  z-index: 1;
  padding: 6px 10px;
  border-radius: 9px;
  background: #f5d046;
  border: 2px solid #c62828;
  font-weight: 900;
  letter-spacing: 0.08em;
  font-size: 0.7rem;
  color: #c62828;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.7),
    0 2px 4px rgba(0, 0, 0, 0.25);
}
</style>
