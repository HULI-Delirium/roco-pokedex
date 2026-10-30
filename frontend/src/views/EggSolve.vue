<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { solveEgg } from '../api'

const weight = ref(19.618)
const size = ref(33)
const loading = ref(false)
const error = ref('')
const result = ref(null)
const route = useRoute()
const router = useRouter()

const DEFAULT_ASSUMPTIONS = [
  '孵化无随机数：蛋的体型百分比 = 出生精灵的体型百分比',
  '体型百分比 t 由体重唯一确定，尺寸是按 t 派生后被取整的',
  '各候选种族等先验、t 在区间内均匀（正态仅作对照）',
]

const medalText = (m) => ({ big: '大块头', small: '小不点' }[m] || '—')

async function submit() {
  loading.value = true
  error.value = ''
  result.value = null
  router.replace({ query: { w: String(weight.value), h: String(size.value) } })
  try {
    result.value = await solveEgg({ weight_kg: Number(weight.value), size_cm: Number(size.value) })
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
    submit()
  }
})
</script>

<template>
  <main class="page">
    <h1>蛋反解</h1>
    <p class="sub">输入蛋重与尺寸，反解体型百分比 t，预测成体体重/身高并判定大块头/小不点。</p>

    <ul class="assumptions">
      <li v-for="(a, i) in (result ? result.assumptions : DEFAULT_ASSUMPTIONS)" :key="i">{{ a }}</li>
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
        <button class="btn" :disabled="loading" @click="submit">{{ loading ? '计算中…' : '反解' }}</button>
      </div>
      <p class="muted" style="margin:10px 0 0">
        概率只表示“是哪个种族”（区间重叠），不表示“是不是大块头”——后者由 t 唯一确定。
      </p>
    </div>

    <div v-if="error" class="state error">{{ error }}</div>

    <template v-if="result">
      <h2 v-if="result.candidates.length">候选（{{ result.candidates.length }}）</h2>
      <div v-else class="state" style="margin-top:18px">
        输入值不在任何已知区间内——可能不是蛋的数值，或该种族区间尚未解析。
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
            <span class="prob">模型概率 {{ (c.prob_model * 100).toFixed(1) }}%</span>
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
