<script setup>
import { computed, ref } from 'vue'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import { state, ui, toast } from '../state.js'
import { todayISO, dayLabel } from '../hazard.js'

const month = todayISO().slice(0, 7)
const weekAgo = todayISO(-7)
const attendees = ref('')
const focus = ref('')
const summary = computed(() => {
  const fixed = state.actions.filter((a) => a.status === 'done' && (a.doneAt || '').slice(0, 10) >= weekAgo).length
  const open = state.actions.filter((a) => a.status !== 'done').length
  const tbm = Object.keys(state.tbm).filter((d) => d >= weekAgo).length
  const reports = ui.reports.filter((r) => r.at.slice(0, 10) >= weekAgo).length
  return `지난 7일: TBM ${tbm}일, 고친 조치 ${fixed}개, 남은 조치 ${open}개, 근로자 제보 ${reports}건`
})
const stats = computed(() => {
  const days = Object.keys(state.tbm).filter((d) => d.slice(0, 7) === month).length
  const weekly = state.weekly.filter((w) => w.date.slice(0, 7) === month).length
  const monthly = state.records.filter((r) => r.date.slice(0, 7) === month && (r.kind === '상시' || r.workers || r.together)).length
  return [
    { k: '매일 TBM', v: `${days}일`, s: '작업일마다' },
    { k: '매주 점검 회의', v: `${weekly}번`, s: '주 1번 이상' },
    { k: '매월 근로자 참여 평가', v: `${monthly}번`, s: '월 1번 이상' },
  ]
})
function save() {
  state.weekly = [{ id: Math.random().toString(36).slice(2), date: todayISO(), attendees: attendees.value.trim(), summary: summary.value, focus: focus.value.trim() }, ...state.weekly]
  state.shareLogs = [{ id: Math.random().toString(36).slice(2), method: '매주 점검 회의', at: new Date().toISOString(), note: focus.value.trim() || summary.value }, ...state.shareLogs]
  attendees.value = ''
  focus.value = ''
  toast('이번 주 점검 회의를 저장했어요')
}
</script>

<template>
  <main class="page has-cta">
    <TopBar title="상시평가 운영" back="/records" />
    <section class="head">
      <h1>매일·매주·매월 하면{{ '\n' }}정기평가를 한 것으로 봐요</h1>
      <p>「사업장 위험성평가에 관한 지침」 제16조</p>
    </section>
    <div class="sec-head"><h2>{{ Number(month.slice(5)) }}월 이행 현황</h2></div>
    <div v-for="x in stats" :key="x.k" class="row plain"><span class="main"><span class="t" style="font-size: 15px">{{ x.k }}</span><span class="s">{{ x.s }}</span></span><span class="r num" style="font-size: 17px; font-weight: 700; color: var(--text)">{{ x.v }}</span></div>

    <div class="band"></div>
    <div class="sec-head"><h2>이번 주 점검 회의</h2></div>
    <div class="notice blue"><span class="ms">auto_awesome</span>{{ summary }}</div>
    <div class="field"><label for="att">참석자</label><input id="att" v-model="attendees" class="input" maxlength="60" placeholder="예: 현장소장, 반장 2, 안전담당 (역할로)"></div>
    <div class="field"><label for="focus">이번 주 중점</label><textarea id="focus" v-model="focus" class="textarea" maxlength="200" placeholder="예: 크레인 인양 구간 출입 통제, 기한 지난 분전반 덮개 교체"></textarea></div>
    <div class="pad"><button type="button" class="btn line sm" @click="save">회의 저장</button></div>

    <template v-if="state.weekly.length">
      <div class="band"></div>
      <div class="sec-head"><h2>지난 회의</h2></div>
      <div v-for="w in state.weekly.slice(0, 8)" :key="w.id" class="row plain" style="align-items: flex-start"><span class="main"><span class="t" style="font-size: 15px">{{ dayLabel(w.date) }}</span><span class="s">{{ w.attendees }}{{ w.focus ? ' · ' + w.focus : '' }}</span></span></div>
    </template>
    <Cta><router-link to="/reassess?kind=상시" class="btn">이번 달 근로자와 평가 시작</router-link></Cta>
  </main>
</template>
