<script setup>
import { ref, watch } from 'vue'
import { listSprites, getSprite } from '../api'
import Portrait from './Portrait.vue'
defineProps({ placeholder: { type: String, default: '输入精灵名或图鉴编号' }, exclude: { type: Array, default: () => [] } })
const emit = defineEmits(['pick'])
const keyword = ref('')
const result = ref(null)
const error = ref('')
const input = ref(null)
watch(keyword, (value, previous, cleanup) => {
  result.value = null
  error.value = ''
  if (!value.trim()) return
  let stale = false
  const timer = setTimeout(async () => {
    try {
      const term = value.trim()
      let page = await listSprites({ keyword: term, size: 100 })
      // 保留图鉴编号的匹配顺序。无匹配时，允许粘贴选择器中显示的形态 ID。
      if (!stale && !page.total && /^#?[1-9]\d{3,8}$/.test(term)) {
        try {
          const sprite = await getSprite(Number(term.replace('#', '')))
          page = { items: [sprite], total: 1 }
        } catch (e) {
          if (e.status !== 404) throw e
        }
      }
      if (!stale) result.value = page
    } catch (e) { if (!stale) error.value = e.message }
  }, 180)
  cleanup(() => { stale = true; clearTimeout(timer) })
})
function pick(sprite) {
  keyword.value = ''
  emit('pick', sprite)
}
defineExpose({ focus: () => input.value?.focus() })
</script>
<template>
  <div class="sprite-picker" @keydown.esc="keyword = ''" @focusout="!$event.currentTarget.contains($event.relatedTarget) && (keyword = '')">
    <input ref="input" type="search" v-model="keyword" :placeholder="placeholder" :aria-label="placeholder" />
    <div v-if="result || error" class="options">
      <p v-if="error || !result?.total">{{ error || '没有匹配的精灵' }}</p>
      <button v-for="s in result?.items" type="button" :key="s.id" :disabled="exclude.includes(s.id)" @click="pick(s)">
        <Portrait :slug="s.name" :name="s.display_name" :size="36" />{{ s.display_name }} <small>#{{ s.id }}</small>
      </button>
      <p v-if="result?.total > 100">仅显示前 100 项，请细化搜索</p>
    </div>
  </div>
</template>
<style scoped>
.sprite-picker { position: relative; min-width: 0; width: min(100%,330px); }
input { width: 100%; border-radius: 14px; background: white; border: 1px solid #cccce3; padding: 9px 14px; }
.options { z-index: 6; position: absolute; top: 105%; width: 100%; padding: 6px; background: white; border: 1px solid var(--line); box-shadow: var(--shadow); border-radius: 14px; max-height: 280px; overflow: auto; }
.options button { width: 100%; padding: 5px; justify-content: flex-start; text-align: left; font-size: 14px; }
.options small { margin-left: auto; color: var(--muted); }
.options button:enabled:hover { background: var(--panel-2); }
</style>
