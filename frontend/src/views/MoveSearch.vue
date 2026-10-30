<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { getLearners, listMoves } from '../api'
import TypeChip from '../components/TypeChip.vue'

const keyword = ref('')
const route = useRoute()
const router = useRouter()
const moves = ref({ items: [], total: 0, page: 1, size: 20 })
const loading = ref(false)
const error = ref('')
const active = ref(null)
const learners = ref(null)
const learnerLoading = ref(false)

async function search() {
  router.replace({ query: keyword.value.trim() ? { kw: keyword.value.trim() } : {} })
  loading.value = true
  error.value = ''
  try {
    moves.value = await listMoves({ keyword: keyword.value.trim() || undefined, page: 1, size: 20 })
    active.value = null
    learners.value = null
    if (moves.value.items.length === 1) await pick(moves.value.items[0])
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function pick(m) {
  active.value = m
  learnerLoading.value = true
  learners.value = null
  try {
    learners.value = await getLearners(m.id)
  } catch (e) {
    error.value = e.message
  } finally {
    learnerLoading.value = false
  }
}

onMounted(() => {
  keyword.value = String(route.query.kw || '')
  search()
})
</script>

<template>
  <main class="page">
    <h1>技能查询</h1>
    <p class="sub">搜技能名，看“本身可学”和“技能石可学”两张名单。</p>

    <div class="toolbar">
      <input v-model="keyword" class="search" placeholder="技能名，如 偷袭" @keyup.enter="search" />
      <button class="btn" @click="search">搜索</button>
    </div>

    <div v-if="loading" class="state">加载中…</div>
    <div v-else-if="error" class="state error">{{ error }}</div>

    <div class="panel" v-else-if="moves.items.length">
      <table>
        <thead>
          <tr><th>技能</th><th>属性</th><th>分类</th><th class="num">耗能</th><th class="num">威力</th></tr>
        </thead>
        <tbody>
          <tr
            v-for="m in moves.items"
            :key="m.id"
            style="cursor:pointer"
            :style="active && active.id === m.id ? { background: 'var(--panel-2)' } : {}"
            @click="pick(m)"
          >
            <td>{{ m.name }}</td>
            <td><TypeChip :type="m.type" /></td>
            <td>{{ { physical: '物攻', magic: '魔攻', status: '变化', defense: '防御' }[m.category] }}</td>
            <td class="num">{{ m.cost }}</td>
            <td class="num">{{ m.power ?? '—' }}</td>
          </tr>
        </tbody>
      </table>
      <p class="muted">共 {{ moves.total }} 条，显示前 {{ moves.items.length }} 条</p>
    </div>
    <div v-else class="state">没有匹配的技能</div>

    <template v-if="active">
      <h2>{{ active.name }}</h2>
      <div class="panel" style="margin-bottom:12px">
        <div class="kv">
          <span><TypeChip :type="active.type" /></span>
          <span>{{ { physical: '物攻', magic: '魔攻', status: '变化', defense: '防御' }[active.category] }}</span>
          <span>耗能 <b>{{ active.cost }}</b></span>
          <span>威力 <b>{{ active.power ?? '—' }}</b></span>
        </div>
        <p class="muted" style="margin:8px 0 0">{{ active.effect_desc }}</p>
      </div>

      <div v-if="learnerLoading" class="state">查名单…</div>
      <div v-else-if="learners" class="split">
        <div class="panel">
          <h2 style="margin-top:0">本身可学（{{ learners.self.length }}）</h2>
          <div v-for="s in learners.self" :key="'s' + s.sprite_id" class="kv" style="padding:4px 0">
            <RouterLink :to="`/sprites/${s.sprite_id}`">{{ s.display_name }}</RouterLink>
            <span class="muted">{{ s.family }}</span>
            <span class="muted">{{ s.level ? 'Lv.' + s.level : '等级未知' }}</span>
          </div>
          <div v-if="!learners.self.length" class="muted">无</div>
        </div>
        <div class="panel">
          <h2 style="margin-top:0">技能石可学（{{ learners.stone.length }}）</h2>
          <div v-for="s in learners.stone" :key="'t' + s.sprite_id" class="kv" style="padding:4px 0">
            <RouterLink :to="`/sprites/${s.sprite_id}`">{{ s.display_name }}</RouterLink>
            <span class="muted">{{ s.family }}</span>
          </div>
          <div v-if="!learners.stone.length" class="muted">无</div>
        </div>
      </div>
    </template>
  </main>
</template>
