<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { use_snapshot } from '../relations'
import RelationGroups from './RelationGroups.vue'
import GuideIcon from './GuideIcon.vue'
import { getMatchups,getTypes } from '../api'
import { use_query } from '../analysis'
import TypeChip from './TypeChip.vue'
const props = defineProps({ id: Number })
const {data, error, retry} = use_query(()=>props.id, getMatchups)
const {data:types,error:typeError,retry:retry_types} = use_query(()=>data.value?.rule?.id,getTypes)
const router = useRouter()
const snapshot = use_snapshot(() => data.value && !data.value.rule ? props.id : null)
const archive = snapshot.data
function inspect(def, atk) {
  router.push({path:'/research',query:{tab:'matchups',target:props.id,def,atk}})
}
const groups = computed(()=> ['双重弱点','普通弱点','中性','普通抗性','双重抗性'].map(label =>
  ({label,items:data.value.effects.filter(e=>e.group===label)})))
</script>
<template>
  <h2>属性分析</h2>
  <section class="panel weakness">
    <button v-if="error" class="error" @click="retry">{{ error }} · 重试</button>
    <button v-if="typeError" class="error" @click="retry_types">{{ typeError }} · 重试</button>
    <template v-if="data">
      <template v-if="!data.rule">
        <div class="source">
          <a v-if="archive" :href="archive.source" target="_blank" rel="noopener noreferrer">课设快照 {{ archive.snapshot }} ↗</a>
          <span>正式服倍率与进攻推荐待核验</span>
        </div>
        <button class="error" v-if="snapshot.error.value" @click="snapshot.retry">{{ snapshot.error.value }} · 重试</button>
        <template v-else-if="archive">
          <p class="muted">选择攻击属性，在星盘上查看关系。<template v-if="data.defense_type_ids.length>1">主、副属性分别查表，不合并计算。</template></p>
          <div class="defenders">
            <section v-for="(d,i) in data.defense_type_ids" :key="d">
              <h3><TypeChip :type="snapshot.type(d)"/> {{ i?'副':'主' }}属性防守</h3>
              <RelationGroups compact :groups="snapshot.groups(d,true)" @choose="inspect(d,$event)"/>
            </section>
          </div>
          <RouterLink class="open-atlas" :to="{path:'/research',query:{tab:'matchups',target:id}}">
            <GuideIcon name="scope"/> 打开属性星盘，查看全部关系 →
          </RouterLink>
        </template>
        <p v-else role="status">正在查阅快照…</p>
      </template>
      <template v-else-if="types">
        <small>图鉴快照 {{ data.snapshot }}</small>
        <b>{{ data.rule.version_label }} · {{ data.rule.verified_at }}</b>
        <p class="muted">选择属性，查看进攻倍率与可学技能。</p>
        <div v-for="g in groups" :key="g.label">
          <strong>{{ g.label }}</strong>
          <span v-if="!g.items.length">无</span>
          <RouterLink v-for="effect in g.items" :key="effect.attack_type_id"
            :to="{path:'/research',query:{tab:'matchups',target:id,atk:effect.attack_type_id}}">
            <TypeChip :type="types.find(t=>t.id===effect.attack_type_id)"/> ×{{ effect.multiplier }}
          </RouterLink>
        </div>
      </template>
    </template>
  </section>
</template>
<style scoped>
.weakness { font-size:14px; }
small { color:var(--muted); margin-right:14px; }
p { margin:6px 0; }
.weakness > div { display:flex; flex-wrap:wrap; align-items:center; gap:12px; margin-top:12px; }
strong { width:66px; }
.weakness .source { margin:0; font-size:13px; gap:4px 12px; color:#815625; }
.weakness .defenders { align-items:stretch; }
.defenders section { flex:1 1 390px; min-width:0; padding:14px; border:1px solid #e4e5f2; border-radius:16px; background:linear-gradient(130deg,#f5f7ff,#fffefa); }
h3 { display:flex; align-items:center; gap:10px; margin-bottom:6px; color:#464e85; }
.open-atlas { display:inline-flex; align-items:center; gap:7px; padding-top:14px; font-weight:600; }
</style>
