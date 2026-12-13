<script setup>
import { computed, inject, defineAsyncComponent } from 'vue'
import { useRoute } from 'vue-router'
import RankingPanel from '../components/RankingPanel.vue'
import ComparePanel from '../components/ComparePanel.vue'
import { comparison, use_query } from '../analysis'
import { listSprites } from '../api'
import { habitat } from '../habitats'
import GuideIcon from '../components/GuideIcon.vue'
import SceneBreeze from '../components/SceneBreeze.vue'
import Portrait from '../components/Portrait.vue'
import TypeChip from '../components/TypeChip.vue'

const MatchupPanel = defineAsyncComponent(() => import('../components/MatchupPanel.vue'))
const topics = [
  { key: 'compare', title: '精灵对比', icon: 'radar', heading: '初始伙伴',
    note: '从三位初始伙伴出发，打开档案查看各自的六项种族值。', filter: {} },
  { key: 'rankings', title: '种族值排行', icon: 'stats', heading: '同分的两种形态',
    note: '水系合并榜按总和排序时，两种加油蟹并列第一，下一名为第二。点击卡片可核对形态与数值。', filter: { keyword: '加油蟹' } },
  { key: 'matchups', title: '属性克制', icon: 'matrix', heading: '光与地的双属性',
    note: '打开下方任一档案，分别查看光系和地系的防守关系。星盘上的当前选择不会改变这些示例。', filter: { attr1: 5, attr2: 6 } },
]
const route = useRoute()
const demo = inject('demo')
const topic = computed(() => topics.find(t => t.key === route.query.tab) || topics[0])
function tab_link(tab) {
  const query = { ...route.query, tab }
  if (tab === 'compare' && comparison.value.length) query.ids = comparison.value.join(',')
  return { path: '/research', query }
}
// 示例与用户的筛选无关，只有主动演示时才请求。
const { data: samples, loading, error, retry } = use_query(
  () => demo.value && topic.value.key !== 'compare' ? topic.value.filter : null,
  filter => listSprites({ ...filter, size: 3 }),
)
</script>

<template>
  <main class="page research">
    <header class="observatory">
      <div class="terrace">
        <SceneBreeze scene="observatory">
          <svg class="instrument" viewBox="-100 -100 200 200" fill="none" stroke="#fff3ac">
            <circle r="86" stroke-dasharray="2 7" stroke-width="7"/>
            <path stroke-width="2" d="M0 -83 72 -41.5 72 41.5 0 83 -72 41.5 -72 -41.5Z"/>
            <ellipse rx="29" ry="75" transform="rotate(30)"/>
            <circle cy="-83" r="7" fill="#fffceb"/>
          </svg>
          <svg class="constellation" viewBox="0 0 300 90" stroke="#ffefa7" fill="white">
            <path d="M8 52 61 26 109 64 154 35 207 49 264 13 290 30" fill="none" pathLength="1" />
            <circle cx="8" cy="52" r="3"/><circle cx="61" cy="26" r="5"/><circle cx="109" cy="64" r="3"/>
            <circle cx="154" cy="35" r="4"/><circle cx="207" cy="49" r="3"/>
            <circle cx="264" cy="13" r="5"/><circle cx="290" cy="30" r="3"/>
          </svg>
          <span class="meteor" />
        </SceneBreeze>
      </div>
      <div class="heading">
        <p><GuideIcon name="star" />学院观星台</p>
        <h1>精灵研究室</h1>
      </div>
    </header>

    <nav class="subjects" aria-label="研究主题">
      <RouterLink v-for="t in topics" :key="t.key" :to="tab_link(t.key)"
        :class="{ selected: topic === t }" :aria-current="topic === t ? 'page' : undefined">
        <GuideIcon :name="t.icon" />{{ t.title }}
      </RouterLink>
    </nav>
    <ComparePanel v-if="topic.key==='compare'" />
    <MatchupPanel v-if="topic.key==='matchups'"/>
    <RankingPanel v-if="topic.key==='rankings'"/>
    <section v-if="demo && topic.key!=='compare'" class="panel notes">
      <h2><GuideIcon name="book" />{{ topic.heading }}<small>答辩示例</small></h2>
      <p class="muted">{{ topic.note }}</p>
      <div v-if="loading" class="state" role="status">正在翻阅图鉴…</div>
      <div v-else-if="error" class="state error" role="alert">{{ error }} <button @click="retry">重试</button></div>
      <p v-else-if="!samples?.items.length" class="state">暂时没有可见的观测样本</p>
      <div v-else class="specimens">
        <RouterLink v-for="s in samples.items" :key="s.id" class="specimen" :to="'/sprites/' + s.id">
          <div class="card-art" :data-habitat="habitat(s.attr1.id)">
            <Portrait :slug="s.name" :name="s.display_name" :size="106" />
          </div>
          <div>
            <h3>{{ s.display_name }}</h3>
            <div class="type-row"><TypeChip :type="s.attr1" /><TypeChip v-if="s.attr2" :type="s.attr2" /></div>
            <p class="muted">种族值总和 <b>{{ s.stat_total || '暂缺' }}</b></p>
          </div>
          <GuideIcon name="right" />
        </RouterLink>
      </div>
    </section>
  </main>
</template>

