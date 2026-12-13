<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { compareSprites } from '../api'
import { stats, inks, starters, comparison, select_ids, use_query } from '../analysis'
import StatRadar from './StatRadar.vue'
import SpritePicker from './SpritePicker.vue'
import Portrait from './Portrait.vue'
import TypeChip from './TypeChip.vue'
import GuideIcon from './GuideIcon.vue'
import { habitat } from '../habitats'

const route = useRoute()
const router = useRouter()
const hidden = ref([])
const replacing = ref(-1)
const picker = ref(null)
const ids = computed(() => route.query.ids === 'empty' ? [] :
  String(route.query.ids || (comparison.value.length ? comparison.value : starters).join(',')).split(',').map(Number))
const { data, loading, error } = use_query(ids, list => list.length ? compareSprites(list) : { items: [], scale: 300 })
const fields = [...stats, ['total','总和']]
function update(list) {
  replacing.value = -1
  hidden.value = []
  router.replace({ query: { ...route.query, ids: list.join(',') || 'empty' } })
}
watch(data, value => {
  if (!value) return
  if (route.query.ids) select_ids(value.items.map(s => s.id))
  else if (comparison.value.length) update(comparison.value)
})
function choose(s) {
  const next = ids.value.slice()
  const index = replacing.value >= 0 ? replacing.value : Math.min(next.length,2)
  next[index] = s.id
  update(next)
}
function toggle(id) {
  hidden.value = hidden.value.includes(id) ? hidden.value.filter(i => i !== id) : [...hidden.value,id]
}
</script>
<template>
  <section class="panel compare-panel">
    <div class="compare-head">
      <h2><GuideIcon name="radar"/> 六维种族值</h2>
      <SpritePicker ref="picker" :exclude="ids" @pick="choose"
        :placeholder="replacing >= 0 ? '替换第 ' + (replacing+1) + ' 只精灵' : ids.length===3 ? '搜索精灵，替换第三只' : '搜索并加入对比，最多三只'"/>
      <button @click="update(starters)">初始伙伴</button>
      <button @click="update([])">清空</button>
    </div>
    <div v-if="error || loading || !data?.items.length" class="state" role="status">{{ error || (loading ? '读取档案中…' : '搜索精灵加入对比，或选择初始伙伴。') }}</div>
    <template v-else>
      <div class="lineup">
        <article v-for="(s,i) in data.items" :key="s.id" :style="{ '--ink': inks[i] }">
          <RouterLink class="specimen" :to="'/sprites/'+s.id">
            <div class="card-art" :data-habitat="habitat(s.types[0].id)">
              <Portrait :slug="s.name" :name="s.display_name" :size="92"/>
            </div>
            <div>
              <strong>{{ s.display_name }}</strong>
              <div class="type-row"><TypeChip v-for="t in s.types" :key="t.id" :type="t"/></div>
              <small>{{ s.ranking ? '合并榜第 ' + s.ranking + ' 名' : '种族值暂缺' }} · #{{ s.id }}</small>
            </div>
          </RouterLink>
          <div class="actions">
            <button :disabled="!i" @click="update([s.id,...ids.filter(id => id!==s.id)])">{{ i ? '设为基准' : '当前基准' }}</button>
            <button @click="replacing=i; picker.focus()">替换</button>
            <button @click="update(ids.filter(id => id!==s.id))">移除</button>
          </div>
        </article>
      </div>
      <div class="report">
        <div>
          <StatRadar :items="data.items" :scale="data.scale" :hidden="hidden"/>
          <div class="legend">
            <button v-for="(s,i) in data.items" :key="s.id" :style="{ color: inks[i] }" :aria-pressed="!hidden.includes(s.id)"
              :disabled="!s.stat_total" @click="toggle(s.id)">
              <i :style="{ borderStyle: ['solid','dashed','dotted'][i] }"/>{{ s.display_name }}
            </button>
          </div>
        </div>
        <div class="values">
          <p class="muted">统一尺度 0–{{ data.scale }} · 括号内为相对第一只的差值</p>
          <p v-if="data.scale>300">单项超过 300，已统一扩展刻度。</p>
          <div class="table-wrap" tabindex="0">
            <table>
              <thead><tr><th>能力</th><th v-for="(s,i) in data.items" :key="s.id" :style="{ color: inks[i] }">{{ s.display_name }}</th></tr></thead>
              <tbody><tr v-for="[key,label] in fields" :key="key">
                <th>{{ label }}</th>
                <td v-for="(s,i) in data.items" :key="s.id">
                  {{ s.stat_total ? s.stats[key] : '暂缺' }}
                  <small v-if="i && s.delta" :class="s.delta[key]>0?'up':s.delta[key]<0?'down':''">({{ s.delta[key]>0?'+':'' }}{{ s.delta[key] }})</small>
                </td>
              </tr></tbody>
            </table>
          </div>
        </div>
      </div>
    </template>
  </section>
</template>
<style scoped>
.compare-head, .actions, .legend, h2 { display:flex; align-items:center; flex-wrap:wrap; gap:12px; }
.compare-head { margin-bottom: 16px; }
h2 { color:#40447d; margin:0 auto 0 0; }
button { color: #50558d; font-size: 14px; }
button:enabled:hover { text-decoration: underline; }
.lineup { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,260px),1fr)); gap:14px; }
article { border-radius: 18px; border:1px solid #e4e3f1; border-top:3px solid var(--ink); background:linear-gradient(130deg,#f4f5ff,#fffdf5); }
.specimen { display:flex; align-items:center; gap:10px; padding:6px 12px; color:var(--ink); }
.card-art { width: 39%; max-width: 139px; min-height:0; height:100px; flex:none; }
.type-row { display:flex; margin:4px 0; }
.specimen strong { font-size:17px; }
small { color: var(--muted); font-size:12px; }
.actions { justify-content: space-evenly; border-top:1px dashed #dedffa; padding:7px; }
.actions button:disabled { font-weight:bold; color:var(--ink); }
.report { display:grid; grid-template-columns: 39% minmax(0,1fr); gap:18px; align-items:center; padding-top:22px; }
.legend { justify-content:center; }
.legend button[aria-pressed=false] { opacity:.6; text-decoration:line-through; }
.legend i { border-width: 3px 0 0; width:20px; }
.values { min-width:0; }
.values p { font-size:14px; margin-bottom:10px; }
th, td { text-align:center; min-width: 94px; padding:9px; }
th:first-child { min-width:60px; }
tbody tr:last-child { font-weight:bold; background:#fff6df; }
.up { color:var(--ok); }
.down { color:var(--warn); }
@media(max-width:850px) {
  .report { grid-template-columns:minmax(0,1fr); }
  .compare-head { gap:8px; }
  .lineup { gap:8px; }
  .card-art { height:100px; }
}
</style>
