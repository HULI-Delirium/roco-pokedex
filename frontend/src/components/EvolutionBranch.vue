<script setup>
import { computed } from 'vue'
import Portrait from './Portrait.vue'
import TypeChip from './TypeChip.vue'
import GuideIcon from './GuideIcon.vue'
const props = defineProps({ node:Object, children:Map, current:Number, trail:Array })
defineEmits(['condition'])
const index = computed(() => props.trail.indexOf(props.node.id))
</script>
<template>
  <li class="branch" :class="{ lit:index>=0, dim:trail.length && index<0 }">
    <button v-if="node.parent_id" class="line" :title="node.condition || '条件暂未收录'"
      :aria-label="node.display_name+'的进化条件'" :class="{ traced:index>0 }"
      :style="{ '--delay':(index-1)*220+'ms' }" @click="$emit('condition',node)">
      <GuideIcon name="right"/>
    </button>
    <RouterLink class="evo-card" :to="'/sprites/'+node.id" :aria-current="node.id===current?'page':undefined">
      <Portrait :slug="node.name" :name="node.display_name" :size="60"/>
      <div><strong>{{ node.display_name }}</strong>
        <div class="type-row"><TypeChip v-for="t in node.types" :type="t" :key="t.id"/></div>
        <small>#{{ node.id }} · 总和 {{ node.stat_total || '暂缺' }}</small>
      </div>
    </RouterLink>
    <ul v-if="children.has(node.id)" class="children">
      <EvolutionBranch v-for="child in children.get(node.id)" :key="child.id"
        :node="child" :children="children" :current="current" :trail="trail" @condition="$emit('condition',$event)"/>
    </ul>
  </li>
</template>
<style scoped>
.branch, ul { display:flex; align-items:center; margin:0; padding:0; position:relative; }
ul { flex-direction:column; align-items:stretch; margin-left:16px; }
ul::before { content:''; position:absolute; right:100%; top:50%; height:2px; width:16px; background:#baccdf; }
.branch { padding:6px 0; }
.children > .branch::before { content:''; position:absolute; left:0; inset-block:0; width:2px; background:#baccdf; }
.children > .branch:first-child::before { top:50%; }
.children > .branch:last-child::before { bottom:50%; }
.evo-card { display:flex; align-items:center; flex:none; gap:6px; width:218px; min-height:102px; padding:8px; background:#fcfdff; color:var(--text); border:1px solid #d2e2f2; border-radius:16px; font-size:14px; }
.evo-card:hover { background:#f1f8ff; }
.type-row { display:flex; margin:3px 0; }
small { color:var(--muted); }
.line { width:54px; flex:none; position:relative; height:38px; color:var(--accent); }
.line::before { content:''; position:absolute; height:2px; width:100%; background:#baccdf; }
.line svg { position:relative; background:#f1f6ff; width:25px; height:25px; padding:3px; border-radius:50%; }
.line:hover svg, .traced svg { background:#ffd778; color:#815205; }
.dim > .evo-card { opacity:.67; }
.lit > .evo-card, .evo-card[aria-current] { border-color:#e6ad40; background:#fff8df; }
.evo-card[aria-current] { box-shadow:0 0 0 2px #ffda7b; }
.traced::before { background:#e5a62b; height:3px; }
.wind .traced::before { animation:draw-line .35s ease-out var(--delay) backwards; transform-origin:left; }
@keyframes draw-line { from { transform:scaleX(0); } }
@media(max-width:760px) {
  .branch, ul { display:block; width:100%; padding:0; }
  ul { padding-left:14px; margin-left:0; }
  ul::before { display:none; }
  .children > .branch { padding-left:16px; }
  .children > .branch:first-child::before { top:0; }
  .children > .branch:last-child::before { bottom:calc(100% - 17px); }
  .line { height:34px; margin-left:-16px; width:48px; }
  .line svg { transform:rotate(90deg); }
  .evo-card { width:100%; min-height:84px; padding:5px; font-size:13px; }
}
</style>
