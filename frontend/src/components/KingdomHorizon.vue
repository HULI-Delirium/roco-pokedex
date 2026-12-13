<script setup>
import { computed } from 'vue'
const props = defineProps({ scene: String })
const night = computed(() => ['moves', 'research'].includes(props.scene))
</script>

<template>
  <div class="horizon" :class="{ night, garden: scene === 'egg' }" aria-hidden="true">
    <!-- 以天空、山林和近景三层延续页首的场景，边景随可用页边缩放。 -->
    <svg width="0" height="0" class="palette">
      <defs>
        <linearGradient id="ridge" x2="0%" y2="100%">
          <stop stop-color="var(--hill)"/><stop offset="1" stop-color="var(--mist)"/>
        </linearGradient>
        <linearGradient id="slate">
          <stop stop-color="#98d8ed"/><stop offset=".42" stop-color="var(--tile)"/><stop offset="1" stop-color="#596398"/>
        </linearGradient>
        <linearGradient id="wall">
          <stop stop-color="#fffdf1"/><stop offset=".52" stop-color="#fff1cf"/><stop offset="1" stop-color="#c1aeaa"/>
        </linearGradient>
        <linearGradient id="turf" x2="0%" y2="100%">
          <stop stop-color="var(--lime)"/><stop offset="1" stop-color="var(--pine)"/>
        </linearGradient>
        <g id="fir" fill="var(--pine)">
          <path d="M0 0-2-42-15-32-10-48-19-45-10-65-15-63 0-98 12-65 7-66 18-45 10-48 18-31 3-41 2 0Z"/>
          <path d="M0-97-12-65-7-68-15-48-3-62Z" fill="white" opacity=".32"/>
        </g>
        <g id="spire" stroke-linejoin="round">
          <path fill="url(#wall)" stroke="#c9a575" d="M-17 0v-69h34V0"/>
          <path d="M-21-67Q-7-87 0-125 6-88 21-67Q0-61-21-67Z" fill="url(#slate)" stroke="#5478a1"/>
          <path stroke="#ffe3a0" fill="none" stroke-width="2" d="M-21-67Q0-61 21-67M-12-84Q0-80 12-84"/>
          <path d="M0-129v9" stroke="#ba8540" stroke-width="2"/>
          <circle cy="-121" r="3.3" fill="#ffdf79"/>
          <path d="M-4-39v-11q4-11 8 0v11Z" fill="var(--window)" stroke="#bb8856" stroke-width="1.5"/>
          <path d="M-17-31h34m-34 4h34" stroke="#dfa660" stroke-width="2"/>
        </g>
        <g id="bloom">
          <path d="M0 0q-5 13 2 32M1 24q14-5 14-14Q3 11 1 24M0 17Q-8 4-17 6q4 10 17 11" fill="var(--pine)" stroke="var(--pine)"/>
          <path d="M0-4C-8-19-15-5-6-3-20-4-14 10-5 5-9 18 8 15 4 6 15 13 18-3 7-3 15-13 0-16 0-4Z" fill="currentColor"/>
          <circle r="4" fill="#f4af46"/>
        </g>
        <path id="stellula" fill="#ffe09a" d="M0-11Q2-1 8 0 2 1 0 11-1 2-8 0-1-1 0-11"/>
      </defs>
    </svg>
    <svg class="valley" viewBox="0 0 1440 220" preserveAspectRatio="none">
      <path fill="url(#ridge)" opacity=".46" d="M0 28Q90 15 240 104T450 99Q515 23 604 108T843 92Q950-5 1067 94T1296 76Q1400 31 1440 19V220H0Z"/>
      <path fill="url(#ridge)" opacity=".65" d="M0 109Q134 25 331 132Q433 187 560 144T871 131Q981 173 1143 130T1440 72V220H0Z"/>
      <g class="cloud-sea" fill="#fffdf4">
        <path opacity=".8" d="M-120 153q70-48 120-27 38-50 93-11 42-25 73 6 50-61 128-15 21-31 68-17 55-73 154-19 48-19 74 22 34-16 63 14 42-54 124-15 40-23 61 9 16-24 66-22 77-71 153 1 22-11 50 8 59-35 109 13 21-31 81-10 44-33 114 7 54-68 127-22 46-11 74 20v160H-120Z"/>
      </g>
      <path fill="url(#ridge)" opacity=".66" d="M0 107Q138 207 310 159T670 178Q866 222 1053 169T1440 110V220H0Z"/>
      <path fill="url(#turf)" opacity=".64" d="M0 119Q167 161 245 186T611 206Q837 159 1026 192T1440 121V220H0Z"/>
      <path fill="#fffdeb" opacity=".53" d="M0 182Q285 238 512 215T956 208Q1220 223 1440 173V220H0Z"/>
    </svg>

    <svg class="tower" viewBox="0 0 210 298">
      <use href="#fir" transform="translate(132 243) scale(.85)"/>
      <use href="#spire" transform="translate(119 210) scale(.76)"/>
      <use href="#spire" transform="translate(26 209) scale(1.15)"/>
      <path fill="url(#wall)" d="M4 218v-65h116v65Z"/>
      <path fill="url(#slate)" d="M0 159l18-30h94l18 30Z"/>
      <use href="#spire" transform="translate(77 185) scale(1.3)"/>
      <path d="M77 17V3" stroke="#aa7848" stroke-width="2"/>
      <path fill="#e57859" d="M78 4q13-7 32 0L96 8l9 4q-10-4-27 0Z"/>
      <path d="M49 201v-85l28-23 28 23v85" fill="url(#wall)" stroke="#c69259" stroke-width="2"/>
      <path d="M43 118 77 90l34 28" fill="none" stroke="#50749e" stroke-width="6"/>
      <circle cx="77" cy="129" r="18" fill="#fffcdf" stroke="#c08241" stroke-width="3"/>
      <circle cx="77" cy="129" r="14" fill="none" stroke="#b48b61" stroke-width="3" stroke-dasharray="1.4 5.93"/>
      <path d="M77 119v10l7 4" fill="none" stroke="#586282" stroke-width="2.5" stroke-linecap="round"/>
      <path fill="var(--window)" stroke="#daaa6d" stroke-width="2" d="M65 177v-14q4-12 8 0v14ZM81 177v-14q4-12 8 0v14ZM24 185v-14q4-12 8 0v14Z"/>
      <path fill="url(#turf)" d="M-8 190Q22 150 49 195q19-24 48-4 26-31 47 8 26-2 34 24l42 54v36H-8Z"/>
      <use href="#fir" transform="translate(13 292) scale(1.48)"/>
      <use href="#fir" transform="translate(47 298) scale(.87)"/>
      <path fill="var(--pine)" d="M0 245q54-25 82 5 28-19 59 14 42-7 72 34H0Z"/>
    </svg>

    <svg class="island" viewBox="0 0 208 248">
      <path fill="var(--stone)" d="M19 173 30 192 52 201 58 214 68 209 82 228 91 220 112 241 134 213 152 214 182 182Z"/>
      <path fill="#fff9db" opacity=".42" d="M23 172l18 20 14 8 6 10 5-19 12 6 6 26 6-33 17 8 6 37 13-52Z"/>
      <use href="#fir" transform="translate(141 190) scale(1.04)"/>
      <use href="#fir" transform="translate(166 189) scale(.64)"/>
      <path fill="url(#wall)" stroke="#bc8a52" stroke-width="2" d="M53 179 64 91h52l14 88Z"/>
      <path fill="url(#slate)" v-if="night" d="M51 98C51 37 129 37 129 98Z"/>
      <path fill="#e38a62" v-else d="m52 96 38-42 38 42Z"/>
      <path d="M55 97h69M53 130h74" stroke="#dda14e" stroke-width="5" stroke-linecap="round"/>
      <path fill="var(--window)" d="M84 119v-11q6-10 12 0v11Zm-6 61v-25q12-21 24 0v25Z"/>
      <g transform="translate(90 91)">
        <g v-if="!night" class="sails">
          <g v-for="i in 4" :key="i" :transform="'rotate('+90*i+')'">
            <path fill="#fff7db" stroke="#bd8855" stroke-width="2.2" d="M0 0v-78h19l-8 56H0"/>
            <path stroke="#d3a376" stroke-width="1.5" d="M0-35h12M0-49h14M0-63h17"/>
          </g>
          <circle r="7" fill="#f5c465" stroke="#966230" stroke-width="2"/>
        </g>
        <g v-else fill="none" stroke="#ffd97b" stroke-width="2.5">
          <circle cy="-23" r="54" stroke-dasharray="2 5.07"/>
          <ellipse cy="-23" rx="23" ry="52" transform="rotate(42 0 -23)"/>
          <use href="#stellula" x="39" y="-55"/>
          <path d="M-45 31l-5-53 28-38L0-23 28-70 55-41" stroke-width="1.5"/>
        </g>
      </g>
      <path fill="url(#turf)" d="M16 171q8-29 32-15 10-12 25 7 28-9 45 2 16-18 33-4 28-7 33 19-76 24-168-9Z"/>
      <path fill="#ffffee" opacity=".85" d="M1 166q14-13 25-5 14-24 32 1 16-3 20 7H0Zm120 35q14-11 28-7 17-28 38-2 16-1 21 10Z"/>
    </svg>

    <svg v-if="!night" class="balloon" viewBox="0 0 80 108">
      <path d="M27 69 33 91h14l6-22" stroke="#b27c53" stroke-width="2" fill="none"/>
      <path d="M30 74C-2 49-2 4 40 4S82 49 50 74Z" fill="#ec9466"/>
      <path d="M34 74C13 45 16 4 40 4s27 41 6 70Z" fill="#fff7ce"/>
      <path d="M38 74Q24 25 40 4q16 23 2 70Z" fill="#ffcb61"/>
      <path d="M9 40Q23 60 40 42q18 17 31-3" fill="none" stroke="#fff7db" stroke-width="3"/>
      <path d="M29 87h22l-4 14H33Z" fill="#966540"/><path d="M29 87h22" stroke="#eda942" stroke-width="4"/>
    </svg>
    <svg v-else class="crescent" viewBox="0 0 96 110">
      <path fill="#fff4bf" stroke="#e7b35c" d="M47 11A36 36 0 1 0 86 61 40 40 0 0 1 47 11Z"/>
      <use href="#stellula" x="63" y="32"/><use href="#stellula" x="21" y="92"/>
    </svg>
    <svg v-for="i in 2" :key="i" class="flowers" :class="{ east:i===2 }" viewBox="0 0 252 100">
      <path fill="var(--pine)" d="M0 100V21q13 5 28 48 1-27 12-36 7 11 6 28 30-33 66 9 42-12 62 19 48-12 77 11Z"/>
      <g class="posy">
        <use v-for="(x,j) in [9,33,52,76,110,130,156,189,224]" :key="x" href="#bloom"
          :color="['#fff8d3','#ffc587','#fffefa','#ffad99'][j%4]"
          :transform="'translate('+x+' '+(26+x*.29+12*Math.sin(j*3.7))+') scale('+(1.2-j*.064)+')'"/>
      </g>
    </svg>
    <template v-if="night">
      <svg v-for="i in 12" :key="'star'+i" class="orbit-star" viewBox="-10 -12 20 24"
        :style="{[i%2?'left':'right']:(i*37%86)+'%',top:(i*23%78+14)+'%',animationDelay:-i*.71+'s'}">
        <use href="#stellula"/>
      </svg>
    </template>
  </div>
