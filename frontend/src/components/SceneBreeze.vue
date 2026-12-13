<script setup>
import { onMounted, onUnmounted, ref } from 'vue'

defineProps({ scene: { type: String, required: true } })

const layer = ref(null)
const visible = ref(false)
let observer
onMounted(() => {
  observer = new IntersectionObserver(([entry]) => { visible.value = entry.isIntersecting })
  // 关闭风铃时动效层不参与布局，始终观察仍然可见的插画容器。
  observer.observe(layer.value.parentElement)
})
onUnmounted(() => observer?.disconnect())
</script>

<template>
  <div ref="layer" class="breeze" :class="{ visible }" aria-hidden="true">
    <i v-for="n in 7" :key="n" :style="{ '--n': n }" />
    <slot />
    <svg v-if="scene==='academy'" class="post" viewBox="0 0 126 60" stroke-linejoin="round">
      <g v-for="side in [1,-1]" :key="side" :transform="side===1?'':'translate(126 0) scale(-1 1)'">
        <path class="wing" d="M47 27Q21 20 3 3 4 20 19 26L10 25Q13 36 27 37L21 40Q26 48 48 44Z"
          fill="#fffdf1" stroke="#9cbcd4" stroke-width="2"/>
      </g>
      <rect x="39" y="18" width="48" height="34" rx="4" fill="#fff6d0" stroke="#bf8948" stroke-width="2"/>
      <path d="M40 50 63 31 86 50M40 20 63 38 86 20" stroke="#dca15b" stroke-width="2" fill="#fff8de"/>
      <circle cx="63" cy="36" r="7" fill="#dc6951" stroke="#fdc151" stroke-width="2"/>
      <path fill="#fff7ab" d="m63 30 2 5 4 1-4 1-2 5-2-5-4-1 4-1Z"/>
    </svg>
    <svg v-if="scene==='egg'" class="butterfly" viewBox="0 0 60 50">
      <path fill="none" stroke="#996533" stroke-width="2" d="M30 42V18L24 9m6 9 7-9"/>
      <g v-for="side in [1,-1]" :key="side" :transform="side===1?'':'translate(60 0) scale(-1 1)'">
        <path class="wing" d="M30 28Q25 7 5 4-4 23 16 29 3 37 15 45 24 48 30 36Z" fill="#ffbd58" stroke="#ae6f34" stroke-width="2"/>
        <circle class="wing" cx="13" cy="16" r="5" fill="#fff4ad"/>
      </g>
    </svg>
    <svg v-if="scene==='book'" class="quill" viewBox="0 0 56 76">
      <path fill="#fff6d6" stroke="#dcac56" stroke-width="1.6" d="M8 65Q3 45 17 28L20 38 21 23Q29 10 53 2L47 27 36 31 45 32Q43 44 31 49L22 50 27 53Z"/>
      <path stroke="#cc8e33" stroke-width="2" fill="none" d="M2 74Q18 36 44 14"/>
      <path stroke="#ffd578" stroke-width="4" d="m6 64 5 3"/>
    </svg>
    <template v-if="scene === 'academy' || scene === 'wind'">
      <svg v-for="n in 2" :key="'cloud' + n" class="cloud" :class="{ far: n === 2 }" viewBox="0 0 210 50">
        <path fill="#faffff" d="M0 41Q11 36 29 37Q34 23 51 27Q61 10 82 18C94-3 132-1 139 22Q158 15 166 32Q198 32 210 41Q110 51 0 41Z"/>
        <path fill="#b3ddfb" opacity=".6" d="M17 42Q40 31 63 37Q72 25 83 27Q87 32 107 33Q156 44 190 40Q114 52 17 42Z"/>
      </svg>
      <svg v-if="scene === 'academy'" class="trail" viewBox="0 0 440 106" fill="none" stroke-linecap="round">
        <path id="sky-arc" d="M10 95C130 4 260 107 427 14" pathLength="1" />
        <use href="#sky-arc" stroke="#fbbb40" stroke-width="5" opacity=".52" />
        <use href="#sky-arc" stroke="#fff7b7" stroke-width="2" />
        <use href="#sky-arc" class="tip" stroke="white" stroke-width="7" />
        <path class="flare" fill="#fffbd0" d="M427 0Q429 12 440 14Q429 15 427 28Q425 15 414 14Q425 12 427 0"/>
      </svg>
    </template>
    <svg v-if="scene === 'wind'" class="gust" viewBox="0 0 300 120" fill="none" stroke="#fff" stroke-width="2">
      <path pathLength="1" d="M-20 61Q30 37 66 65T140 65C170 34 218 114 340 16"/>
      <path pathLength="1" d="M0 78Q40 57 66 78T144 79Q184 64 210 79T310 50"/>
    </svg>
    <template v-if="['academy', 'grass', 'wind', 'egg'].includes(scene)">
      <span v-for="n in 3" :key="'leaf' + n" class="leaf" :class="'leaf-' + n">
        <svg viewBox="0 0 30 20">
          <path fill="currentColor" d="M2 16C6 1 17 4 29 1Q21 22 2 16Z" />
          <path fill="none" stroke="#728637" stroke-width="1.2" d="M0 19Q6 16 23 7" />
          <path fill="#fffdc6" opacity=".54" d="M4 15Q10 5 26 4Q12 10 4 15"/>
        </svg>
      </span>
    </template>
    <div v-if="scene === 'book'" class="atlas">
      <div class="book-glow" />
      <svg viewBox="0 0 100 100" stroke="#fff0a2" fill="none">
        <circle cx="50" cy="50" r="45" stroke-dasharray="1 3.04" stroke-width="3" />
        <circle cx="50" cy="50" r="41" />
        <path d="M50 4 61 39 96 50 61 61 50 96 39 61 4 50 39 39Z" />
        <path d="M50 15 80 67 20 67ZM50 85 20 33 80 33Z" />
        <circle cx="50" cy="9" r="3" fill="#fffadc" />
      </svg>
      <span v-for="n in 3" :key="n" :style="{ '--n': n }" />
    </div>
    <div class="shimmer-dust">
      <b v-for="n in 6" :key="n" :style="{ '--n': n }" />
    </div>
  </div>
