<script setup>
import KingdomHorizon from './KingdomHorizon.vue'
defineProps({ scene: String })
</script>

<template>
  <div class="paper" :class="scene" aria-hidden="true">
    <svg v-for="side in ['left', 'right']" :key="side" viewBox="0 0 150 640"
      fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
      <g class="star-map">
        <circle cx="-25" cy="184" r="134" />
        <circle cx="-25" cy="184" r="124" stroke-dasharray="2 9" />
        <path d="M-12 220L40 172L66 189L79 134L40 172L25 95L95 57M-8 562L55 498L38 441L91 408" />
        <g fill="currentColor">
          <circle cx="40" cy="172" r="4"/><circle cx="79" cy="134" r="5"/>
          <circle cx="66" cy="189" r="2"/><circle cx="25" cy="95" r="3"/>
          <circle cx="55" cy="498" r="5"/><circle cx="38" cy="441" r="3"/>
        </g>
      </g>
      <g class="cloud-bank">
        <path fill="white" d="M-10 119Q3 83 30 98C35 53 99 60 96 106Q126 104 132 133H-10
          M-6 425Q11 413 28 426C38 388 94 400 86 444Q124 434 137 465H-6" />
        <path d="M5 142H92M43 153H65M0 478H56M8 495H37M-8 578Q53 580 57 556T39 548Q31 560 45 561M-8 592Q87 592 91 555" />
      </g>
      <g class="sprig">
        <path d="M-10 35Q80 121 48 213M-8 620Q74 555 71 421" />
        <path fill="currentColor" opacity=".65" d="M41 121Q24 56 54 36Q73 89 41 121
          M54 146Q77 94 108 104Q90 146 54 146
          M55 170Q11 158 12 126Q43 132 55 170
          M69 464Q23 435 40 402Q73 431 69 464
          M60 510Q71 456 113 459Q104 494 60 510
          M44 548Q6 519 16 485Q52 510 44 548
          M21 584Q65 538 100 557Q80 591 21 584" />
        <path class="blossom" fill="white" d="M47 214C13 182 12 239 40 225C31 266 82 245 57 224C98 224 68 186 47 214Z" />
      </g>
      <path class="stars" fill="#ffd271" stroke="none" d="M68 265Q70 281 81 282Q69 284 68 300Q66 284 55 282Q66 281 68 265
        M29 333Q30 344 38 345Q30 346 29 357Q27 346 20 345Q28 344 29 333" />
    </svg>
    <KingdomHorizon :scene="scene"/>
  </div>
</template>

<style scoped>
.paper {
  --wash: #ade1ff; --foot: #fff2d6; color: #75b9e4;
  position: fixed; inset: 0; z-index: -1; pointer-events: none; overflow: hidden;
  background: radial-gradient(ellipse 54% 90% at 50% 42%, #fffef7 15%, transparent),
    linear-gradient(162deg, var(--wash), #fbfaf3 68%, var(--foot));
}
/* 固定 SVG 结构，换页时仅按地点切换图案。 */
.paper:not(.sprites) .cloud-bank, .paper:not(.moves, .research) .star-map,
.paper:not(.egg, .sprite) .sprig, .paper:not(.egg) .blossom { display: none; }
.sprite { --wash: #cef0dd; --foot: #d1eff5; color: #6fba96; }
.egg { --wash: #ffedbc; --foot: #e0f3cb; color: #a9be62; }
.research { --wash: #b8c9f7; --foot: #fce0cb; color: #9174bd; }
.moves { --wash: #c1b6ea; --foot: #dceaff; color: #9981d1; }
.paper::after {
  content: ""; position: absolute; inset: 0; opacity: .065;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='150' height='150'%3E%3Cfilter id='grain'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.84' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Cpath fill='%23000' filter='url(%23grain)' d='M0 0h150v150H0z'/%3E%3C/svg%3E");
}
.paper > svg { position: absolute; width: clamp(110px, (100vw - var(--max)) / 2, 200px); top: 18%; left: 0; opacity: .48; }
.paper > svg + svg { left: auto; right: 0; top: 36%; transform: scaleX(-1); }
@media (max-width: 1140px) {
  .paper > svg { opacity: .25; width: 86px; top: 42%; }
  .paper > svg + svg { top: 60%; }
}

/* 与横幅共用风铃开关。只让页边插画活动，内容层不参与。 */
.wind .cloud-bank { animation: float-cloud 13s ease-in-out alternate infinite; }
.wind .sprig { transform-origin: left center; animation: sway 6s ease-in-out alternate infinite; }
.wind .star-map { animation: shimmer 8s ease-in-out alternate infinite; }
.wind .stars { animation: shimmer 4s ease-in-out alternate infinite; }
.wind svg + svg > .stars, .wind svg + svg > g { animation-delay: -5s; }
.demo.wind .cloud-bank { animation-duration: 8s; }
.demo.wind .stars { animation-duration: 2.8s; }
.demo.wind .paper > svg { opacity:.58; }
.paper > svg { opacity:.3; }
.paper.sprites > svg { top:20%; }
.paper.sprites > svg + svg { top:32%; }
@media(max-width:1140px){ .paper > svg { opacity:.22; } }
@keyframes float-cloud {
  from { transform: translate(-22px, 0); }
  to { transform: translate(16px, -21px); }
}
@keyframes sway {
  from { transform: rotate(-2deg); }
  to { transform: rotate(2deg); }
}
@keyframes shimmer {
  from { opacity: .28; }
  to { opacity: 1; }
}
</style>
