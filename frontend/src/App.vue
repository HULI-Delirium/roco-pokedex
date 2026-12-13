<script setup>
import { computed, onUnmounted, provide, readonly, ref, watch } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import StarGate from './components/StarGate.vue'
import DemoOpening from './components/DemoOpening.vue'
import StoryPaper from './components/StoryPaper.vue'
import GuideIcon from './components/GuideIcon.vue'

const route = useRoute()
const rank = key => ({ egg: 1, moves: 2, research: 3 }[key] || 0)
const section = computed(() => rank(route.name))

const motion = matchMedia('(prefers-reduced-motion: reduce)')
const reduced = ref(motion.matches)
const visible = ref(!document.hidden)
// 两种系统偏好分别记录，普通模式的旧设置不会自动开启减弱模式下的动效。
function breeze_preference(key, fallback) {
  try {
    const saved = localStorage.getItem(key)
    if (saved === 'on' || saved === 'off') return saved === 'on'
  } catch { /* 隐私模式 */ }
  return fallback
}

const preferences = ref({
  'roco.breeze': breeze_preference('roco.breeze', true),
  'roco.breeze.reduced': breeze_preference('roco.breeze.reduced', false),
})
const preference_key = computed(() => reduced.value ? 'roco.breeze.reduced' : 'roco.breeze')
// 演示暂时接管风铃，退出时保留原来的日常偏好。
const demo = ref(false)
provide('demo', readonly(demo))
const menu = ref(false)
const opening = ref(0)
const menu_button = ref(null)
try {
  demo.value = !reduced.value && sessionStorage.getItem('roco.demo') === 'on'
} catch { /* 当前页面仍可演示 */ }

function present(start) {
  menu.value = false
  demo.value = start
  opening.value = start ? opening.value + 1 : 0
  try { sessionStorage.setItem('roco.demo', start ? 'on' : 'off') } catch { /* 仅本次生效 */ }
}
function close_menu(event) {
  if (!event.target.closest('.demo-controls')) menu.value = false
}
function escape(event) {
  if (event.key !== 'Escape') return
  if (menu.value) menu_button.value?.focus()
  present(false)
}
watch(() => route.path, () => { opening.value = 0 })
watch(() => route.fullPath, () => { menu.value = false })

const wind = computed(() => demo.value || preferences.value[preference_key.value])
const hint = computed(() => demo.value ? '退出演示并暂停环境动效' : wind.value ? '暂停环境动效' : '开启环境动效')

function toggle_wind() {
  const key = preference_key.value
  const enabled = !wind.value
  if (demo.value) present(false)
  preferences.value[key] = enabled
  try { localStorage.setItem(key, enabled ? 'on' : 'off') } catch { /* 仅本次生效 */ }
}
function update_motion() {
  reduced.value = motion.matches
  // 系统偏好只影响当前播放。刷新期间的短暂媒体变化不应改写用户的会话选择。
  if (reduced.value && demo.value) {
    demo.value = false
    opening.value = 0
    menu.value = false
  }
}
function update_visibility() {
  visible.value = !document.hidden
  if (document.hidden) opening.value = 0
}
document.addEventListener('pointerdown', close_menu)
document.addEventListener('focusin', close_menu)
document.addEventListener('keydown', escape)
motion.addEventListener('change', update_motion)
document.addEventListener('visibilitychange', update_visibility)
onUnmounted(() => {
  document.removeEventListener('pointerdown', close_menu)
  document.removeEventListener('focusin', close_menu)
  document.removeEventListener('keydown', escape)
  motion.removeEventListener('change', update_motion)
  document.removeEventListener('visibilitychange', update_visibility)
})
</script>

<template>
  <div class="world" :class="{ wind: wind && visible, demo, opening }">
    <StoryPaper :scene="route.name" />
    <header class="app-header">
      <div class="inner">
        <RouterLink to="/" class="brand">
          <svg viewBox="0 0 56 48" width="50" height="44" aria-hidden="true">
            <path fill="#2062ac" d="M3 14Q15 11 28 18Q41 11 53 14L51 40Q40 38 28 45Q16 38 5 40Z"/>
            <path fill="#fff2ba" stroke="#278bdd" stroke-width="2" stroke-linejoin="round"
              d="M28 40Q20 34 8 35L6 10Q20 10 28 18Q36 10 50 10L48 35Q36 34 28 40Z"/>
            <path fill="#49aff3" d="M12 16Q20 17 26 22V35Q19 30 13 31ZM30 22Q36 17 44 16L43 31Q36 30 30 35Z"/>
            <path fill="#ffbf36" stroke="#fff" stroke-width="1.6" d="M28 0Q30 12 40 13Q30 15 28 26Q26 15 16 13Q26 12 28 0Z"/>
          </svg>
          洛克王国<span>：世界</span>
          <small>精灵数据平台</small>
        </RouterLink>
        <nav class="nav" :style="{ '--index': section }" aria-label="主导航">
          <RouterLink to="/" :class="{ 'in-section': $route.name === 'sprite' }">
            <GuideIcon name="book" />图鉴
          </RouterLink>
          <RouterLink to="/egg"><GuideIcon name="egg" />蛋反解</RouterLink>
          <RouterLink to="/moves"><GuideIcon name="magic" />技能</RouterLink>
          <RouterLink to="/research"><GuideIcon name="scope" />研究室</RouterLink>
        </nav>
        <button class="chime" :title="hint" :aria-label="hint" :aria-pressed="wind" @click="toggle_wind">
          <svg viewBox="0 0 32 36" width="28" height="32" fill="none" stroke="currentColor"
            stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M16 2v4m0 12v5" />
            <path d="M5 18C5 2 27 2 27 18Q16 21 5 18Z" :fill="wind ? '#d4f3ff' : 'none'" />
            <path d="M16 22l6 8-5 3-5-8Z" :fill="wind ? '#ffda78' : 'none'" />
            <path v-if="wind" stroke="#e7a326" d="M18 11v5m-2.5-2.5h5M10 14l1-2" />
            <path v-else d="M3 5l26 24" stroke-width="2.5" />
          </svg>
        </button>
        <div class="demo-controls">
          <button ref="menu_button" class="demo-menu" :aria-expanded="menu" aria-label="演示菜单"
            aria-controls="demo-actions" @click="menu = !menu">
            <GuideIcon :name="demo ? 'star' : 'play'" />
          </button>
          <div id="demo-actions" :class="{ expanded: menu }">
            <button class="play" @click="present(true)">
              <GuideIcon :name="demo ? 'reset' : 'play'" />{{ demo ? '重播' : '演示' }}
            </button>
            <button v-if="demo" class="exit" title="退出演示 (Esc)" @click="present(false)">退出</button>
          </div>
        </div>
      </div>
    </header>
    <DemoOpening v-if="opening" :key="opening" @finish="opening = 0" />
    <StarGate :enabled="wind && visible" :demo="demo" />
    <RouterView />
  </div>
</template>
