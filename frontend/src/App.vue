<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <header class="app-header">
    <div class="inner">
      <div class="brand">洛克王国：世界 <small>精灵数据平台</small></div>
      <nav class="nav">
        <RouterLink to="/">图鉴</RouterLink>
        <RouterLink to="/egg">蛋反解</RouterLink>
        <RouterLink to="/moves">技能</RouterLink>
      </nav>
    </div>
  </header>
  <RouterView />
</template>
