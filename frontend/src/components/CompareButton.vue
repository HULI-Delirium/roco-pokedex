<script setup>
import { computed } from 'vue'
import { comparison, select_ids, compare_link } from '../analysis'
import GuideIcon from './GuideIcon.vue'
const props = defineProps({ id: Number, compact: Boolean })
const selected = computed(() => comparison.value.includes(props.id))
const full = computed(() => !selected.value && comparison.value.length >= 3)
function toggle() {
  select_ids(selected.value ? comparison.value.filter(i => i !== props.id) : [...comparison.value, props.id])
}
</script>

<template>
  <span class="compare-actions">
    <button type="button" class="compare-btn" :aria-pressed="selected" :disabled="full"
      :aria-label="full ? '对比已满，请先移除一只' : selected ? '移出对比' : '加入对比'"
      :title="full ? '对比已满，请先移除一只' : selected ? '移出对比' : '加入对比'" @click="toggle">
      <GuideIcon name="radar" />{{ compact ? '' : selected ? '已加入' : full ? '已满' : '加入对比' }}
    </button>
    <RouterLink v-if="!compact && comparison.length" :to="compare_link(comparison)">查看对比 ({{ comparison.length }})</RouterLink>
  </span>
</template>
<style scoped>
.compare-actions { display: inline-flex; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 13px; }
.compare-btn { background: #fbfaffed; border: 1px solid #d8d8ee; color: #4f518b; border-radius: 14px; padding: 5px 9px; }
.compare-btn:disabled { opacity: .6; }
.compare-btn[aria-pressed=true], .compare-btn:enabled:hover { color: white; background: #545794; }
</style>