</template>

<style scoped>
.horizon {
  --edge:clamp(84px,max(4.6vw,(100vw - var(--max)) / 2),265px);
  --hill:#96c8de; --mist:#e3f7ff; --pine:#71aca8; --lime:#badd93;
  --stone:#959bb4; --tile:#649ec9; --window:#637c9f;
  position:absolute; inset:0; overflow:hidden; pointer-events:none;
  background:linear-gradient(transparent 58%, #ffffff44 72%,var(--mist));
}
.garden { --hill:#a1cba0; --mist:#fff6d8; --pine:#69a68b; --lime:#cfdf8c; --tile:#79ac9d; }
.night {
  --hill:#949ccd; --mist:#f9dae1; --pine:#777fba; --lime:#aaa7d0;
  --stone:#8985ab; --tile:#636ba8; --window:#ffe597;
  background:linear-gradient(158deg,#8285c244,transparent 62%),linear-gradient(transparent 48%,#d1bde64f,var(--mist));
}
svg { position:absolute; }
.valley { bottom:0; width:100%; height:clamp(108px,21vh,280px); opacity:.76; }
.tower { left:0; width:var(--edge); bottom:-1px; opacity:.82; }
.island { right:0; width:var(--edge); bottom:14vh; opacity:.86; }
.flowers { left:0; bottom:-1px; width:var(--edge); opacity:.88; }
.east { left:auto; right:0; transform:scaleX(-1); }
.garden .flowers { width:clamp(160px,20vw,390px); }
.garden .tower { bottom:clamp(0px, (1600px - 100vw) * .18, 56px); }
.garden .island { bottom:max(10vh,85px); }
.balloon,.crescent { left:calc(var(--edge) * .23); width:calc(var(--edge) * .41); top:31%; opacity:.85; }
.orbit-star { width:clamp(9px,1vw,18px); filter:drop-shadow(0 0 3px #ffdea7); }
.demo .tower,.demo .island { opacity:1; }
.wind .sails { animation:mill 32s linear infinite; }
.wind .island { animation:aloft 8s ease-in-out infinite alternate; }
.wind .cloud-sea { animation:coast 23s ease-in-out infinite alternate; }
.wind .balloon { animation:aloft 11s -4s ease-in-out infinite alternate-reverse; }
.wind .orbit-star { animation:beacon 4s ease-in-out infinite; }
.wind .posy { transform-origin:bottom; animation:rustle 5s ease-in-out infinite alternate; }
.wind.demo .island { animation-duration:5s; }
.wind.demo .sails { animation-duration:18s; }
@keyframes mill { from { transform:rotate(24deg); } to { transform:rotate(384deg); } }
@keyframes aloft { from { transform:translate(-4%,5%) rotate(-2deg); } to { transform:translate(4%,-9%) rotate(2deg); } }
@keyframes coast { from { transform:translateX(-3%); } to { transform:translateX(4%); } }
@keyframes beacon { 50% { transform:scale(.48); opacity:.24; } }
@keyframes rustle { to { transform:skew(-5deg); } }
@media (max-height:680px) {
  .tower,.island { width:min(var(--edge),26vh); }
  .balloon,.crescent { top:19%; }
}
@media (max-width:1340px) {
  .horizon { --edge:clamp(56px,5vw,72px); }
  .island { bottom:4vh; }
  .balloon,.crescent { left:1%; }
}
@media (max-width:700px) {
  .valley { height:112px; }
  .island { bottom:6px; }
  .tower { width:54px; }
  .balloon,.crescent { display:none; }
  .flowers { width:78px; }
  .garden .flowers { width:118px; }
  .garden .tower { bottom:14px; }
  .garden .island { bottom:24px; }
}
</style>
