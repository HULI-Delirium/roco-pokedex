import { ref, watch } from 'vue'

export const stats = [
  ['hp', '生命'], ['phy_atk', '物攻'], ['phy_def', '物防'],
  ['mag_atk', '魔攻'], ['mag_def', '魔防'], ['spd', '速度'],
]
export const inks = ['#166ac2', '#be6b05', '#8453bf']
export const starters = [3001, 3002, 3003]
export const comparison = ref([])
export function select_ids(ids) {
  comparison.value = [...new Set(ids)].slice(0, 3)
}
export const compare_link = ids => ({ path: '/research', query: { tab: 'compare', ids: ids.join(',') || 'empty' } })

// 路由快速变化时，已失效的响应不能覆盖新的数据。
export function use_query(source, request, keep = false) {
  const data = ref(null)
  const loading = ref(false)
  const error = ref('')
  const attempt = ref(0)
  watch([source, attempt], async ([value], previous, on_cleanup) => {
    let stale = false
    on_cleanup(() => { stale = true })
    error.value = ''
    if (!keep) data.value = null
    if (value == null) { loading.value = false; return }
    loading.value = true
    try {
      const result = await request(value)
      if (!stale) data.value = result
    } catch (e) {
      if (!stale) {
        data.value = null
        error.value = e.detail?.[0]?.msg || e.message
      }
    } finally {
      if (!stale) loading.value = false
    }
  }, { immediate: true })
  return { data, loading, error, retry: () => attempt.value++ }
}
