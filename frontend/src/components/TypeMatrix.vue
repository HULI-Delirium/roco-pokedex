<script setup>
import { computed, ref, watchPostEffect } from 'vue'
import { labels, symbols } from '../relations'
import TypeChip from './TypeChip.vue'

const props = defineProps({ types:Array, cells:Array, attack:Number, defense:Number, qualitative:Boolean })
defineEmits(['select'])
const mode = ref(matchMedia('(max-width: 680px)').matches ? 'row' : 'all')
const lookup = computed(() => new Map(props.cells.map(c => [c.attack_type_id*100+c.defense_type_id,c])))
const rows = computed(() => props.types.filter(t => mode.value !== 'row' || t.id === props.attack))
const columns = computed(() => props.types.filter(t => mode.value !== 'column' || t.id === props.defense))
function describe(a,d) {
  const cell = lookup.value.get(a.id*100+d.id)
  const kind = props.qualitative ? cell.relation : cell.multiplier>1?'weak':cell.multiplier<1?'resist':'neutral'
  const result = labels[kind] + (props.qualitative ? '' : ' ×'+cell.multiplier)
  return { a, d, kind, title:a.name+' → '+d.name+' · '+result,
    mark: symbols[kind] + (props.qualitative ? '' : ' '+cell.multiplier) }
}
const grid = computed(() => rows.value.map(a => columns.value.map(d => describe(a,d))))
const selected = computed(() => describe(props.types.find(t=>t.id===props.attack),props.types.find(t=>t.id===props.defense)))
// 只移动表格自身的滚动区，避免跳过星盘或被固定行列挡住。
const scroller = ref(null)
watchPostEffect(() => {
  const box = scroller.value
  if (!box || !selected.value || !mode.value) return
  const cell = box.querySelector('button[aria-pressed=true]')
  if (!cell) return
  const frame = box.getBoundingClientRect()
  const rect = cell.getBoundingClientRect()
  const header = box.querySelector('thead th').getBoundingClientRect()
  if (rect.left < header.right) box.scrollLeft += rect.left - header.right - 2
  else if (rect.right > frame.right) box.scrollLeft += rect.right - frame.right + 4
  if (rect.top < header.bottom) box.scrollTop += rect.top - header.bottom - 2
  else if (rect.bottom > frame.bottom) box.scrollTop += rect.bottom - frame.bottom + 4
})
function navigate(event,i,j) {
  const delta = { ArrowDown:[1,0], ArrowUp:[-1,0], ArrowLeft:[0,-1], ArrowRight:[0,1] }[event.key]
  if (!delta) return
  event.preventDefault()
  const body = event.target.closest('tbody')
  body.rows[i+delta[0]]?.cells[j+1+delta[1]]?.querySelector('button')?.focus()
}
</script>
<template>
  <section class="panel" :class="qualitative?'snapshot-table':'matrix'">
    <div class="lab-tools">
      <h2>{{ qualitative?'课设快照 · 单属性关系表':'属性克制矩阵' }}</h2>
      <select aria-label="矩阵范围" v-model="mode">
        <option value="all">完整矩阵</option><option value="row">只看选中攻击</option><option value="column">只看选中防守</option>
      </select>
    </div>
    <p class="muted">行攻列守 · 选择格子切换属性，方向键可移动焦点。<span>▲ 克制　▼ 抵抗　· 中性</span></p>
    <div class="matrix-scroll" ref="scroller">
      <table aria-label="攻击技能属性与防守属性">
        <thead><tr><th>攻 ╲ 守</th><th v-for="t in columns" :key="t.id" scope="col" :class="{cross:t.id===defense}"><TypeChip :type="t"/></th></tr></thead>
        <tbody><tr v-for="(row,i) in grid" :key="rows[i].id">
          <th scope="row" :class="{cross:rows[i].id===attack}"><TypeChip :type="rows[i]"/></th>
          <td v-for="({a,d,kind,title,mark},j) in row" :key="d.id" :class="{cross:a.id===attack || d.id===defense}">
            <button type="button" :data-kind="kind" :aria-pressed="a.id===attack && d.id===defense"
              :tabindex="a.id===attack && d.id===defense ? 0 : -1" :title="title" :aria-label="title"
              @keydown="navigate($event,i,j)" @click="$emit('select',a.id,d.id)">{{ mark }}</button>
          </td>
        </tr></tbody>
      </table>
    </div>
    <p aria-live="polite">{{ selected.title }}（单属性）</p>
  </section>
</template>
<style scoped>
.snapshot-table, .matrix { margin:18px 0; }
.matrix-scroll { max-height:65vh; overflow:auto; margin:14px 0; }
table { border-collapse:separate; border-spacing:2px; }
th,td { text-align:center; padding:0; background:#fffefa; border-radius:6px; border:none; }
th { position:sticky; z-index:1; background:#f1f5fd; padding:5px 0; min-width:53px; }
th:first-child { left:0; min-width:70px; }
thead th { top:0; }
thead th:first-child { z-index:2; }
th :deep(.type-chip) { font-size:12px; padding:3px; }
th :deep(svg) { width:15px; height:15px; }
td button { width:100%; min-height:32px; padding:0; font-size:13px; color:#617693; background:#f5f7fb; border-radius:6px; }
td button[data-kind=weak] { color:#98391d; background:#ffecdd; }
td button[data-kind=resist] { color:#116451; background:#dff4ec; }
.cross { background:#ffe99d; }
.cross button { box-shadow: inset 0 0 0 1px #deab31; }
td button:is(:hover,[aria-pressed=true]) { box-shadow: inset 0 0 0 2px #df8e06,0 0 6px #ffc445; color:#714006; background:#fff0a7; }
.muted { margin-top:8px; font-size:14px; }
.snapshot-table td button { font-size:16px; font-weight:700; }
.muted span { white-space:nowrap; display:inline-block; }
td button { scroll-margin:52px 0 0 76px; }
td button:focus-visible { outline-offset:-3px; }
@media(max-width:680px){ td button { min-height:40px; } }
</style>
