<script setup>
import TypeChip from './TypeChip.vue'
import { typeColor } from '../typeColors'
defineProps({ label: String, types: Array, current: Object })
defineEmits(['choose'])
</script>
<template>
  <label class="dial" :style="{ '--ink': typeColor(current.id) }">
    {{ label }}
    <span class="face" aria-hidden="true">
      <svg class="bezel" viewBox="-60 -60 120 120" fill="none" stroke="currentColor">
        <circle r="53" stroke-width="1.2"/>
        <circle r="48" stroke-width="4" stroke-dasharray="1.2 5.083"/>
        <path d="M0 -43 37 -21.5 37 21.5 0 43 -37 21.5 -37 -21.5Z" opacity=".7"/>
        <path v-for="i in 4" :key="i" :transform="'rotate('+90*i+')'" d="M0-59 4-53 0-47 -4-53Z" fill="#ffe694"/>
      </svg>
      <TypeChip :key="current.id" :type="current" icon-only/>
    </span>
    <strong>{{ current.name }} <svg width="11" height="7" viewBox="0 0 11 7"><path d="m1 1 4.5 4.5L10 1" fill="none" stroke="currentColor" stroke-width="1.7"/></svg></strong>
    <select :aria-label="label" :value="current.id" @change="$emit('choose',Number($event.target.value))">
      <option v-for="t in types" :key="t.id" :value="t.id">{{ t.name }}</option>
    </select>
  </label>
</template>
<style scoped>
.dial { display:grid; justify-items:center; align-items:center; position:relative; gap:3px; font-weight:600; font-size:14px; color:#4b5279; }
.face { position:relative; display:grid; place-items:center; width:100%; max-width:134px; aspect-ratio:1; border-radius:50%; background:radial-gradient(closest-side,#fff 36%,color-mix(in srgb,var(--ink) 22%,white) 75%,#fffaf1 87%,transparent 89%); }
.bezel { width:100%; height:100%; position:absolute; color:#bc873a; filter:drop-shadow(0 1px white); }
.face :deep(.type-chip) { width:55%; height:55%; border-radius:50%; padding:0; background:linear-gradient(140deg,white,color-mix(in srgb,var(--ink) 22%,white)); box-shadow:inset 0 0 0 2px white,0 3px 8px color-mix(in srgb,var(--ink) 38%,transparent); }
.face :deep(.type-chip svg) { width:63%; height:63%; filter:drop-shadow(0 2px 0 white); }
strong { display:flex; align-items:center; justify-content:center; gap:8px; color:#32396c; border:1px solid #c9cbe5; background:#fffdf9; font-size:16px; padding:3px 10px; min-width:76%; border-radius:20px; }
select { position:absolute; inset:0; width:100%; height:100%; opacity:0; cursor:pointer; }
.dial:has(:focus-visible) strong { outline:3px solid var(--accent); outline-offset:3px; }
.dial:hover strong { border-color:#af7826; background:#fff5d6; }
.wind .face :deep(.type-chip) { animation:reveal .36s ease-out; }
@keyframes reveal { from { opacity:.22; transform:scale(.72) rotate(-24deg); } }
@media(max-width:480px){ .dial { font-size:12px; } strong { font-size:14px; padding:4px 7px; gap:4px; } }
</style>
