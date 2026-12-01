<script setup>
import DeskRecords from './desk/DeskRecords.vue'
import { isDesk } from '../desk.js'
import { computed, ref } from 'vue'
import TopBar from '../components/TopBar.vue'
import TabBar from '../components/TabBar.vue'
import Sheet from '../components/Sheet.vue'
import ResetSheet from '../components/ResetSheet.vue'
import { state, stage } from '../state.js'
import { dayLabel, todayISO, timeAgo } from '../hazard.js'

const addConsult = ref(false)
const askReset = ref(false)
const consultText = ref('')
const active = computed(() => !!(state.site || state.checklist || state.riskOriginal))
function fixed(rec) {
  const acts = state.actions.filter((a) => a.recordId === rec.id)
  return { done: acts.filter((a) => a.status === 'done').length, total: acts.length }
}
const month = todayISO().slice(0, 7)
const lastWeek = todayISO(-7)
const regular = computed(() => {
  const tbmWeek = Object.keys(state.tbm).filter((d) => d >= lastWeek).length
  const weekly = state.weekly.filter((w) => w.date.slice(0, 7) === month).length
  const monthly = state.records.filter((r) => r.date.slice(0, 7) === month && (r.workers || r.together)).length
  return [
    { k: '매일', t: '작업 전 TBM', s: tbmWeek ? `지난 7일 중 ${tbmWeek}일 함` : '기록 없음' },
    { k: '매주', t: '관리자 점검 회의', s: weekly ? `이번 달 ${weekly}번` : '기록 없음' },
    { k: '매월', t: '근로자 참여 평가', s: monthly ? `이번 달 ${monthly}번` : '기록 없음' },
  ]
})
const logs = computed(() => state.shareLogs.slice(0, 4))
function saveConsult() {
  if (!consultText.value.trim()) return
  state.consults = [{ id: Math.random().toString(36).slice(2), at: new Date().toISOString(), summary: consultText.value.trim() }, ...state.consults]
  consultText.value = ''
  addConsult.value = false
}
</script>

<template>
  <DeskRecords v-if="isDesk" />
  <main v-else class="page has-tabs">
    <TopBar :back="false" left><template #title><span style="font-size: 22px">기록</span></template></TopBar>

    <div class="sec-head" style="padding-top: 4px"><h2>평가 기록</h2></div>
    <router-link v-if="active" :to="stage.to" class="row">
      <span class="main"><span class="t">{{ state.assess.kind }}평가 <span style="color: var(--blue); font-size: 14px; font-weight: 700">하는 중</span></span><span class="s">{{ dayLabel(state.assess.startedAt.slice(0, 10), false) }} · {{ stage.name }}</span></span>
      <span class="ms chev">chevron_right</span>
    </router-link>
    <router-link v-for="r in state.records" :key="r.id" :to="`/records/${r.id}`" class="row" style="align-items: flex-start">
      <span class="main">
        <span class="t">{{ r.date.slice(5, 7).replace(/^0/, '') }}월 {{ r.kind }}평가{{ r.example ? ' (예시)' : '' }}</span>
        <span class="s">{{ dayLabel(r.date, false) }} · 위험요인 {{ r.rows.length }} · {{ fixed(r).total ? (fixed(r).done === fixed(r).total ? '모두 고침' : `고친 것 ${fixed(r).done} / ${fixed(r).total}`) : '고칠 것 없음' }}</span>
        <span class="s">{{ r.keepUntil.slice(0, 4) }}년 {{ dayLabel(r.keepUntil, false) }}까지 보관</span>
      </span>
      <span class="ms chev">chevron_right</span>
    </router-link>
    <div v-if="!active && !state.records.length" class="empty" style="padding: 24px 20px">아직 마친 평가가 없어요.<br><router-link to="/assess" class="link">평가 시작하기</router-link></div>

    <div class="band"></div>
    <div class="sec-head"><h2>상시평가 현황</h2><router-link to="/regular" class="more">운영 보기</router-link></div>
    <p class="pad cap" style="margin: 0 0 4px">꾸준히 하면 정기평가를 따로 안 해도 돼요 (지침 제16조).</p>
    <div v-for="x in regular" :key="x.k" class="row plain" style="min-height: 56px">
      <span style="flex: none; width: 36px; font-size: 13px; font-weight: 700; color: var(--blue)">{{ x.k }}</span>
      <span class="main"><span class="t" style="font-size: 15px">{{ x.t }}</span></span>
      <span class="r">{{ x.s }}</span>
    </div>

    <div class="band"></div>
    <div class="sec-head"><h2>참여·공유 기록</h2></div>
    <div v-for="l in logs" :key="l.id" class="row plain" style="min-height: 52px"><span class="main"><span class="t" style="font-size: 15px">{{ l.method }}</span><span class="s">{{ l.note }}</span></span><span class="r">{{ timeAgo(l.at) }}</span></div>
    <button type="button" class="row" @click="addConsult = true">
      <span class="main"><span class="t" style="font-size: 15px">근로자대표 참여</span><span class="s">{{ state.consults[0] ? state.consults[0].summary : '요청 없음' }}</span></span>
      <span class="r">{{ state.consults[0] ? timeAgo(state.consults[0].at) : '기록하기' }}</span>
    </button>
    <router-link to="/rule" class="row"><span class="main"><span class="t" style="font-size: 15px">실시규정</span><span class="s">{{ state.rule ? `${dayLabel(state.rule.updatedAt.slice(0, 10), false)} 작성` : '초안 만들기 · 5명 미만은 생략 가능' }}</span></span><span class="ms chev">chevron_right</span></router-link>

    <div class="band"></div>
    <router-link to="/share" class="row"><span class="ms lead-icon">devices</span><span class="main"><span class="t">다른 기기에서 열기·백업</span><span class="s">{{ state.siteCode ? `현장 코드 ${state.siteCode}` : '현장 코드를 만들면 근로자 화면과 함께 쓸 수 있어요' }}</span></span><span class="ms chev">chevron_right</span></router-link>
    <router-link to="/laws" class="row"><span class="ms lead-icon">gavel</span><span class="main"><span class="t">관련 법령</span></span><span class="ms chev">chevron_right</span></router-link>

    <div class="band"></div>
    <button type="button" class="row" @click="askReset = true">
      <span class="ms lead-icon" style="color: var(--high)">restart_alt</span>
      <span class="main"><span class="t" style="color: var(--high)">처음부터 다시</span><span class="s">하던 평가만, 또는 이 기기의 기록을 모두 지워요</span></span>
    </button>
    <TabBar />
    <ResetSheet v-if="askReset" @close="askReset = false" />
    <Sheet v-if="addConsult" title="근로자대표 참여 기록" @close="addConsult = false">
      <p>근로자대표가 요구하면 평가에 참여시키고 일정·범위·방법을 협의해요 (법 제36조③). 이름 대신 역할로 적어 주세요.</p>
      <div class="field"><textarea v-model="consultText" class="textarea" maxlength="200" placeholder="예: 근로자대표와 다음 정기평가 순회 점검 일정 협의 (12월 둘째 주)"></textarea></div>
      <div class="btns"><button class="btn sm" type="button" @click="saveConsult">저장</button></div>
      <div v-for="c in state.consults" :key="c.id" class="row plain"><span class="main"><span class="t" style="font-size: 14px">{{ c.summary }}</span></span><span class="r">{{ timeAgo(c.at) }}</span></div>
    </Sheet>
  </main>
</template>
