import { reactive } from 'vue'

export function filters() {
  return { type_ids: [], type_mode: 'any', leader_scope: 'all', learn_scope: 'all', stat_min: '', stat_max: '', stat_floors: {} }
}

export function filter_body(values) {
  const body = { ...values }
  for (const key of ['stat_min', 'stat_max']) if (body[key] === '') body[key] = null
  body.stat_floors = Object.fromEntries(Object.entries(values.stat_floors).filter(([,v]) => v !== ''))
  return body
}
export const lesson = l => ({ pool: '技能池 · 等级未知', stone: '技能石', level: 'Lv.' + l.level }[l.method])
export const category = { physical: '物攻', magic: '魔攻', status: '变化', defense: '防御' }

// 在本标签页从档案返回时沿用查询草稿和已提交的条件。
export const counterDraft = reactive({ restrictions: filters(), limited: false, submitted: null })
export const combo = reactive({ include: [], exclude: [], mode: 'all', k: 1, filters: filters(), submitted: null })
