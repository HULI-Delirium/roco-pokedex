<script setup>
import { computed } from 'vue'
import { inks, stats } from '../analysis'
const props = defineProps({ items: Array, scale: Number, hidden: { type: Array, default: () => [] } })
const steps = computed(() => props.scale / 50)
function point(i, r) {
  return [Math.sin(i * Math.PI / 3) * r, -Math.cos(i * Math.PI / 3) * r]
}
function polygon(row, radius) {
  return stats.map(([key], i) => point(i, row ? 130 * row.stats[key] / props.scale : radius).join(',')).join(' ')
}
</script>

<template>
  <svg class="radar" viewBox="-190 -168 380 336" role="img" :aria-label="'六维种族值雷达图，各轴 0 至 ' + scale">
    <circle r="133" fill="#f8f8ff" />
    <circle r="137" stroke="#d8bb77" fill="none" stroke-dasharray="1 6" stroke-width="3"/>
    <polygon v-for="step in steps" :key="step" :points="polygon(null, step / steps * 130)"
      stroke="#c8cee6" :fill="step % 2 ? '#d1daf622' : 'none'"/>
    <g v-for="([key, label], i) in stats" :key="key">
      <line x1="0" y1="0" :x2="point(i,130)[0]" :y2="point(i,130)[1]" stroke="#acbadb" :style="{ '--delay': i * 34 + 'ms' }"/>
      <text :x="point(i,155)[0]" :y="point(i,155)[1]" dy=".35em">{{ label }}</text>
    </g>
    <text v-for="step in steps" :key="'t'+step" x="-5" :y="5-step/steps*130" class="tick">{{ step*50 }}</text>
    <g v-for="(row, i) in items" :key="row.id" :color="inks[i]">
      <g v-if="row.stat_total && !hidden.includes(row.id)" class="trace" :style="{ '--delay': i * 85 + 'ms' }">
        <polygon :points="polygon(row)" fill="currentColor" fill-opacity=".12" stroke="currentColor"
          :stroke-dasharray="['none','7 3','2 4'][i]" stroke-width="3" stroke-linejoin="round"/>
        <circle v-for="([key], j) in stats" :key="key" :cx="point(j,130*row.stats[key]/scale)[0]"
          :cy="point(j,130*row.stats[key]/scale)[1]" r="3.3" stroke="white" fill="currentColor">
          <title>{{ row.display_name }} · {{ stats[j][1] }} {{ row.stats[key] }}</title>
        </circle>
      </g>
    </g>
  </svg>
</template>

<style scoped>
.radar { display: block; width: 100%; max-width: 430px; margin: auto; }
text { text-anchor: middle; font-size: 16px; fill: #3f5380; font-weight: 700; }
.tick { text-anchor: end; fill: #65729c; font-size: 12px; font-weight: 500; }
.wind .trace { animation: bloom .45s cubic-bezier(.18,.72,.3,1) var(--delay) backwards; }
.wind line { animation: light .24s ease-out var(--delay) backwards; }
@keyframes bloom { from { transform: scale(.04); opacity: 0; } }
@keyframes light { from { stroke: #ecae39; stroke-width: 3; } }
</style>
