<script setup>
import DeskActions from './desk/DeskActions.vue'
import { isDesk } from '../desk.js'
import { computed, ref } from 'vue'
import TopBar from '../components/TopBar.vue'
import TabBar from '../components/TabBar.vue'
import Seg from '../components/Seg.vue'
import Haz from '../components/Haz.vue'
import Risk from '../components/Risk.vue'
import Thumb from '../components/Thumb.vue'
import { state } from '../state.js'
import { dueText, isOverdue, todayISO, dayLabel } from '../hazard.js'

const tab = ref('todo')
const todo = computed(() => state.actions.filter((a) => a.status !== 'done'))
const done = computed(() => state.actions.filter((a) => a.status === 'done').sort((a, b) => (b.doneAt || '').localeCompare(a.doneAt || '')))
const week = todayISO(7)
const groups = computed(() => {
  const t = todayISO()
  const by = (f) => todo.value.filter(f).sort((a, b) => (a.due || '9').localeCompare(b.due || '9'))
  return [
    { label: '기한 지남', rows: by((a) => a.due && a.due < t), warn: true },
    { label: '오늘', rows: by((a) => a.due === t) },
    { label: '이번 주', rows: by((a) => a.due > t && a.due <= week) },
    { label: '나중에', rows: by((a) => !a.due || a.due > week) },
  ].filter((g) => g.rows.length)
})
</script>

<template>
  <DeskActions v-if="isDesk" />
  <main v-else class="page has-tabs">
    <TopBar :back="false" left>
      <template #title><span style="font-size: 22px">조치</span></template>
      <template #right><router-link to="/notify" class="icon-btn" aria-label="알림 설정"><span class="ms">notifications</span></router-link></template>
    </TopBar>
    <div class="pad" style="padding-top: 8px; padding-bottom: 8px">
      <Seg v-model="tab" :options="[{ value: 'todo', label: `해야 할 일 ${todo.length}` }, { value: 'done', label: `고친 것 ${done.length}` }]" label="조치 보기" />
    </div>

    <template v-if="tab === 'todo'">
      <div v-if="!todo.length" class="empty"><span class="ms">task_alt</span>해야 할 조치가 없어요.<br>평가를 마치면 높음·중간 위험의 대책이 여기에 쌓여요.</div>
      <template v-for="(g, n) in groups" :key="g.label">
        <div v-if="n" class="band"></div>
        <div class="sec-head"><h2 :style="g.warn ? 'color: var(--high)' : ''">{{ g.label }} <span class="num">{{ g.rows.length }}</span></h2></div>
        <div v-for="a in g.rows" :key="a.id" class="row plain">
          <Haz :type="a.type" />
          <router-link :to="`/actions/${a.id}`" class="main" style="text-decoration: none; color: inherit">
            <span class="t">{{ a.measure || a.content }}</span>
            <span class="s">{{ a.owner || '담당 미정' }} · <span :style="isOverdue(a.due) ? 'color: var(--high); font-weight: 500' : ''">{{ dueText(a.due) || '기한 미정' }}</span> · <Risk :value="a.risk" nodot style="font-size: 13px" /></span>
          </router-link>
          <router-link :to="`/actions/${a.id}`" class="btn xs" :class="isOverdue(a.due) ? '' : 'gray'">사진 올리기</router-link>
        </div>
      </template>
    </template>

    <template v-else>
      <div v-if="!done.length" class="empty"><span class="ms">photo_camera</span>아직 고친 것이 없어요.<br>고친 뒤 사진을 올리면 여기에 남아요.</div>
      <router-link v-for="a in done" :key="a.id" :to="`/actions/${a.id}`" class="row" style="align-items: flex-start">
        <span style="display: flex; gap: 4px; flex: none">
          <span class="photo" style="width: 52px; height: 52px; border-radius: 8px"><Thumb :id="a.beforePhotoId" /></span>
          <span class="photo" style="width: 52px; height: 52px; border-radius: 8px"><Thumb :id="a.afterPhotoId" /></span>
        </span>
        <span class="main">
          <span class="t" style="font-size: 15px">{{ a.measure }}</span>
          <span class="s"><Risk :value="a.risk" nodot style="font-size: 13px" /> → <Risk :value="a.riskAfter || '하'" nodot style="font-size: 13px" /> · {{ dayLabel(a.doneAt, false) }} 고침</span>
        </span>
      </router-link>
    </template>
    <TabBar />
  </main>
</template>