</template>

<style>
.breeze {
  position: absolute; inset: 0; container-type: size; overflow: hidden; border-radius: inherit; pointer-events: none;
}
.breeze i, .atlas span {
  position: absolute; top: 24%; left: 46%; width: 13px; aspect-ratio: 1;
  background: radial-gradient(white 24%, #ffe490);
  clip-path: polygon(50% 0,62% 36%,100% 50%,62% 61%,50% 100%,38% 61%,0 50%,38% 36%);
  animation: glint calc(6s + var(--n) * .75s) ease-in-out infinite;
}
.breeze i:nth-child(2) { top: 14%; left: 67%; width: 9px; }
.breeze i:nth-child(3) { top: 32%; left: 85%; }
.breeze i:nth-child(4) { top: 64%; left: 40%; width: 8px; }
.breeze i:nth-child(5) { top: 76%; left: 92%; width: 17px; }
.breeze i:nth-child(6) { top: 56%; left: 56%; }
.breeze i:nth-child(7) { top: 42%; left: 75%; width: 8px; }
.landscape .breeze::before {
  content: ""; position: absolute; inset: 0;
  background: radial-gradient(ellipse 22% 23% at 49% 18%, #ffffff91, transparent),
    radial-gradient(ellipse 17% 14% at 62% 23%, #fff9, transparent),
    radial-gradient(ellipse 24% 35% at 51% 97%, #477fbf38, transparent);
  animation: cloud-pass 28s ease-in-out alternate infinite;
}
.profile-art .breeze i:nth-child(1) { left: 12%; }
.profile-art .breeze i:nth-child(4) { left: 18%; }
[data-habitat="water"] .breeze::before, [data-habitat="water"] .breeze::after {
  content: ""; position: absolute; top: 84%; left: 10%; width: 27%; height: 4%;
  border: 2px solid white; border-radius: 50%; animation: ripple 9s ease-out infinite;
}
[data-habitat="water"] .breeze::after { left: 65%; top: 74%; animation-delay: -4s; }
.egg .breeze i, .profile-art:not([data-habitat="moon"], [data-habitat="crystal"]) .breeze i {
  clip-path: none; border-radius: 50%; box-shadow: 0 0 8px 3px #ffed92;
  width: 6px; animation: pollen calc(7s + var(--n) * 1s) ease-in-out infinite;
}
.breeze.visible i:nth-child(n) { animation-delay: calc(-4.6s * var(--n)); }
.breeze:not(.visible), .world:not(.wind) .breeze { display: none; }
@keyframes glint {
  0%, 52%, 100% { opacity: 0; transform: scale(.35); }
  72% { opacity: 1; transform: scale(1.1); }
}
@keyframes ripple {
  0% { transform: scale(.2); opacity: 0; }
  10% { opacity: .85; }
  48%, 100% { transform: scale(1.75); opacity: 0; }
}
@keyframes pollen {
  0% { transform: translate(-12px, 44px); opacity: 0; }
  36% { opacity: .9; }
  78%, 100% { transform: translate(24px, -48px); opacity: 0; }
}
@keyframes cloud-pass {
  from { transform: translateX(-18%); }
  to { transform: translateX(35%); }
}
@media (max-width: 560px) {
  .breeze i:nth-child(n+5) { display: none; }
}

/* 云和树叶在横幅自身的宽高内移动，窄屏不遮挡搜索和标题。 */
.cloud {
  position: absolute; left: 30%; top: 3%; width: clamp(100px, 15%, 240px);
  opacity: .67; filter: blur(.8px); animation: cloud-drift 23s ease-in-out infinite alternate;
}
.cloud.far {
  top: 18%; left: 48%; width: 11%; opacity: .49;
  animation-duration: 34s; animation-delay: -27s;
}
@keyframes cloud-drift {
  from { transform: translateX(0); }
  to { transform: translateX(32cqw); }
}
.trail {
  position: absolute; width: 38%; top: 1%; right: 7%;
  filter: drop-shadow(0 0 4px #ffdc61);
}
.trail use {
  stroke-dasharray: .19 1.1;
  animation: trace 10s cubic-bezier(.33,.06,.36,.92) -1.2s infinite;
}
.trail .tip { stroke-dasharray: 0 .182 .008 1.1; }
.trail .flare { animation: flare 10s linear -1.2s infinite; }
@keyframes trace {
  0%, 18%, 100% { opacity: 0; }
  4%, 14% { opacity: 1; }
  0% { stroke-dashoffset: .2; }
  18%, 100% { stroke-dashoffset: -1; }
}
@keyframes flare {
  0%, 14%, 22%, 100% { opacity: 0; }
  17% { opacity: 1; }
}
.leaf {
  position: absolute; width: clamp(15px, 1.65vw, 27px); color: #90c333;
  left: 28%; top: -8%; animation: leaf-drift 11s -4s linear infinite;
}
.leaf svg { display: block; width: 100%; animation: flutter 2.6s ease-in-out alternate infinite; }
.leaf-2 { left: 56%; color: #edbd3c; width: 17px; animation-delay: -8.2s; }
.leaf-3 { left: 77%; color: #acd441; animation-delay: -.7s; }
.leaf-2 svg { animation-duration: 1.8s; }
.leaf-3 svg { animation-delay: -2s; }
@keyframes leaf-drift {
  0%, 88%, 100% { opacity: 0; }
  10%, 68% { opacity: .95; }
  0% { transform: translate(0, 0) rotate(12deg); }
  22% { transform: translate(6cqw, 19cqh) rotate(85deg); }
  40% { transform: translate(9cqw, 48cqh) rotate(156deg); }
  57% { transform: translate(14cqw, 54cqh) rotate(205deg); }
  88%, 100% { transform: translate(22cqw, 98cqh) rotate(340deg); }
}
@keyframes flutter {
  from { transform: rotate(-30deg) scaleY(1); }
  to { transform: rotate(28deg) scaleY(-.65); }
}
.profile-art .leaf { left: 0; width: 16px; }
.profile-art .leaf-2 { left: 66%; }
.profile-art .leaf-3 { display: none; }
[data-habitat="moon"] .breeze i:nth-child(odd) {
  width: 5px; clip-path: none; border-radius: 50%; box-shadow: 0 0 9px 4px #ffe579;
  animation-name: pollen;
}
@media (max-width: 740px) {
  .landscape .cloud.far, .leaf-2 { display: none; }
  .trail { width: 53%; right: 4%; }
  .landscape .leaf-1 { left: 43%; }
  .landscape .leaf-3 { left: 71%; }
}

/* 温室的光束和书房的星图跟随各自插画的位置裁切。 */
.egg .breeze::before {
  content: ""; position: absolute; inset: -24% -8% -24% 54%;
  background: linear-gradient(121deg, transparent 22%, #fff9bc9c 25%, transparent 35%,
    #fffce1ab 37%, transparent 40%, transparent 52%, #fffbc376 56%, transparent 69%);
  animation: sunlight 9s ease-in-out alternate infinite;
}
@keyframes sunlight {
  from { opacity: .42; transform: translateX(-5%); }
  to { opacity: .96; transform: translateX(9%); }
}
.atlas {
  position: absolute; right: 0; top: 52%; transform: translateY(-52%);
  width: 68%; aspect-ratio: 3;
}
.atlas svg {
  position: absolute; width: 24%; top: -11%; right: 3%; opacity: .63;
  animation: orbit 38s linear infinite;
}
@keyframes orbit { to { transform: rotate(360deg); } }
.atlas span {
  top: 48%; left: 74%; width: 2.3%; animation: rise 6s ease-out calc(var(--n) * -2s) infinite;
}
.atlas span:nth-of-type(2) { left: 71%; --drift: -4cqw; }
.atlas span:nth-of-type(3) { left: 77%; --drift: 4cqw; }
@keyframes rise {
  0% { transform: scale(.3); opacity: 0; }
  26% { opacity: 1; }
  86%, 100% { transform: translate(var(--drift, 1cqw), -38cqh) rotate(80deg); opacity: 0; }
}
@media (max-width: 960px) {
  .atlas { width: auto; height: 100%; }
}
@media (max-width: 560px) {
  .atlas { right: -44px; }
}

/* 每个取景地的光线只作用在背景层。 */
.profile-art:not([data-habitat="water"], [data-habitat="wind"]) .breeze::before {
  content: ""; position: absolute; inset: -15%;
  animation: var(--light, through-trees) 8s ease-in-out alternate infinite;
}
[data-habitat="grass"] .breeze::before {
  background: radial-gradient(ellipse 24% 12% at 25% 65%, #164c273b, transparent),
    radial-gradient(circle at 28% 26%, #fffed8b3, transparent 24%),
    linear-gradient(119deg, transparent 26%, #fffabe91 32%, transparent 39%, #fff8ae68 44%, transparent 56%);
}
[data-habitat="rock"] .breeze::before {
  background: linear-gradient(126deg, transparent 30%, #ffdf85a8 43%, transparent 63%);
}
[data-habitat="crystal"] .breeze::before {
  background: linear-gradient(66deg, transparent 34%, #a7fffc94 43%, #fffdf6af 45%, #fdaeff7a 50%, transparent 54%);
}
[data-habitat="moon"] .breeze::before {
  background: radial-gradient(circle at 54% 25%, #fffdea, #fcd9ff6e 10%, transparent 31%);
  --light: moonlight;
}
[data-habitat="water"] .breeze {
  background: radial-gradient(ellipse 28% 4% at 17% 86%, #feffc4a6, transparent),
    radial-gradient(ellipse 30% 4% at 86% 77%, #bef9ffc7, transparent);
}
[data-habitat="wind"] .cloud { left: -30%; width: 64%; top: 6%; animation-duration: 14s; }
[data-habitat="wind"] .far { left: 39%; width: 52%; top: 24%; animation-duration: 9s; }
.gust { position: absolute; top: 10%; width: 100%; stroke-dasharray: .33 1.4; animation: trace 9s linear -1s infinite; }
.gust path + path { transform: translateX(-32px); }
.egg .leaf { left: 49%; color: #f9ae9c; width: 18px; animation-duration: 13s; }
.egg .leaf-2 { left: 66%; color: #ffc14b; }
.egg .leaf-3 { left: 78%; color: #fff2c6; }
.egg .leaf path:nth-child(2) { display: none; }
.book-glow {
  position: absolute; width: 28%; height: 52%; left: 60%; top: 18%;
  background: radial-gradient(ellipse, #ffffd5aa, #ffd45f4a 38%, transparent 66%);
  animation: moonlight 6s ease-in-out alternate infinite;
}
@keyframes through-trees {
  from { opacity: .4; transform: translate(-11%, 3%) rotate(-3deg); }
  to { opacity: 1; transform: translate(10%, -3%) rotate(5deg); }
}
@keyframes moonlight {
  from { opacity: .22; transform: scale(.86); }
  to { opacity: .94; transform: scale(1.12); }
}

/* 演示时加强景深，保持精灵、文字和控件静止。 */
.shimmer-dust { display: none; }
.demo .shimmer-dust { display: block; position: absolute; inset: 0 0 0 39%; }
.demo .profile-art .shimmer-dust { left: 0; }
.shimmer-dust b {
  position: absolute; left: calc(14% * var(--n)); top: 64%; width: 6px; height: 6px;
  border-radius: 50%; background: white; box-shadow: 0 0 5px 2px #ffe587, 0 0 13px 5px #ffb52a6b;
  animation: dust calc(4s + .37s * var(--n)) ease-in-out calc(-2.3s * var(--n)) infinite;
}
.shimmer-dust b:nth-child(even) { top: 41%; }
@keyframes dust {
  0% { opacity: 0; transform: translate(-2cqw, 24cqh) scale(.3); }
  35%, 57% { opacity: 1; }
  100% { opacity: 0; transform: translate(3cqw, -35cqh) scale(.6); }
}
.demo .breeze i { animation-duration: calc(3s + var(--n) * .5s); }
.demo .breeze .leaf { animation-duration: 7s; }
.demo .landscape .cloud { animation-duration: 14s; }
.demo .landscape .cloud.far { animation-duration: 21s; }
.demo .trail use, .demo .trail .flare { animation-duration: 6.5s; }
.demo .atlas svg { animation-duration: 23s; }
.demo .breeze.visible::before, .demo .breeze.visible::after { animation-duration: 5s; }
@media (max-width: 740px) {
  .egg .leaf-1 { left: 55%; }
  .shimmer-dust b:nth-child(even) { display: none; }
}
.post,.butterfly,.quill { position:absolute; filter:drop-shadow(0 3px 4px #67471b40); }
.post { width:clamp(46px,5vw,88px); top:9%; left:39%; animation:deliver 19s -2s ease-in-out infinite; }
.post .wing { transform-origin:46px 35px; animation:beat .7s ease-in-out alternate infinite; }
.butterfly { width:clamp(22px,2.6vw,40px); left:54%; top:34%; animation:flit 10s -3s ease-in-out alternate infinite; }
.butterfly .wing { transform-origin:30px 32px; animation:beat .42s ease-in-out alternate infinite; }
.quill { width:clamp(23px,3vw,56px); top:24%; left:46%; animation:dip 7s ease-in-out infinite; }
.demo .post { animation-duration:11s; }
@keyframes deliver {
  0% { transform:translate(-15cqw,2cqh) rotate(-16deg); opacity:0; }
  9%,52% { opacity:1; }
  19% { transform:translate(1cqw,-4cqh) rotate(9deg); }
  37% { transform:translate(19cqw,8cqh) rotate(-12deg); }
  63%,100% { transform:translate(48cqw,-15cqh) rotate(-12deg); opacity:0; }
}
@keyframes beat { 100% { transform:scaleY(.36) rotate(-12deg); } }
@keyframes flit {
  0% { transform:translate(-7cqw,9cqh) rotate(-18deg); }
  34% { transform:translate(0,-14cqh) rotate(16deg); }
  76% { transform:translate(9cqw,11cqh) rotate(22deg); }
  100% { transform:translate(15cqw,-4cqh) rotate(-14deg); }
}
@keyframes dip {
  0%,100% { transform:translateY(6px) rotate(-6deg); }
  43% { transform:translate(8px,-14px) rotate(12deg); }
  64%,77% { transform:translate(14px,1px) rotate(-4deg); }
}
@media(max-width:740px){
  .post { left:62%; top:5%; }
  .butterfly,.quill { left:62%; top:16%; }
  .quill { width:19px; }
}
</style>
