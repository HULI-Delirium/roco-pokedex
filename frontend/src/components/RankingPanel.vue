<script setup>
import { computed, inject, ref, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getRankings, getTypes } from '../api'
import { use_query, stats } from '../analysis'
import CompareButton from './CompareButton.vue'
import Portrait from './Portrait.vue'
import TypeChip from './TypeChip.vue'
import LabPager from './LabPager.vue'
import GuideIcon from './GuideIcon.vue'

const route = useRoute()
const demo = inject('demo')
const router = useRouter()
const metrics = [['stat_total', '总和'], ...stats]
const panel = ref(null)
const params = computed(() => ({
  metric: route.query.metric || 'stat_total',
  leader_scope: route.query.scope || 'normal',
  type_id: route.query.type || undefined,
  page: Number(route.query.page || 1),
  size: 24,
}))
const { data: types, error: typeError, retry: retry_types } = use_query(() => true, getTypes)
const { data, loading, error, retry } = use_query(params, getRankings, true)
async function change(values) {
  await router.replace({query:{...route.query,page:undefined,...values}})
  await nextTick()
  if ('page' in values) panel.value.scrollIntoView({block:'start'})
}
</script>
<template>
  <section ref="panel" class="panel rankings">
    <div class="lab-tools">
      <h2><GuideIcon name="stats"/> 种族值排行</h2>
      <label>榜单
        <select aria-label="榜单范围" :value="params.leader_scope" @change="change({scope:$event.target.value})">
          <option value="normal">非首领</option><option value="leader">首领</option><option value="all">合并榜</option>
        </select>
      </label>
      <label>属性
        <select aria-label="榜单属性" :value="params.type_id || ''" @change="change({type:$event.target.value||undefined})">
          <option value="">全部属性</option>
          <option v-for="t in types" :key="t.id" :value="t.id">{{ t.name }}</option>
        </select>
      </label>
      <button v-if="demo" class="example" @click="change({type:4,scope:'all',metric:'stat_total'})">答辩示例 · 水系合并榜（总和）</button>
    </div>
    <div class="metric">
      <button v-for="[key,label] in metrics" :key="key" :aria-pressed="params.metric===key" @click="change({metric:key})">{{ label }}</button>
    </div>
    <div v-if="error || typeError" class="state error">{{ error || typeError }} <button @click="typeError ? retry_types() : retry()">重试</button></div>
    <p v-else-if="loading && !data" class="muted" role="status">正在统计…</p>
    <template v-if="data">
      <div class="summary" aria-live="polite">
        <span>参与 <b>{{ data.total }}</b></span><span>平均 <b>{{ data.average ?? '—' }}</b></span>
        <span>最高 <b>{{ data.highest ?? '—' }}</b></span><span>最低 <b>{{ data.lowest ?? '—' }}</b></span>
      </div>
      <p class="muted">同分并列，下一名连续编号。色条以当前榜单最高值为满格。全零记录不计入，双属性同时参与两个属性榜。</p>
      <TransitionGroup name="rank" tag="ol" class="ranking-list">
        <li v-for="s in data.items" :key="s.id" :data-rank="s.ranking">
          <b class="place" :aria-label="'第'+s.ranking+'名'">
            <svg v-if="s.ranking<=3" viewBox="0 0 52 54" aria-hidden="true">
              <path d="M12 26 6 51l10-5 6 7 4-20 5 20 6-7 9 5-7-25" fill="var(--ribbon)"/>
              <path d="m15 35-3 10m24-10 4 10" fill="none" stroke="white" stroke-width="2" opacity=".75"/>
              <circle cx="26" cy="23" r="20" fill="var(--enamel)" stroke="var(--edge)" stroke-width="2"/>
              <circle cx="26" cy="23" r="16.8" fill="none" stroke="#fff" stroke-width="1.8"/>
              <path d="M26 0l2.4 5.5L34 8l-5.6 2-2.4 5-2.4-5L18 8l5.6-2.5Z" stroke="var(--edge)" fill="#fff9dd"/>
              <path d="m1 20 3-2 3 2-3 4zm44 0 3-2 3 2-3 4z" fill="var(--edge)"/>
            </svg>{{ s.ranking }}</b>
          <RouterLink :to="'/sprites/'+s.id"><Portrait :slug="s.name" :name="s.display_name" :size="48"/>{{ s.display_name }}</RouterLink>
          <span class="type-row"><TypeChip v-for="t in s.types" :type="t" :key="t.id"/></span>
          <div class="score">
            <span class="track" aria-hidden="true"><i :style="{transform:'scaleX('+(data.highest ? s.score/data.highest : 0)+')'}"/></span>
            <strong>{{ s.score }}</strong>
          </div>
          <CompareButton :id="s.id"/>
        </li>
      </TransitionGroup>
      <p v-if="!data.items.length" class="state">此页暂无精灵</p>
      <LabPager v-bind="{page:data.page,total:data.total,size:data.size}" @page="change({page:$event})"/>
    </template>
  </section>