<style scoped>
.observatory {
  position: relative; display: flex; align-items: center; isolation: isolate;
  min-height: clamp(248px, 21.6vw, 306px); overflow: hidden; border-radius: 24px;
  background: linear-gradient(150deg, #f6e4f6, #fff1dc 38%, #fbe9ed);
  box-shadow: var(--shadow);
}
.terrace {
  position: absolute; z-index: -1; right: 0; top: 43%; transform: translateY(-43%);
  width: max(88%, 750px); aspect-ratio: 3; background: url('../art/observatory.webp') center / cover;
  mask-image: linear-gradient(to right, transparent, black 26%);
}
.heading { padding-left: 5%; color: #3a427f; }
.heading p { display: flex; align-items: center; gap: 8px; letter-spacing: .16em; font-weight: 700; color: #815519; }
.heading svg { color: #cb8121; }
.heading h1 { letter-spacing: .06em; font-size: clamp(32px, 3.8vw, 58px); text-shadow: 0 3px #fffcf5; margin-top: 8px; }
.instrument {
  position: absolute; width: 9%; top: 53.8%; left: 67.7%; translate: -50% -50%;
  animation: align-dial 38s linear infinite; filter: drop-shadow(0 0 3px #ffb12d);
}
.constellation { position: absolute; width: 16%; top: 7%; left: 37%; filter: drop-shadow(0 0 3px #fff); }
.constellation path { stroke-width: 2; stroke-dasharray: 1; animation: connect 9s ease-in-out alternate infinite; }
.meteor { position: absolute; width: 12%; height: 2px; top: 3%; left: 79%; border-radius: 50%;
  background: linear-gradient(90deg, white, #ffeb8c, transparent); animation: shoot 10s linear -1s infinite; }
@keyframes align-dial { to { transform: rotate(360deg); } }
@keyframes connect { from { stroke-dashoffset: 1; } 60%, to { stroke-dashoffset: 0; } }
@keyframes shoot {
  0%, 15%, 100% { opacity: 0; }
  4%, 11% { opacity: 1; }
  0% { transform: rotate(-23deg); }
  15%, 100% { transform: translate(-210%, 10cqh) rotate(-23deg); }
}
.subjects {
  position: relative; display: grid; grid-template-columns: repeat(3, 1fr);
  padding: 6px; gap: 4px; border: 1px solid #dfd9ef; background: var(--panel); border-radius: 20px;
  width: min(94%, 634px); margin: -28px auto 26px; box-shadow: 0 5px 18px #58459121;
}
.subjects a { display: flex; gap: 9px; align-items: center; justify-content: center; font-size: 16px;
  color: #56557a; padding: 10px 0; border-radius: 14px; font-weight: 600; transition: background .18s; }
.subjects a:hover { background: #f4f1fc; text-decoration: none; }
.subjects .selected, .subjects .selected:hover { color: white; background: #535595; }
.selected svg { color: #ffdf96; }
.notes { margin-top: 18px; border-color: #deddf0; }
.notes h2 { display: flex; gap: 10px; align-items: center; margin: 0 0 5px; color: #3e477e; }
.notes h2 svg { color: #7474b6; }
.notes small { font-size: 12px; border-radius: 7px; background: #ffeeca; color: #805211; padding: 2px 8px; }
.specimens { display: flex; gap: 16px; margin-top: 20px; }
.specimen { isolation: isolate; display: flex; align-items: center; flex: 1; gap: 12px; color: var(--text); border-radius: 18px;
  padding: 16px; background: linear-gradient(125deg, #f6f4ff, #fffefa); border: 1px solid #e5e1f5; }
.specimen:hover { border-color: #deb153; text-decoration: none; }
.specimen .card-art { isolation: auto; width: 42%; max-width: 152px; flex: none; }
.specimen .type-row { margin: 6px 0; }
.specimen p { font-size: 13px; }
.specimen b { font-size: 16px; color: #414878; }
.specimen > svg { margin-left: auto; color: #7978ae; }
@media (max-width: 1080px) {
  .specimen { flex-direction: column; text-align: center; }
  .specimen .card-art { width: 100%; }
  .specimen > svg { display: none; }
}
@media (max-width: 850px) {
  .terrace { width: 100%; height: 100%; aspect-ratio: auto; background-size: 100% 100%; }
  .observatory { min-height: 0; aspect-ratio: 3; }
  .heading h1 { font-size: 4.3vw; }
}
@media (max-width: 680px) {
  .observatory { height: 216px; aspect-ratio: auto; align-items: flex-start; }
  .heading { padding: 28px 0 0 5%; }
  .heading p { font-size: 12px; }
  .heading h1 { font-size: clamp(23px, 6vw, 32px); }
  .terrace { width: 648px; right: -56px; mask-image: linear-gradient(to left, black 28%, transparent 55%); }
  .subjects { width: 96%; margin: -22px auto 18px; padding: 4px; gap: 1px; border-radius: 14px; }
  .subjects a { padding: 8px 0; font-size: 13px; gap: 4px; border-radius: 11px; }
  .specimens { flex-direction: column; gap: 10px; margin-top: 14px; }
  .specimen { flex-direction: row; text-align: left; gap: 8px; padding: 6px 10px; }
  .specimen .card-art { width: 42%; max-width: 140px; }
  .specimen > svg { display: block; }
  .notes h2 { font-size: 17px; }
  .notes p { font-size: 13px; }
}
@media (max-width: 390px) {
  .subjects a { flex-direction: column; }
  .subjects { margin-top: -14px; }
  .terrace { width: 549px; height: 183px; top: auto; bottom: 0; transform: none; right: -48px;
    mask-image: linear-gradient(to left, black 25%, transparent 47%), linear-gradient(transparent, black 18%); mask-composite: intersect; }
}
</style>
