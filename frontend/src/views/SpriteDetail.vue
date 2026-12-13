<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { habitat } from '../habitats'
import { catalogue_path, unfold_profile } from '../catalogue'
import SceneBreeze from '../components/SceneBreeze.vue'
import { stats as STAT_LABELS, use_query } from '../analysis'
import WeaknessPanel from '../components/WeaknessPanel.vue'
import EvolutionTree from '../components/EvolutionTree.vue'
import StatRadar from '../components/StatRadar.vue'
import CompareButton from '../components/CompareButton.vue'
import { compareSprites, getSprite } from '../api'
import GuideIcon from '../components/GuideIcon.vue'
import Portrait from '../components/Portrait.vue'
import TypeChip from '../components/TypeChip.vue'

const router = useRouter()
const parent = window.history.state?.back
const back_path = /^\/(research|moves|egg)(\?|$)/.test(parent || '') ? parent : catalogue_path()
const back_label = back_path.startsWith('/research') ? '返回研究室' : back_path.startsWith('/moves') ? '返回技能书' : back_path.startsWith('/egg') ? '返回蛋反解' : '返回图鉴'
const profile = ref(null)

function return_to_list(event) {
  if (window.history.state?.back === back_path) {
    event.preventDefault()
    router.back()
  }
}

const props = defineProps({ id: { type: String, required: true } })
const sprite = ref(null)
const loading = ref(false)
const error = ref('')
const tab = ref('level')

const { data: analysis } = use_query(() => props.id, id => compareSprites([id]))
const scale = computed(() => analysis.value?.scale || 300)
const scene = computed(() => habitat(sprite.value?.types[0]?.id))
const moves = computed(() => (sprite.value ? sprite.value.moves[tab.value] : []))

async function load() {
  const id = props.id
  loading.value = true
  error.value = ''
  sprite.value = null
  try {
    const response = await getSprite(id)
    if (id !== props.id) return
    sprite.value = response
    tab.value = sprite.value.moves.level.length ? 'level' : (sprite.value.moves.stone.length ? 'stone' : 'pool')
  } catch (e) {
    if (id === props.id) error.value = e.message
  } finally {
    if (id === props.id) loading.value = false
  }
  await nextTick()
  unfold_profile(profile.value)
}

watch(() => props.id, load, { immediate: true })
</script>

<template>
  <main class="page">
    <div v-if="loading" class="state">加载中…</div>
    <div v-else-if="error" class="state error">{{ error }}</div>

    <template v-else-if="sprite">
      <RouterLink class="back" :to="back_path" @click.capture.left.exact="return_to_list"><GuideIcon name="left" />{{ back_label }}</RouterLink>

      <div ref="profile" class="profile panel">
        <div class="profile-art" :data-habitat="scene">
          <SceneBreeze :scene="scene" />
          <Portrait :slug="sprite.name" :name="sprite.display_name" :size="196" />
        </div>
        <div class="identity">
          <h1>
            {{ sprite.display_name.split('（')[0] }}<span v-if="sprite.display_name.includes('（')" class="form-title">{{ sprite.display_name.slice(sprite.display_name.indexOf('（')) }}</span>
            <small v-if="sprite.handbook_no" class="muted">#{{ sprite.handbook_no }}</small>
          </h1>
          <div class="type-row">
            <TypeChip v-for="t in sprite.types" :key="t.id" :type="t" />
            <span v-if="sprite.is_leader_form" class="badge none">首领形态</span>
            <span v-if="!sprite.implemented" class="badge none">未实装</span>
          </div>
          <p class="muted">家族 <b>{{ sprite.family.name }}</b></p>
          <div class="medals">
            <span class="badge big"><GuideIcon name="star" />大块头 ≥ {{ sprite.medal.big_min ?? '—' }} kg</span>
            <span class="badge small"><GuideIcon name="star" />小不点 ≤ {{ sprite.medal.small_max ?? '—' }} kg</span>
          </div>
          <CompareButton :id="sprite.id" />
        </div>
        <div class="profile-radar">
          <StatRadar v-if="sprite.stats.total" :items="[{...sprite, stat_total: sprite.stats.total}]" :scale="scale"/>
          <small v-if="sprite.stats.total">六维能力 · 0–{{ scale }}{{ scale>300 ? '（扩展刻度）' : '' }}</small>
          <p v-else>种族值暂缺，暂不参与排名</p>
        </div>
        <section class="stats">
          <h2>种族值 <span>总和 {{ sprite.stats.total }}</span></h2>
          <div v-for="([key, label], index) in STAT_LABELS" :style="{ '--step': index }" :key="key" class="stat">
            <span>{{ label }}</span>
            <span class="bar"><i :style="{ width: Math.min(100, sprite.stats[key] * 100 / scale) + '%' }" /></span>
            <b>{{ sprite.stats[key] }}</b>
          </div>
        </section>
      </div>

      <WeaknessPanel :id="sprite.id"/>
      <EvolutionTree :sprite="sprite" :key="sprite.id" />

      <h2>技能学习面</h2>
      <div class="panel">
        <div class="tabs">
          <button v-for="(label, key) in { level: '升级学习', stone: '技能石', pool: '等级未知' }"
            :key="key" :aria-pressed="tab === key" @click="tab = key">
            {{ label }} ({{ sprite.moves[key].length }})
          </button>
        </div>
        <div v-if="moves.length" class="table-wrap" tabindex="0" role="region" aria-label="技能列表">
          <table class="move-details">
            <thead>
              <tr>
                <th v-if="tab === 'level'" class="num">等级</th>
                <th>技能</th><th>属性</th><th>分类</th>
                <th class="num">耗能</th><th class="num">威力</th><th>效果</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="m in moves" :key="m.id">
                <td v-if="tab === 'level'" class="num" data-label="等级">{{ m.level ?? '—' }}</td>
                <td class="move-name">{{ m.name }}</td>
                <td><TypeChip :type="m.type" /></td>
                <td>{{ { physical: '物攻', magic: '魔攻', status: '变化', defense: '防御' }[m.category] }}</td>
                <td class="num" data-label="耗能">{{ m.cost }}</td>
                <td class="num" data-label="威力">{{ m.power ?? '—' }}</td>
                <td class="muted">{{ m.effect_desc }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else class="muted">这一组没有技能</div>
      </div>
    </template>
  </main>
</template>
