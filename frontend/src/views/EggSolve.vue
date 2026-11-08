<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { findEggCandidates, listSprites, solveEgg } from '../api'
import TypeChip from '../components/TypeChip.vue'

const mode = ref('random')
const weight = ref(19.618)
const size = ref(33)
const keyword = ref('')
const loading = ref(false)
const error = ref('')
const result = ref(null)
const hits = ref(null)
const route = useRoute()
const router = useRouter()

const RANDOM_ASSUMPTIONS = [
  '随机蛋（无父母信息）：蛋重与蛋尺寸在该物种区间内随机生成',
  '候选 = 蛋重、蛋尺寸同时落在该物种的两个区间内',
  '排序 = 两个区间的面积（蛋重区间×尺寸区间）越小越靠前；面积相同再比重心距离',
  '蛋尺寸不能推断个体成体大小或奖牌；成体区间只表示该物种的范围',
]
const KNOWN_ASSUMPTIONS = [
  '明牌蛋（已知物种）：孵化无随机数，蛋的体型百分比 = 出生精灵的体型百分比',
  '体型百分比 t 由体重唯一确定，尺寸是按 t 派生后被取整的',
  '成体与奖牌均由 t 推出；t 在区间内均匀',
]

const assumptions = computed(() => {
  const server = mode.value === 'random' ? hits.value?.assumptions : result.value?.assumptions
  if (server && server.length) return server
  return mode.value === 'random' ? RANDOM_ASSUMPTIONS : KNOWN_ASSUMPTIONS
})
const medalText = (m) => ({ big: '大块头', small: '小不点' }[m] || '—')

function switchMode(next) {
  if (mode.value === next) return
  mode.value = next
  result.value = null
  hits.value = null
  error.value = ''
}

function syncQuery(extra = {}) {
  router.replace({ query: { mode: mode.value, w: String(weight.value), h: String(size.value), ...extra } })
}

async function submitRandom() {
  hits.value = null
  result.value = null
  syncQuery()
  hits.value = await findEggCandidates({
    weight_kg: Number(weight.value),
    size_cm: Number(size.value),
    limit: 60,
  })
}

async function resolveSprite() {
  const raw = keyword.value.trim()
  if (!raw) throw new Error('请填写物种名字或编号')
  if (/^\d+$/.test(raw)) return Number(raw)
  const page = await listSprites({ kw: raw, size: 8 })
  const items = page.items || []
  const exact = items.find((i) => i.display_name === raw || i.name === raw) || items[0]
  if (!exact) throw new Error(`找不到“${raw}”`)
  return exact.id
}

async function submitKnown() {
  hits.value = null
  result.value = null
  const spriteId = await resolveSprite()
  syncQuery({ sid: String(spriteId) })
  result.value = await solveEgg({
    weight_kg: Number(weight.value),
    size_cm: Number(size.value),
    sprite_id: spriteId,
  })
}

async function submit() {
  loading.value = true
  error.value = ''
  try {
    if (mode.value === 'random') await submitRandom()
    else await submitKnown()
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (route.query.w && route.query.h) {
    weight.value = Number(route.query.w)
    size.value = Number(route.query.h)
  }
  if (route.query.mode === 'known') mode.value = 'known'
  if (route.query.sid) keyword.value = String(route.query.sid)
  if (route.query.w && route.query.h) submit()
})
</script>

