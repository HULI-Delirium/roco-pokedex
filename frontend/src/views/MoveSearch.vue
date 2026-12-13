<script setup>
import { computed, defineAsyncComponent, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { getLearners, listMoves } from '../api'
import GuideHeading from '../components/GuideHeading.vue'
import GuideIcon from '../components/GuideIcon.vue'
import TypeChip from '../components/TypeChip.vue'

const CombinationPanel = defineAsyncComponent(() => import('../components/CombinationPanel.vue'))
const keyword = ref('')
const route = useRoute()
const router = useRouter()
const combined = computed(() => route.query.mode==='combo')
const moves = ref({ items: [], total: 0, page: 1, size: 20 })
const loading = ref(false)
const error = ref('')
const active = ref(null)
const learners = ref(null)
const learnerLoading = ref(false)

async function search(restore = false) {
  if (!restore) router.replace({ query: keyword.value.trim() ? { kw: keyword.value.trim() } : {} })
  loading.value = true
  error.value = ''
  try {
    moves.value = await listMoves({ keyword: keyword.value.trim() || undefined, page: 1, size: 20 })
    active.value = null
    learners.value = null
    const saved = restore && moves.value.items.find(m=>m.id===Number(route.query.move))
    if (saved || moves.value.items.length === 1) await pick(saved || moves.value.items[0], false)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function pick(m, sync = true) {
  if (sync) router.replace({query:{ ...route.query, move:m.id }})
  active.value = m
  learnerLoading.value = true
  learners.value = null
  try {
    const response = await getLearners(m.id)
    if (active.value?.id === m.id) learners.value = response
  } catch (e) {
    if (active.value?.id === m.id) error.value = e.message
  } finally {
    if (active.value?.id === m.id) learnerLoading.value = false
  }
}

function restore_search() {
  keyword.value = String(route.query.kw || '')
  if (!combined.value) search(true)
}
onMounted(restore_search)
watch(combined,restore_search)
</script>

<template>
  <main class="page">
    <GuideHeading theme="book" title="技能查询">
      搜索技能名，选择技能查看本身可学和技能石可学的精灵。
    </GuideHeading>

    <div class="tabs move-tabs">
      <button :aria-pressed="!combined" @click="router.replace({query:{...route.query,mode:undefined}})">单技能查询</button>
      <button :aria-pressed="combined" @click="router.replace({query:{...route.query,mode:'combo'}})">组合反查</button>
    </div>
    <CombinationPanel v-if="combined"/>
    <template v-else>
    <form role="search" class="toolbar" @submit.prevent="search()">
      <input v-model="keyword" type="search" aria-label="技能名" placeholder="输入技能名，如 偷袭" />
      <button class="btn"><GuideIcon name="search" />搜索</button>
    </form>

    <div v-if="loading" class="state">加载中…</div>
    <div v-else-if="error" class="state error">{{ error }}</div>

    <div class="panel move-index" v-else-if="moves.items.length">
      <table>
        <thead>
          <tr><th>技能</th><th>属性</th><th>分类</th><th class="num">耗能</th><th class="num">威力</th></tr>
        </thead>
        <tbody>
          <tr
            v-for="m in moves.items"
            :key="m.id"
            :class="{ chosen: active?.id === m.id }"
            @click="pick(m)"
          >
            <td><button :aria-pressed="active?.id === m.id">{{ m.name }}</button></td>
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
      <section class="panel move-summary">
        <h2>{{ active.name }}</h2>
        <div class="kv">
          <span><TypeChip :type="active.type" /></span>
          <span>{{ { physical: '物攻', magic: '魔攻', status: '变化', defense: '防御' }[active.category] }}</span>
          <span>耗能 <b>{{ active.cost }}</b></span>
          <span>威力 <b>{{ active.power ?? '—' }}</b></span>
        </div>
        <p>{{ active.effect_desc }}</p>
      </section>

      <div v-if="learnerLoading" class="state">查名单…</div>
      <div v-else-if="learners" class="split">
        <div class="panel">
          <h2>本身可学（{{ learners.self.length }}）</h2>
          <div v-for="s in learners.self" :key="'s' + s.sprite_id" class="learner">
            <RouterLink :to="`/sprites/${s.sprite_id}`">{{ s.display_name }}</RouterLink>
            <span class="muted">{{ s.family }}</span>
            <span class="muted">{{ s.level ? 'Lv.' + s.level : '等级未知' }}</span>
          </div>
          <div v-if="!learners.self.length" class="muted">无</div>
        </div>
        <div class="panel">
          <h2>技能石可学（{{ learners.stone.length }}）</h2>
          <div v-for="s in learners.stone" :key="'t' + s.sprite_id" class="learner">
            <RouterLink :to="`/sprites/${s.sprite_id}`">{{ s.display_name }}</RouterLink>
            <span class="muted">{{ s.family }}</span>
          </div>
          <div v-if="!learners.stone.length" class="muted">无</div>
        </div>
      </div>
    </template>
    </template>
  </main>
</template>
