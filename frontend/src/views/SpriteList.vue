<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getTypes, listSprites } from '../api'
import Portrait from '../components/Portrait.vue'
import TypeChip from '../components/TypeChip.vue'
import { typeColor } from '../typeColors'

const router = useRouter()
const route = useRoute()
const types = ref([])
const selected = ref([])
const keyword = ref('')
const implemented = ref(true)
const page = ref(1)
const size = 24
const data = ref({ items: [], total: 0, groups: [] })
const loading = ref(false)
const error = ref('')

const tierLabel = (t) => ({ 0: '全部', 1: '完全命中', 2: '纯属性', 3: '混属性' }[t] || `第 ${t} 层`)

const grouped = computed(() =>
  (data.value.groups || [])
    .filter((g) => g.count > 0)
    .map((g) => ({ ...g, items: data.value.items.filter((i) => i.tier === g.tier) })),
)
const totalPages = computed(() => Math.max(1, Math.ceil(data.value.total / size)))

function toggleType(id) {
  const i = selected.value.indexOf(id)
  if (i >= 0) {
    selected.value.splice(i, 1)
  } else {
    if (selected.value.length >= 2) selected.value.shift()
    selected.value.push(id)
  }
}

let timer = null
function reload() {
  if (page.value !== 1) page.value = 1   // 触发 page watcher 去 load
  else load()
}

function onKeyword() {
  clearTimeout(timer)
  timer = setTimeout(reload, 300)
}

function syncQuery() {
  const q = {}
  if (keyword.value.trim()) q.kw = keyword.value.trim()
  if (selected.value[0]) q.attr1 = String(selected.value[0])
  if (selected.value[1]) q.attr2 = String(selected.value[1])
  if (!implemented.value) q.impl = '0'
  router.replace({ query: q })
}

async function load() {
  syncQuery()
  loading.value = true
  error.value = ''
  try {
    data.value = await listSprites({
      keyword: keyword.value.trim() || undefined,
      attr1: selected.value[0],
      attr2: selected.value[1],
      implemented: implemented.value ? true : undefined,
      page: page.value,
      size,
    })
  } catch (e) {
    error.value = e.message
    data.value = { items: [], total: 0, groups: [] }
  } finally {
    loading.value = false
  }
}

watch([selected, implemented], reload, { deep: true })
watch(page, load)

onMounted(async () => {
  keyword.value = String(route.query.kw || '')
  const a1 = Number(route.query.attr1)
  const a2 = Number(route.query.attr2)
  if (a1) selected.value.push(a1)
  if (a2 && a2 !== a1) selected.value.push(a2)
  implemented.value = route.query.impl !== '0'
  try {
    types.value = await getTypes()
  } catch (e) {
    error.value = e.message
  }
  load()
})
</script>

<template>
  <main class="page">
    <h1>精灵图鉴</h1>
    <p class="sub">选 1–2 个属性筛选；点击第 3 个会自动去掉最早选的那个。</p>

    <div class="toolbar">
      <input v-model="keyword" class="search" placeholder="名字 / 编号 / 英文名（如 治愈兔、3081）" @input="onKeyword" />
      <label class="toggle"><input v-model="implemented" type="checkbox" /> 只看已实装</label>
    </div>

    <div class="chips">
      <button
        v-for="t in types"
        :key="t.id"
        class="chip"
        :class="{ active: selected.includes(t.id) }"
        @click="toggleType(t.id)"
      >
        <span class="dot" :style="{ background: typeColor(t.id) }" />
        {{ t.name }}
      </button>
    </div>

    <p class="muted" v-if="!loading && !error">
      共 {{ data.total }} 只<span v-if="selected.length">（已选：{{ selected.map((id) => types.find((t) => t.id === id)?.name).join(' + ') }}）</span>
    </p>

    <div v-if="loading" class="state">加载中…</div>
    <div v-else-if="error" class="state error">{{ error }}</div>
    <div v-else-if="!data.items.length" class="state">没有符合条件的精灵</div>

    <template v-else>
      <section v-for="g in grouped" :key="g.tier">
        <div class="tier-title">
          {{ g.tier === 0 ? '全部' : `第 ${g.tier} 层 · ${tierLabel(g.tier)}` }}
          <span class="count">（{{ g.count }}）</span>
        </div>
        <div class="card-grid">
          <article v-for="s in g.items" :key="s.id" class="card" @click="router.push(`/sprites/${s.id}`)">
            <Portrait :slug="s.name" :name="s.display_name" />
            <div class="meta">
              <div class="name">{{ s.display_name }}</div>
              <div class="row">
                <TypeChip :type="s.attr1" />
                <TypeChip v-if="s.attr2" :type="s.attr2" />
              </div>
              <div class="row">种族值总和 {{ s.stat_total }}<span v-if="!s.implemented"> · 未实装</span></div>
            </div>
          </article>
        </div>
      </section>

      <div class="pager">
        <button :disabled="page <= 1" @click="page--">上一页</button>
        <span>{{ page }} / {{ totalPages }}</span>
        <button :disabled="page >= totalPages" @click="page++">下一页</button>
      </div>
    </template>
  </main>
</template>
