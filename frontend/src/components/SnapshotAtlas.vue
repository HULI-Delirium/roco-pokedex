<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getSprite } from '../api'
import { use_query } from '../analysis'
import { use_snapshot } from '../relations'
import { typeColor } from '../typeColors'
import AttributeDial from './AttributeDial.vue'
import RelationGroups from './RelationGroups.vue'
import TypeMatrix from './TypeMatrix.vue'
import SpritePicker from './SpritePicker.vue'
import GuideIcon from './GuideIcon.vue'
import TypeChip from './TypeChip.vue'

const route = useRoute()
const router = useRouter()
const { data, types, type, relation, groups, error, retry } = use_snapshot(() => true)
const { data: sprite, error: targetError, loading } = use_query(
  () => route.query.target ? Number(route.query.target) : null, getSprite)
const defending = ref(Boolean(route.query.target))
const targets = computed(() => sprite.value?.types.map(t => type(t.id)).filter(Boolean) || [])
const attack = computed(() => type(route.query.atk || 3))
const defense = computed(() => {
  if (!route.query.target) return type(route.query.def || 2)
  return targets.value.find(t => t.id === Number(route.query.def)) || targets.value[0]
})
const relationText = computed(() => {
  const a = attack.value.name + '系'
  const d = defense.value.name + '系'
  return { weak:a + '克制' + d, resist:d + '抵抗' + a, neutral:'中性' }[relation(attack.value.id,defense.value.id)]
})
function update(query) {
  router.replace({query:{...route.query,...query,second:undefined}})
}
function pick(atk, def) {
  update({atk,def,target:undefined})
}
function choose_target(id) {
  defending.value = true
  update({target:id,def:undefined})
}
</script>
<template>
  <section class="panel matchups">
    <div class="lab-tools">
      <h2><GuideIcon name="scope"/>属性星盘</h2>
      <a v-if="data" :href="data.source" target="_blank" rel="noopener noreferrer">课设快照 {{ data.snapshot }} ↗</a>
      <a href="https://www.taptap.cn/moment/786290127683979446" target="_blank" rel="noopener noreferrer">官方 S1 教学 ↗</a>
    </div>
    <p class="status">正式服规则待核验，暂不提供倍率和进攻推荐。</p>
    <button v-if="error" class="error" @click="retry">{{ error }} · 重试</button>
    <p v-else-if="!data || loading" role="status">正在查阅属性…</p>
    <p v-else-if="targetError || !attack || !defense" class="error">
      {{ targetError || '未找到对应属性' }} <button @click="pick(3,2)">恢复火系对草系</button>
    </p>
    <div class="study" v-else>
      <div class="pair" :style="{ '--left':typeColor(attack.id), '--right':typeColor(defense.id) }">
        <div class="sky">
          <AttributeDial label="攻击技能" :types="types" :current="attack" @choose="defending=false; update({atk:$event})"/>
          <div class="result">
            <b aria-live="polite" :data-kind="relation(attack.id,defense.id)">{{ relationText }}</b>
            <button class="swap" @click="pick(defense.id,attack.id)" aria-label="交换攻守" title="交换攻守">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true">
                <path d="M4 8h16l-5-5M20 16H4l5 5"/>
              </svg>
            </button>
          </div>
          <AttributeDial label="防守属性" :types="types" :current="defense" @choose="defending=true; pick(attack.id,$event)"/>
        </div>
        <div v-if="sprite" class="target">
          <RouterLink :to="'/sprites/'+sprite.id">{{ sprite.display_name }}</RouterLink>
          <button v-for="t in targets" :key="t.id" :aria-pressed="defense.id===t.id" @click="defending=true; update({def:t.id})"><TypeChip :type="t"/></button>
          <button class="clear" @click="pick(attack.id,defense.id)">清除</button>
          <small v-if="targets.length>1">逐个查看防守属性，不合并双属性结果。</small>
        </div>
        <SpritePicker v-else placeholder="搜索防守精灵，带入属性" @pick="choose_target($event.id)"/>
      </div>
      <div class="side-relations">
        <div class="sides">
          <button :aria-pressed="!defending" @click="defending=false">{{ attack.name }}系进攻</button>
          <button :aria-pressed="defending" @click="defending=true">{{ defense.name }}系防守</button>
        </div>
        <RelationGroups :groups="groups(defending?defense.id:attack.id, defending)"
          :selected="defending?attack.id:defense.id"
          @choose="defending ? update({atk:$event}) : pick(attack.id,$event)"/>
      </div>
    </div>
  </section>
  <TypeMatrix v-if="data && attack && defense && !targetError" qualitative :types="types" :cells="data.cells"
    :attack="attack.id" :defense="defense.id" @select="pick"/>