</template>
<style scoped>
.rankings { scroll-margin-top: 90px; }
.metric, .summary { display:flex; flex-wrap:wrap; gap:8px; margin: 16px 0; }
.metric button, .example { font-size:14px; border-radius:15px; background:#f3f3ff; color:#4c5085; padding:6px 16px; }
.example { background:#fff0ce; color:#794907; border:1px solid #eed39c; }
.metric button[aria-pressed=true] { background:#565794; color:white; }
.summary { background: linear-gradient(110deg,#ecf5ff,#f4f1ff,#fff4d9); border-radius: 16px; padding:14px; justify-content:space-around; }
.summary b { font-size:19px; color:#474b86; margin-left:8px; }
.muted { font-size:13px; }
.ranking-list { list-style:none; padding:0; }
li { display:grid; grid-template-columns: 52px minmax(0, 1fr) 16% 23% 22%; align-items:center; gap:10px; padding:7px 0; border-bottom:1px dashed var(--line); }
li a { display:flex; align-items:center; gap:12px; font-weight:bold; }
li .compare-actions { justify-content:flex-end; }
.score { display:flex; align-items:center; gap:10px; padding-right:8px; }
.score strong { font-size:18px; color:#41467e; min-width:3ch; text-align:right; }
.track { flex:1; height:8px; border-radius:8px; background:#eaeaf5; overflow:hidden; }
.track i { display:block; height:100%; background:linear-gradient(90deg,#99ccef,var(--edge,#888ac9)); border-radius:8px; transform-origin:left; }
.wind .track i { transition:transform .4s ease; animation:rise .5s ease-out; }
@keyframes rise { from { transform:scaleX(0); } }
li[data-rank="1"] { --ribbon:#bf5a3d; --edge:#d89925; --enamel:#ffe29b; --number:#753c03; }
li[data-rank="2"] { --ribbon:#4e78ae; --edge:#8298b8; --enamel:#dbe8fa; --number:#334a6a; }
li[data-rank="3"] { --ribbon:#77599c; --edge:#c67343; --enamel:#ffdab9; --number:#782e0c; }
li:is([data-rank="1"],[data-rank="2"],[data-rank="3"]) {
  background:linear-gradient(100deg,color-mix(in srgb,var(--enamel) 36%,transparent),transparent 52%);
  border-radius:14px;
}
li:hover { background-color:#f1f6fd; }
.place { position:relative; isolation:isolate; display:grid; place-items:center; height:48px; padding-bottom:3px; color:var(--number,var(--muted)); font-size:16px; }
.place svg { position:absolute; z-index:-1; width:46px; filter:drop-shadow(0 2px 1px #784d1826); }
.wind .place svg { animation:stamp .3s backwards; }
.wind .rank-move { transition: transform .32s ease; }
@media(max-width:720px){
  li { grid-template-columns: 36px minmax(0,1fr) auto; gap:5px; }
  .type-row { grid-column:2; }
  .place { font-size:14px; padding-bottom:2px; }
  .place svg { width:36px; }
  .score { grid-column:3; grid-row:1; display:flex; flex-direction:column-reverse; gap:3px; padding:0; }
  .score strong { text-align:center; }
  .track { flex:none; width:62px; height:5px; }
  .ranking-list .compare-actions { justify-content:center; }
  .summary { display:grid; grid-template-columns:1fr 1fr; gap:10px; padding:12px; font-size:13px; }
  .summary b { margin-left:4px; font-size:16px; }
  .compare-actions { grid-column:3; max-width:100px; }
  .metric button { padding:5px 9px; }
  li a { gap:4px; font-size:14px; }
}
@media(max-width:480px) {
  li { grid-template-columns:36px minmax(0,1fr) 56px; row-gap:8px; }
  li a :deep(.portrait) { max-width:36px; max-height:36px; }
  .track { width:50px; }
  .ranking-list .compare-actions, .type-row { grid-row:2; grid-column:2/4; }
  .ranking-list .compare-actions { justify-self:end; }
  .type-row { padding-right:96px; }
  .metric { display:grid; grid-template-columns:repeat(4,1fr); }
  .metric button { padding:7px 3px; }
}
</style>
