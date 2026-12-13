<script setup>
import { computed, ref, watch } from 'vue'
import { getTree, getPath } from '../api'
import { use_query } from '../analysis'
import EvolutionBranch from './EvolutionBranch.vue'
import GuideIcon from './GuideIcon.vue'
const props = defineProps({ sprite:Object })
const {data:tree, error, loading, retry} = use_query(() => props.sprite.id,getTree)
const children = computed(() => {
  const map = new Map()
  for (const n of tree.value?.nodes || []) {
    if (!map.has(n.parent_id)) map.set(n.parent_id, [])
    map.get(n.parent_id).push(n)
  }
  return map
})
const roots = computed(() => [...(children.value.get(null) || [])].sort((a,b) =>
  Number(b.id===tree.value.current_root) - Number(a.id===tree.value.current_root)))
const start = ref(props.sprite.id)
const target = ref(null)
const chosen = ref(null)
const request = ref(null)
function condition(node) {
  chosen.value = chosen.value?.id === node.id ? null : node
}
const {data:path,error:pathError,loading:looking} = use_query(request,getPath)
const trail = computed(() => path.value?.nodes.map(n=>n.id) || [])
watch([start,target], () => { request.value=null; chosen.value=null })
function find() {
  chosen.value=null
  request.value = {from_id:start.value,to_id:target.value}
}
</script>
<template>
  <h2>进化链</h2>
  <section class="panel forest">
    <div class="state" v-if="loading">正在整理家族…</div>
    <div v-else-if="error" class="error">{{ error }} <button @click="retry">重试</button></div>
    <template v-else-if="tree">
      <form class="lab-tools" @submit.prevent="find">
        <label>起点 <select v-model="start" aria-label="进化起点"><option v-for="n in tree.nodes" :key="n.id" :value="n.id">{{ n.display_name }} · {{ n.id }}</option></select></label>
        <label>目标 <select v-model="target" aria-label="进化目标"><option disabled :value="null">选择目标精灵</option><option v-for="n in tree.nodes" :key="n.id" :value="n.id">{{ n.display_name }} · {{ n.id }}</option></select></label>
        <button type="submit" class="btn" :disabled="!target || looking"><GuideIcon name="search"/>查询路径</button>
        <button v-if="request" type="button" @click="request=null">清除</button>
      </form>
      <p v-if="tree.nodes.length===1" class="tip">无进化关系</p>
      <p v-else class="tip">同族 {{ tree.nodes.length }} 只 · {{ roots.length }} 个起点 · 点击箭头查看条件，点击精灵查看档案。</p>
      <div aria-live="polite">
        <p class="error" v-if="pathError">{{ pathError }}</p>
        <div v-if="path" class="route-note">
          <b>{{ path.reachable ? '可达 · '+path.steps+' 步' : path.reason }}</b>
          <p v-for="n in path.nodes.slice(1)" :key="n.id">{{ n.display_name }} · {{ n.condition || '条件暂未收录' }}</p>
        </div>
      </div>
      <details v-for="root in roots" :key="root.id" :open="root.id===tree.current_root || path?.nodes[0]?.root_id===root.id">
        <summary v-show="roots.length>1">{{ root.display_name }} · #{{ root.id }} {{ root.id===tree.current_root ? '（当前分支）' : '' }}</summary>
        <div class="forest-scroll">
          <ul><EvolutionBranch :node="root" :children="children" :current="sprite.id" :trail="trail" @condition="condition"/></ul>
        </div>
        <div v-if="chosen?.root_id===root.id" role="status" class="route-note">
          <button aria-label="关闭进化条件" @click="chosen=null">×</button>
          <b>{{ chosen.display_name }}</b> · {{ chosen.condition || '条件暂未收录' }}
        </div>
      </details>
    </template>
  </section>
</template>
<style scoped>
.lab-tools label { max-width:100%; display:flex; align-items:center; gap:6px; white-space:nowrap; }
select { min-width:0; }
.tip, .route-note { margin: 14px 0; font-size:14px; color:var(--muted); }
.route-note { padding:12px 14px; background:#fff6dc; color:#744a1e; border-radius:12px; }
.forest-scroll { overflow:auto; padding:4px; }
ul { padding:0; margin:0; list-style:none; }
details .route-note { position:sticky; bottom:14px; box-shadow:var(--shadow); z-index:2; }
.route-note button { float:right; padding:0 6px; }
summary { color:var(--accent); cursor:pointer; font-weight:bold; padding:12px 0; }
details { border-top:1px dashed var(--line); }
</style>
