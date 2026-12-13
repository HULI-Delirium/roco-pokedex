<script setup>
import { nextTick, onUnmounted, shallowRef, watch } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({ enabled: Boolean, demo: Boolean })
const router = useRouter()
const gate = shallowRef(null)
const origins = new Map()
let position = history.state?.position
let click
let active
let pending

function remember(event) {
  const anchor = event.target.closest('a[href]')
  if (!anchor || anchor.pathname === location.pathname || event.button || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return
  const rect = anchor.getBoundingClientRect()
  click = {
    path: anchor.pathname, time: performance.now(),
    x: event.detail ? event.clientX : rect.left + rect.width / 2,
    y: event.detail ? event.clientY : rect.top + rect.height / 2,
  }
}

function stop() {
  pending?.finish()
  pending = null
  active?.skipTransition()
  active = null
  gate.value = null
}

// 只等浏览器获取旧画面。路由完成即放行新画面，不等待数据请求或动画结束。
const remove_before = router.beforeResolve((to, from) => {
  if (to.path === from.path || !from.name) return
  stop()
  if (!props.enabled || document.hidden) return
  const point = click?.path === to.path && performance.now() - click.time < 1500 ? click : null
  click = null
  const travel = { to, point, finish() {} }
  pending = travel
  if (!document.startViewTransition) return
  return new Promise(proceed => {
    const rendered = new Promise(resolve => { travel.finish = resolve })
    try {
      const effect = document.startViewTransition(() => {
        proceed()
        return rendered
      })
      active = effect
      effect.ready.catch(() => proceed())
      effect.finished.then(() => {
        if (active === effect) active = null
      })
    } catch {
      proceed()
    }
  })
})

const remove_after = router.afterEach((to, _from, failure) => {
  const back = history.state?.position < position
  const entry = back ? position : history.state?.position
  if (!failure) position = history.state?.position
  if (pending?.to !== to) return
  if (failure || !props.enabled) return stop()
  const travel = pending
  pending = null
  const point = (back && origins.get(entry)) || travel.point
  const x = Math.round(Math.min(innerWidth, Math.max(0, point?.x ?? innerWidth / 2)))
  const y = Math.round(Math.min(innerHeight, Math.max(0, point?.y ?? innerHeight * .36)))
  if (!back) {
    origins.set(entry, { x, y })
    if (origins.size > 64) origins.delete(origins.keys().next().value)
  }
  const radius = Math.ceil(Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y)))
  const root = document.documentElement.style
  root.setProperty('--gate-x', x + 'px')
  root.setProperty('--gate-y', y + 'px')
  root.setProperty('--reach', radius + 'px')
  root.setProperty('--journey', props.demo ? '1000ms' : '520ms')
  gate.value = { back, scale: radius / 250 }
  nextTick(travel.finish)
})

watch(() => props.enabled, enabled => { if (!enabled) stop() })
document.addEventListener('click', remember, true)
onUnmounted(() => {
  stop()
  remove_before()
  remove_after()
  document.removeEventListener('click', remember, true)
})
</script>

