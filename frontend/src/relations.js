import { computed } from 'vue'
import { getSnapshot, getTypes } from './api'
import { use_query } from './analysis'

export const labels = { weak: '克制', resist: '抵抗', neutral: '中性' }
export const symbols = { weak: '▲', resist: '▼', neutral: '·' }

export function use_snapshot(enabled) {
  const { data, error, retry } = use_query(enabled, async () => {
    const [snapshot, types] = await Promise.all([getSnapshot(), getTypes()])
    const index = new Map(snapshot.cells.map(c => [c.attack_type_id * 100 + c.defense_type_id, c.relation]))
    if (types.length !== 18 || types.some(a => types.some(d => !index.has(a.id * 100 + d.id)))) {
      throw new Error('属性字典与课设快照不一致')
    }
    return { ...snapshot, types, index }
  })
  const types = computed(() => data.value?.types || [])
  const type = id => types.value.find(t => t.id === Number(id))
  const relation = (a, d) => data.value?.index.get(a * 100 + d)
  function groups(id, defending) {
    return Object.keys(labels).map(key => ({
      key,
      title: (defending
        ? { weak: '弱点', resist: '可抵抗', neutral: '中性' }
        : { weak: '克制', resist: '被抵抗', neutral: '中性' })[key],
      items: types.value.filter(t => (defending ? relation(t.id, id) : relation(id, t.id)) === key),
    }))
  }
  return { data, error, retry, types, type, relation, groups }
}