</template>
<style scoped>
.lab-tools a, .status { font-size:13px; }
.lab-tools a { text-decoration:underline; text-underline-offset:4px; text-decoration-color:#a5cbe8; }
.status { color:#815625; margin:6px 0 17px; }
.study { display:grid; grid-template-columns:minmax(0, .95fr) minmax(0,1.15fr); gap:clamp(18px,3vw,40px); align-items:center; }
.pair {
  border-radius:18px; border:1px solid #e7d9c0; text-align:center;
  background: radial-gradient(ellipse at 12% 40%,color-mix(in srgb,var(--left) 19%,transparent),transparent 49%),
    radial-gradient(ellipse at 88% 40%,color-mix(in srgb,var(--right) 20%,transparent),transparent 49%),
    linear-gradient(165deg,#f1f2ff,#fff9ec 68%,#faf7ff);
  padding:18px 6% 16px; box-shadow:inset 0 0 0 4px #ffffff91;
}
.sky { display:grid; grid-template-columns:1fr 1.16fr 1fr; align-items:center; margin:auto; max-width:440px; position:relative; }
.sky::before { content:""; position:absolute; left:14%; right:14%; top:48%; height:1px; background:linear-gradient(90deg,#d9a239,transparent 33% 67%,#d9a239); }
.result { position:relative; display:grid; justify-items:center; gap:10px; }
.result b { color:#484d87; font-size:clamp(14px,1.35vw,18px); text-wrap:balance; }
.result b[data-kind=weak] { color:#a03f20; }
.result b[data-kind=resist] { color:#19624f; }
.swap { width:46px; height:40px; border-radius:16px; color:#714512; border:1px solid #e1b765; background:linear-gradient(#fffef8,#ffedc3); box-shadow:0 2px 4px #a4722426; }
.swap svg { width:22px; height:22px; }
.wind .swap svg { transition:transform .3s ease; }
.swap:hover svg { transform:rotate(180deg); }
.pair .sprite-picker,.target { margin:16px auto 0; }
.target { display:flex; justify-content:center; flex-wrap:wrap; gap:8px; align-items:center; }
@media(max-width:480px) { .target a { width:100%; } }
.target small { width:100%; color:#53557e; }
.target button { border-radius:8px; min-height:32px; }
.target [aria-pressed=true] { box-shadow:0 0 0 2px #6557aa; }
.clear { font-size:14px; color:var(--accent); }
.sides { display:flex; gap:6px; padding-bottom:10px; margin-bottom:7px; border-bottom:1px dashed #d3cde6; }
.sides button { font-weight:600; color:#505484; padding:6px 16px; border-radius:13px; }
.sides button:hover { background:#efeffe; }
.sides [aria-pressed=true],.sides [aria-pressed=true]:hover { background:#555895; color:white; }
@media(max-width:900px) { .study { grid-template-columns:1fr; } .sky { max-width:360px; } }
@media(max-width:480px) {
  .pair { padding:14px 8px; }
  .result b { font-size:13px; }
  .sides button { flex:1; padding:7px 2px; font-size:14px; }
  .lab-tools a,.status { font-size:12px; }
}
</style>
