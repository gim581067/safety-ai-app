<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { state, ui } from '../state.js'
import { isOverdue } from '../hazard.js'
const route = useRoute()
const tabs = [
  { to: '/', icon: 'home', label: '홈', match: (p) => p === '/' },
  { to: '/assess', icon: 'assignment', label: '평가', match: (p) => p.startsWith('/assess') || p.startsWith('/laws') || p.startsWith('/reassess') },
  { to: '/actions', icon: 'task_alt', label: '조치', match: (p) => p.startsWith('/actions') || p.startsWith('/notify') },
  { to: '/records', icon: 'folder_open', label: '기록', match: (p) => p.startsWith('/records') || p.startsWith('/regular') || p.startsWith('/rule') },
]
const overdue = computed(() => state.actions.filter((a) => a.status !== 'done' && isOverdue(a.due)).length)
</script>
<template>
  <nav class="tabs" aria-label="주 메뉴"><div class="in">
    <router-link v-for="t in tabs" :key="t.to" :to="t.to" :class="{ on: t.match(route.path) }" :aria-current="t.match(route.path) ? 'page' : undefined">
      <span class="ms">{{ t.icon }}</span>{{ t.label }}
      <span v-if="t.to === '/actions' && overdue" class="dot num">{{ overdue }}</span>
    </router-link>
  </div></nav>
</template>