<template>
  <main class="page">
    <h1>蛋反解</h1>
    <p class="sub">
      随机蛋按“重量 + 尺寸双区间命中”列出候选；明牌蛋沿用体型百分比模型。
    </p>

    <div class="tabs">
      <button class="tab" :class="{ on: mode === 'random' }" @click="switchMode('random')">随机蛋</button>
      <button class="tab" :class="{ on: mode === 'known' }" @click="switchMode('known')">明牌蛋</button>
    </div>

    <ul class="assumptions">
      <li v-for="(a, i) in assumptions" :key="i">{{ a }}</li>
    </ul>

    <div class="panel">
      <div class="form-row">
        <div class="field">
          <label>蛋重（kg）</label>
          <input v-model="weight" type="number" step="0.001" min="0.001" />
        </div>
        <div class="field">
          <label>蛋尺寸（cm）</label>
          <input v-model="size" type="number" step="0.1" min="0.1" />
        </div>
        <div v-if="mode === 'known'" class="field" style="min-width: 200px">
          <label>物种（名字或编号）</label>
          <input v-model="keyword" type="text" placeholder="如 阿米亚特 或 3014" />
        </div>
        <button class="btn" :disabled="loading" @click="submit">
          {{ loading ? '计算中…' : mode === 'random' ? '查候选' : '反解' }}
        </button>
      </div>
      <p class="muted" style="margin:10px 0 0">
        <template v-if="mode === 'random'">
          同一个蛋可能同时符合多个物种；候选只缩小范围，不能判断个体大小。
        </template>
        <template v-else>
          明牌蛋需要知道物种；t、成体与奖牌由体重唯一推出。
        </template>
      </p>
    </div>

    <div v-if="error" class="state error">{{ error }}</div>

    <template v-if="mode === 'random' && hits">
      <h2 v-if="hits.candidates.length">候选（{{ hits.total }}）</h2>
      <div v-else class="state" style="margin-top:18px">
        没有物种同时命中两个区间——可能超出了已解析的范围。
      </div>

      <div v-for="(c, i) in hits.candidates" :key="c.sprite_id" class="panel" style="margin-bottom:10px">
        <div class="candidate">
          <div class="head">
            <strong>
              <RouterLink :to="`/sprites/${c.sprite_id}`">{{ c.display_name }}</RouterLink>
            </strong>
            <span v-if="c.is_best" class="badge best">最可能</span>
            <span v-if="c.quality === 'suspect'" class="badge warn">区间可疑</span>
            <span class="prob">区间面积 {{ c.egg_area.toFixed(1) }} · 距中点 {{ c.mid_dist.toFixed(2) }}</span>
          </div>
          <div class="kv">
            <span class="type-row">
              <TypeChip v-for="t in c.types" :key="t.id" :type="t" />
            </span>
            <span>蛋区间 <b>{{ c.egg_range_kg[0] }}–{{ c.egg_range_kg[1] }} kg</b> / <b>{{ c.egg_range_cm[0] }}–{{ c.egg_range_cm[1] }} cm</b></span>
            <span>成体区间 <b>{{ c.body_range_kg[0] }}–{{ c.body_range_kg[1] }} kg</b> / <b>{{ c.body_range_cm[0] }}–{{ c.body_range_cm[1] }} cm</b></span>
          </div>
        </div>
      </div>
    </template>

    <template v-if="mode === 'known' && result">
      <h2 v-if="result.candidates.length">反解结果</h2>
      <div v-else class="state" style="margin-top:18px">
        输入值与这个物种的蛋区间不符。
      </div>

      <div v-for="c in result.candidates" :key="c.sprite_id" class="panel" style="margin-bottom:10px">
        <div class="candidate">
          <div class="head">
            <strong>
              <RouterLink :to="`/sprites/${c.sprite_id}`">{{ c.display_name }}</RouterLink>
            </strong>
            <span class="badge" :class="c.medal || 'none'">{{ medalText(c.medal) }}</span>
            <span class="badge" :class="c.size_ok ? 'ok' : 'warn'">
              残差 {{ c.residual_cm }} cm {{ c.size_ok ? '（尺寸吻合）' : '（尺寸不符）' }}
            </span>
          </div>
          <div class="tbar"><i :style="{ width: Math.min(100, c.t_pct) + '%' }" /></div>
          <div class="kv">
            <span>t <b>{{ c.t_pct.toFixed(2) }}%</b></span>
            <span>预测成体 <b>{{ c.predicted_body.weight_kg }} kg</b> / <b>{{ c.predicted_body.height_cm }} cm</b></span>
            <span>蛋区间 <b>{{ c.egg_range_kg[0] }}–{{ c.egg_range_kg[1] }} kg</b> / <b>{{ c.egg_range_cm[0] }}–{{ c.egg_range_cm[1] }} cm</b></span>
            <span>容差 <b>±{{ c.tolerance_cm }} cm</b></span>
          </div>
        </div>
      </div>
    </template>
  </main>
</template>