<template>
  <div v-if="gate" class="gateway" :class="{ returning: gate.back }" aria-hidden="true"
    :style="{ '--zoom': gate.scale }" @animationend.self="gate = null">
    <div class="orbit">
      <svg viewBox="-270 -270 540 540" fill="none" stroke="#fff9bd">
        <defs>
          <path id="gate-star" d="M0 -15Q2 -3 10 0Q2 3 0 15Q-2 3 -10 0Q-2 -3 0 -15"
            fill="#fffdef" stroke="#efa42c" stroke-width="1.5"/>
        </defs>
        <circle r="250" stroke="#e5a033" stroke-width="5" opacity=".72"/>
        <circle r="250" stroke-width="2.8"/>
        <circle r="239" stroke="#ffe791" stroke-width="1.5"/>
        <g class="compass">
          <circle r="243" stroke-width="4" stroke-dasharray="1 7" />
          <path v-for="n in 12" :key="n" :transform="'rotate(' + n * 30 + ')'"
            d="M-50 -224Q-12 -232 0 -215Q12 -232 50 -224M0 -219L-6 -231 0 -243 6 -231Z"
            stroke="#ffdf7c" stroke-width="1.6"/>
        </g>
        <g class="halo">
          <g v-for="n in 18" :key="n" :transform="'rotate(' + n * 20 + ')'">
            <path d="M-56 -244Q-22 -250 0 -250" stroke="white" stroke-width="2"/>
            <use href="#gate-star" y="-250" :transform="n % 3 ? 'translate(0 -100) scale(.6)' : ''"/>
          </g>
        </g>
      </svg>
    </div>
    <div class="stardust">
      <i v-for="n in 24" :key="n" :style="{ '--angle': n * 15 + 'deg', '--distance': .22 + (n * 7 % 13) / 20 }" />
    </div>
  </div>
</template>

<style>
/* 页面快照、星环和固定导航分层。只有内容沿圆形边界显露。 */
.app-header { view-transition-name: navigation; }
::view-transition { pointer-events: none; }
::view-transition-group(*) { animation: none; }
::view-transition-old(*), ::view-transition-new(*) { mix-blend-mode: normal; animation: none; }
::view-transition-old(navigation) { display: none; }
::view-transition-group(navigation) { z-index: 3; }
::view-transition-group(gate) { z-index: 2; }
:root:has(.gateway:not(.returning))::view-transition-new(root),
:root:has(.gateway.returning)::view-transition-old(root) {
  animation: iris var(--journey) cubic-bezier(.34,.08,.23,1) both;
}
:root:has(.gateway.returning)::view-transition-old(root) { z-index: 1; animation-direction: reverse; }
@keyframes iris {
  from { clip-path: circle(0 at var(--gate-x) var(--gate-y)); }
  to { clip-path: circle(var(--reach) at var(--gate-x) var(--gate-y)); }
}
.gateway {
  view-transition-name: gate; position: fixed; inset: 0; z-index: 8;
  overflow: hidden; pointer-events: none; contain: strict;
  --way: normal;
  animation: passage var(--journey) linear both;
}
.gateway.returning { --way: reverse; }
@keyframes passage { 0%, 100% { opacity: 0; } 6%, 83% { opacity: 1; } }
.orbit, .stardust { position: absolute; left: var(--gate-x); top: var(--gate-y); }
.orbit {
  width: 540px; height: 540px; margin: -270px;
  background: radial-gradient(closest-side, transparent 64%, #fbdb751c 78%, #ffce5d78 91%, #fff5bfbd 92.6%, #68cfff66 95%, transparent);
  animation: traverse var(--journey) cubic-bezier(.34,.08,.23,1) var(--way) both;
}
.orbit svg { filter: drop-shadow(0 0 3px #ffad32); }
.orbit .compass, .orbit .halo { animation: revolve var(--journey) ease-out var(--way) both; }
.orbit .halo { animation-name: revolve-stars; }
@keyframes traverse { from { transform: scale(0); } to { transform: scale(var(--zoom)); } }
@keyframes revolve { to { transform: rotate(-34deg); } }
@keyframes revolve-stars { to { transform: rotate(57deg); } }
.stardust i {
  position: absolute; width: 22px; height: 22px; margin: -11px;
  background: radial-gradient(white 17%, #ffdb54 40%, #ed8d20);
  clip-path: polygon(50% 0, 60% 39%, 100% 50%, 60% 61%, 50% 100%, 40% 61%, 0 50%, 40% 39%);
  animation: radiate var(--journey) ease-out var(--way) both;
}
@keyframes radiate {
  from { transform: rotate(var(--angle)) translateX(0) scale(.1); }
  40% { opacity: 1; }
  to { transform: rotate(calc(var(--angle) + 26deg)) translateX(calc(var(--distance) * var(--reach))) scale(1.4); opacity: 0; }
}
</style>
