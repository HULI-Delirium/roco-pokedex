<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getTypes, listSprites } from '../api'
import CompareButton from '../components/CompareButton.vue'
import { comparison, compare_link } from '../analysis'
import { restore_card } from '../catalogue'
import SceneBreeze from '../components/SceneBreeze.vue'
import { habitat } from '../habitats'
import Portrait from '../components/Portrait.vue'
import TypeChip from '../components/TypeChip.vue'
import GuideIcon from '../components/GuideIcon.vue'

const router = useRouter()
const route = useRoute()
const types = ref([])
const selected = ref([])
const keyword = ref('')
const page = ref(1)

function read_query(query) {
  selected.value = [...new Set([Number(query.attr1), Number(query.attr2)].filter(Boolean))]
  keyword.value = String(query.kw || '')
  const number = Number(query.page)
  page.value = Number.isSafeInteger(number) && number > 0 ? number : 1
}
read_query(route.query)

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
  reload()
}

function resetFilters() {
  keyword.value = ''
  selected.value = []
  reload()
}

let timer = null
function reload() {
  clearTimeout(timer)
  page.value = 1
  load()
}

function change_page(delta) {
  page.value += delta
  load(true)
}

function onKeyword() {
  clearTimeout(timer)
  timer = setTimeout(reload, 300)
}

function list_path() {
  const q = {}
  if (keyword.value.trim()) q.kw = keyword.value.trim()
  if (selected.value[0]) q.attr1 = String(selected.value[0])
  if (selected.value[1]) q.attr2 = String(selected.value[1])
  if (page.value > 1) q.page = String(page.value)
  return router.resolve({ path: '/', query: q }).fullPath
}

let request = 0
async function load(scroll_to_results = false) {
  const current = ++request
  const path = list_path()
  if (path !== route.fullPath) router.replace(path)
  loading.value = true
  error.value = ''
  try {
    const response = await listSprites({
      keyword: keyword.value.trim() || undefined,
      attr1: selected.value[0],
      attr2: selected.value[1],
      page: page.value,
      size,
    })
    if (current !== request) return
    data.value = response
    if (page.value > totalPages.value) {
      page.value = totalPages.value
      return load(true)
    }
  } catch (e) {
    if (current !== request) return
    error.value = e.message
    data.value = { items: [], total: 0, groups: [] }
  } finally {
    if (current === request) loading.value = false
  }
  await nextTick()
  if (current !== request) return
  if (scroll_to_results) document.querySelector('.results-heading')?.scrollIntoView()
  restore_card(route.fullPath)
}

// 通过主导航或浏览器历史改变查询时同步控件。自身写入的 URL 不重复加载。
watch(() => route.fullPath, path => {
  if (route.name !== 'sprites' || path === list_path()) return
  clearTimeout(timer)
  read_query(route.query)
  load()
})

onUnmounted(() => {
  clearTimeout(timer)
  request++
})

onMounted(async () => {
  try {
    types.value = await getTypes()
  } catch (e) {
    error.value = e.message
  }
  if (route.name === 'sprites') load()
})
</script>

<template>
  <main>
    <div class="landscape">
      <SceneBreeze scene="academy" />
      <div class="inner">
        <div class="intro">
          <div class="chapter"><GuideIcon name="star"/>晴空学院</div>
          <h1>精灵图鉴<GuideIcon name="star" /></h1>
          <form role="search" class="finder" @submit.prevent="reload">
            <input v-model="keyword" type="search" aria-label="搜索精灵" placeholder="名字、编号或英文名" @input="onKeyword" />
            <button aria-label="搜索"><GuideIcon name="search" /></button>
          </form>
        </div>
        <div class="friends" aria-hidden="true">
          <img v-for="slug in ['dimo', 'miaomiao', 'shuilanlan', 'huohua']" :key="slug"
            :class="slug" :src="`/portraits/${slug}.webp`" alt="" />
        </div>
      </div>
    </div>

    <div class="page catalogue">
      <RouterLink class="basket" v-if="comparison.length" :to="compare_link(comparison)">
        <GuideIcon name="radar"/> 查看对比 <b :key="comparison.length">{{ comparison.length }}/3</b>
      </RouterLink>
      <section class="panel filters" aria-label="属性筛选">
        <div class="filter-heading">
          <h2><GuideIcon name="filter" />属性筛选</h2>
          <span>最多选 2 个，选第 3 个时替换最早的选择</span>
          <button class="reset" :disabled="!keyword && !selected.length" @click="resetFilters">
            <GuideIcon name="reset" />重置
          </button>
        </div>
        <div class="chips">
          <button v-for="t in types" :key="t.id" class="chip" :class="{ active: selected.includes(t.id) }"
            :aria-pressed="selected.includes(t.id)" @click="toggleType(t.id)">
            <TypeChip :type="t" />
          </button>
        </div>
      </section>

      <div v-if="loading" class="state">加载中…</div>
      <div v-else-if="error" class="state error">{{ error }}</div>
      <template v-else>
        <div class="results-heading">
          <h2><GuideIcon name="grid" />{{ selected.length || keyword.trim() ? '筛选结果' : '全部精灵' }}</h2>
          <p class="muted" aria-live="polite">
            共 {{ data.total }} 只<span v-if="selected.length">（已选：{{ selected.map((id) => types.find((t) => t.id === id)?.name).join(' + ') }}）</span>
          </p>
        </div>
        <div v-if="!data.items.length" class="state">没有符合条件的精灵，试试其他名字或属性</div>
        <section v-for="g in grouped" :key="g.tier">
          <h3 v-if="g.tier" class="tier-title">
            第 {{ g.tier }} 层 · {{ tierLabel(g.tier) }} <span class="muted">（{{ g.count }}）</span>
          </h3>
          <div class="card-grid">
            <article v-for="s in g.items" :key="s.id" class="card-slot">
            <RouterLink class="card" :id="'card-' + s.id" :to="`/sprites/${s.id}`">
              <div class="card-art" :data-habitat="habitat(s.attr1?.id)">
                <Portrait :slug="s.name" :name="s.display_name" :size="112" />
              </div>
              <div class="name">{{ s.display_name }}</div>
              <div class="type-row">
                <TypeChip :type="s.attr1" />
                <TypeChip v-if="s.attr2" :type="s.attr2" />
              </div>
              <div class="total"><GuideIcon name="stats" />种族值总和 <b>{{ s.stat_total }}</b></div>
            </RouterLink>
            <CompareButton :id="s.id" compact />
            </article>
          </div>
        </section>
        <nav v-if="totalPages > 1" class="pager" aria-label="图鉴分页">
          <button :disabled="page <= 1" @click="change_page(-1)"><GuideIcon name="left" />上一页</button>
          <span>{{ page }} / {{ totalPages }}</span>
          <button :disabled="page >= totalPages" @click="change_page(1)">下一页<GuideIcon name="right" /></button>
        </nav>
      </template>
    </div>
  </main>
</template>
