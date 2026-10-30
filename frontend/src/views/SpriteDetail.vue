<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { getSprite } from '../api'
import Portrait from '../components/Portrait.vue'
import TypeChip from '../components/TypeChip.vue'

const props = defineProps({ id: { type: String, required: true } })
const sprite = ref(null)
const loading = ref(false)
const error = ref('')
const tab = ref('level')

const STAT_LABELS = [
  ['hp', '生命'], ['phy_atk', '物攻'], ['phy_def', '物防'],
  ['mag_atk', '魔攻'], ['mag_def', '魔防'], ['spd', '速度'],
]
const moves = computed(() => (sprite.value ? sprite.value.moves[tab.value] : []))

async function load() {
  loading.value = true
  error.value = ''
  sprite.value = null
  try {
    sprite.value = await getSprite(props.id)
    tab.value = sprite.value.moves.level.length ? 'level' : (sprite.value.moves.stone.length ? 'stone' : 'pool')
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

watch(() => props.id, load, { immediate: true })
</script>

<template>
  <main class="page">
    <div v-if="loading" class="state">加载中…</div>
    <div v-else-if="error" class="state error">{{ error }}</div>

    <template v-else-if="sprite">
      <p class="muted"><RouterLink to="/">← 返回图鉴</RouterLink></p>

      <div class="panel" style="display:flex; gap:18px; align-items:center; flex-wrap:wrap">
        <Portrait :slug="sprite.name" :name="sprite.display_name" :size="112" />
        <div>
          <h1 style="margin:0">
            {{ sprite.display_name }}
            <span v-if="sprite.handbook_no" class="muted" style="font-size:14px">#{{ sprite.handbook_no }}</span>
          </h1>
          <div class="row" style="display:flex; gap:6px; margin:8px 0">
            <TypeChip v-for="t in sprite.types" :key="t.id" :type="t" />
            <span v-if="sprite.is_leader_form" class="badge none">首领形态</span>
            <span v-if="!sprite.implemented" class="badge none">未实装</span>
          </div>
          <div class="kv">
            <span>家族 <b>{{ sprite.family.name }}</b></span>
            <span>种族值总和 <b>{{ sprite.stats.total }}</b></span>
            <span>大块头 <b>≥ {{ sprite.medal.big_min ?? '—' }} kg</b></span>
            <span>小不点 <b>≤ {{ sprite.medal.small_max ?? '—' }} kg</b></span>
          </div>
        </div>
      </div>

      <h2>种族值</h2>
      <div class="panel stats">
        <div v-for="[key, label] in STAT_LABELS" :key="key" class="stat">
          <span class="label">{{ label }}</span>
          <span class="bar"><i :style="{ width: Math.min(100, sprite.stats[key] / 1.5) + '%' }" /></span>
          <span class="value">{{ sprite.stats[key] }}</span>
        </div>
      </div>

      <h2>进化链</h2>
      <div class="panel">
        <div v-if="!sprite.evolution.from.length && !sprite.evolution.to.length" class="muted">无进化关系</div>
        <div v-for="e in sprite.evolution.from" :key="'f' + e.id" class="kv" style="margin-bottom:6px">
          ← <RouterLink :to="`/sprites/${e.id}`">{{ e.display_name }}</RouterLink>
          <span v-if="e.condition" class="muted">{{ e.condition }}</span>
        </div>
        <div v-for="e in sprite.evolution.to" :key="'t' + e.id" class="kv" style="margin-bottom:6px">
          → <RouterLink :to="`/sprites/${e.id}`">{{ e.display_name }}</RouterLink>
          <span v-if="e.condition" class="muted">{{ e.condition }}</span>
        </div>
      </div>

      <h2>技能学习面</h2>
      <div class="panel">
        <div class="tabs">
          <button :class="{ active: tab === 'level' }" @click="tab = 'level'">升级学习 ({{ sprite.moves.level.length }})</button>
          <button :class="{ active: tab === 'stone' }" @click="tab = 'stone'">技能石 ({{ sprite.moves.stone.length }})</button>
          <button :class="{ active: tab === 'pool' }" @click="tab = 'pool'">等级未知 ({{ sprite.moves.pool.length }})</button>
        </div>
        <table v-if="moves.length">
          <thead>
            <tr>
              <th v-if="tab === 'level'" class="num">等级</th>
              <th>技能</th><th>属性</th><th>分类</th>
              <th class="num">耗能</th><th class="num">威力</th><th>效果</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in moves" :key="m.id">
              <td v-if="tab === 'level'" class="num">{{ m.level ?? '—' }}</td>
              <td>{{ m.name }}</td>
              <td><TypeChip :type="m.type" /></td>
              <td>{{ { physical: '物攻', magic: '魔攻', status: '变化', defense: '防御' }[m.category] }}</td>
              <td class="num">{{ m.cost }}</td>
              <td class="num">{{ m.power ?? '—' }}</td>
              <td class="muted">{{ m.effect_desc }}</td>
            </tr>
          </tbody>
        </table>
        <div v-else class="muted">这一组没有技能</div>
      </div>
    </template>
  </main>
</template>
