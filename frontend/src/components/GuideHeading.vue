<script setup>
import GuideIcon from './GuideIcon.vue'
import SceneBreeze from './SceneBreeze.vue'

defineProps({ theme: { type: String, required: true }, title: { type: String, required: true } })
</script>

<template>
  <header class="guide-heading" :class="theme">
    <SceneBreeze :scene="theme" />
    <div class="heading-copy">
      <div class="chapter">
        <GuideIcon :name="theme==='egg'?'egg':'book'"/>
        {{ theme==='egg'?'阳光温室':'魔法图书馆' }}
      </div>
      <h1>{{ title }}</h1>
      <p class="sub"><slot /></p>
    </div>
  </header>
</template>
