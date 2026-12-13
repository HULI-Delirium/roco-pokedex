<script setup>
defineEmits(['finish'])
</script>

<template>
  <div class="prologue" aria-hidden="true" @animationend.self="$emit('finish')">
    <div class="mist left"></div>
    <div class="mist right"></div>
    <svg class="comet" viewBox="0 0 1000 170" preserveAspectRatio="none" fill="none">
      <path pathLength="1" d="M-5 155Q160 -13 425 74T1008 12" />
      <path pathLength="1" d="M-5 164Q160 0 425 79T1008 12" />
    </svg>
    <svg class="seal" viewBox="-82 -82 164 164" fill="none" stroke="#fff1a5">
      <circle r="67" stroke-dasharray="1 4" stroke-width="5" />
      <circle r="63" stroke-width="2" />
      <path d="M0-58 50-29V29L0 58-50 29V-29Z M0 58 50-29H-50ZM0-58 50 29H-50Z" />
      <path fill="#2873b9" stroke-width="2" d="M0 22Q-12 12-30 15L-32-13Q-17-17 0-7Q17-17 32-13L30 15Q12 12 0 22Z"/>
      <path stroke-width="2" d="M0 0V20M-25-6Q-16-7-7-2M25-6Q16-7 7-2M-25 2Q-16 1-7 6M25 2Q16 1 7 6"/>
      <path fill="#ffcf58" d="M0-33Q2-18 14-17Q2-14 0 0Q-2-14-14-17Q-2-18 0-33Z" />
    </svg>
    <div class="burst">
      <span v-for="i in 18" :key="i" :style="{ '--angle': (i * 20) + 'deg' }" />
    </div>
  </div>
</template>

<style scoped>
.prologue {
  pointer-events: none; position: fixed; z-index: 9; inset: 72px 0 auto;
  overflow: hidden; height: clamp(210px, 22vw, 310px);
  animation: entrance 2s linear both;
}
.mist {
  position: absolute; inset: 0; --travel: -52%;
  background: radial-gradient(ellipse at 15% 49%, #fffacf99, transparent 58%);
  animation: part .62s ease-out both;
}
.right { --travel: 52%; background: radial-gradient(ellipse at 85% 40%, #ffffffba, transparent 58%); }
.comet { width: 100%; height: 86%; filter: drop-shadow(0 0 6px #f69d0c); }
.comet path {
  stroke: #fffcba; stroke-width: 3px; stroke-linecap: round; stroke-dasharray: .32 1.4;
  animation: cross-sky .78s .3s ease-in-out both;
}
.comet path + path { stroke: white; stroke-width: 1.2px; animation-delay: .37s; }
.seal, .burst {
  position: absolute; inset: 0; margin: auto; height: 61%; aspect-ratio: 1;
  filter: drop-shadow(0 0 5px #ca7020);
}
.world:has(.landscape) .seal, .world:has(.landscape) .burst {
  top: 3%; bottom: auto; height: 37%;
}
.seal {
  border-radius: 50%; background: radial-gradient(#3f4e98dc, #7369b5a6 44%, transparent 61%);
  animation: kindle .92s .81s ease-out both;
}
.burst span {
  position: absolute; top: 50%; left: 50%; height: 12px; width: 12px;
  background: #fff4a3; clip-path: polygon(50% 0,62% 38%,100% 50%,62% 62%,50% 100%,38% 62%,0 50%,38% 38%);
  animation: scatter .6s 1.4s ease-out both;
}
.burst span:nth-child(odd) { --distance: 108px; background: white; }
@keyframes entrance { 0%, 92% { opacity: 1; } 100% { opacity: 0; } }
@keyframes part { to { opacity: 0; transform: translateX(var(--travel)); } }
@keyframes cross-sky {
  from { stroke-dashoffset: .33; opacity: 0; }
  24%, 70% { opacity: 1; }
  to { stroke-dashoffset: -1; opacity: 0; }
}
@keyframes kindle {
  from { opacity: 0; transform: scale(.5) rotate(-25deg); }
  38%, 65% { opacity: 1; transform: none; }
  to { opacity: 0; transform: scale(1.18); }
}
@keyframes scatter {
  from { opacity: 0; transform: rotate(var(--angle)) translateY(32px) scale(.4); }
  30% { opacity: 1; }
  to { opacity: 0; transform: rotate(var(--angle)) translateY(var(--distance, 175px)) scale(.7); }
}
@media (max-width: 740px) { .prologue { top: 60px; } }
</style>
