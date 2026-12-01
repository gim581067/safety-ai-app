<script setup>
import { computed, ref } from 'vue'
import ResetSheet from './ResetSheet.vue'
import { useRoute } from 'vue-router'
import { state, ui } from '../state.js'
import { isOverdue } from '../hazard.js'

const route = useRoute()
const items = [
  { to: '/', icon: 'home', label: '홈', match: (p) => p === '/' },
  { to: '/assess', icon: 'assignment', label: '평가', match: (p) => p.startsWith('/assess') || p.startsWith('/reassess') },
  { to: '/actions', icon: 'task_alt', label: '조치', match: (p) => p.startsWith('/actions') || p.startsWith('/notify'), count: 'actions' },
  { to: '/tbm', icon: 'groups', label: 'TBM 일지', match: (p) => p.startsWith('/tbm') },
  { to: '/inbox', icon: 'campaign', label: '근로자 제보', match: (p) => p.startsWith('/inbox') || p.startsWith('/print'), count: 'reports' },
  { to: '/records', icon: 'folder_open', label: '보고서·기록', match: (p) => p.startsWith('/records') || p.startsWith('/regular') || p.startsWith('/rule') },
  { to: '/laws', icon: 'gavel', label: '관련 법령', match: (p) => p.startsWith('/laws') },
]
const counts = computed(() => ({
  actions: state.actions.filter((a) => a.status !== 'done').length,
  overdue: state.actions.filter((a) => a.status !== 'done' && isOverdue(a.due)).length,
  reports: ui.reports.filter((r) => r.status === '새것').length,
}))
const site = computed(() => state.site || state.records[0]?.site)
const askReset = ref(false)
</script>

<template>
  <aside class="dside">
    <router-link to="/" class="dside-logo">
      <span class="mark"><span class="ms">check</span></span>위험성평가 도우미
    </router-link>
    <router-link to="/share" class="dside-site">
      <span class="main"><span class="t">{{ state.siteName || '내 사업장' }}</span>
        <span class="s">{{ site ? `${site.업종} ${site.근로자수}명` : '사업장 정보 없음' }}</span></span>
      <span class="ms">unfold_more</span>
    </router-link>
    <nav aria-label="주 메뉴" class="dside-nav">
      <router-link v-for="it in items" :key="it.to" :to="it.to" :class="{ on: it.match(route.path) }" :aria-current="it.match(route.path) ? 'page' : undefined">
        <span class="ms">{{ it.icon }}</span><span class="l">{{ it.label }}</span>
        <span v-if="it.count === 'actions' && counts.actions" class="n num" :class="{ warn: counts.overdue }">{{ counts.actions }}</span>
        <span v-if="it.count === 'reports' && counts.reports" class="n badge num">{{ counts.reports }}</span>
      </router-link>
    </nav>
    <div class="dside-foot">
      <router-link to="/notify">알림 설정</router-link>
      <router-link to="/share">다른 기기·백업</router-link>
      <router-link to="/rule">실시규정</router-link>
      <button type="button" class="dside-reset" @click="askReset = true">처음부터 다시</button>
    </div>
    <ResetSheet v-if="askReset" @close="askReset = false" />
  </aside>
</template>
