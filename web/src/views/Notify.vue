<script setup>
import { computed, onMounted } from 'vue'
import TopBar from '../components/TopBar.vue'
import { state, ui, pullShared, toast } from '../state.js'
import { todayISO, isOverdue, dayLabel } from '../hazard.js'

onMounted(() => pullShared().catch(() => {}))
const SECTIONS = [
  { title: '조치 담당', items: [['ownerDayBefore', '기한 하루 전'], ['ownerOverdue', '기한이 지나면 매일'], ['ownerAssigned', '조치를 맡게 되면']] },
  { title: '근로자', items: [['workerSchedule', '평가 일정'], ['workerResult', '평가 결과 (각자 언어로)'], ['workerTbm', '오늘 TBM']] },
  { title: '나 (관리자)', items: [['meReports', '새 근로자 제보'], ['meDaily', '하루 요약']] },
]
const base = () => `${location.origin}`
const outbox = computed(() => {
  const n = state.notify
  const t = todayISO()
  const list = []
  for (const a of state.actions.filter((x) => x.status !== 'done')) {
    const who = a.owner || '담당'
    if (n.ownerOverdue && isOverdue(a.due)) list.push({ key: `od-${a.id}-${t}`, to: who, text: `[조치 알림] ${who}님, '${a.measure}' 조치 기한(${dayLabel(a.due, false)})이 지났어요. 고친 뒤 사진을 올려 주세요.` })
    else if (n.ownerDayBefore && a.due === todayISO(1)) list.push({ key: `db-${a.id}`, to: who, text: `[조치 알림] ${who}님, 내일까지 '${a.measure}' 조치 기한이에요.` })
    if (n.ownerAssigned && a.owner) list.push({ key: `as-${a.id}`, to: who, text: `[조치 알림] ${who}님이 '${a.measure}' 조치를 맡았어요. 기한: ${a.due ? dayLabel(a.due, false) : '미정'}` })
  }
  const rec = state.records[0]
  if (n.workerResult && rec) {
    const top = rec.rows.filter((r) => r.판정 !== '하').slice(0, 3).map((r, i) => `${i + 1}. ${r.내용} → ${r['잠정 조치'] || r.개선가이드}`).join('\n')
    list.push({ key: `res-${rec.id}`, to: '근로자 전체', text: `[위험성평가 결과] ${state.siteName || '우리 사업장'} ${dayLabel(rec.date, false)}\n${top}\n위험한 곳을 보면 바로 알려 주세요.${state.siteCode ? `\n${base()}/w/${state.siteCode}/report` : ''}` })
  }
  if (n.workerTbm && state.tbm[t] && state.siteCode) list.push({ key: `tbm-${t}`, to: '근로자 전체', text: `[오늘 TBM] 작업 전에 오늘 조심할 것을 확인해 주세요.\n${base()}/w/${state.siteCode}` })
  if (n.meReports) {
    const fresh = ui.reports.filter((r) => r.status === '새것').length
    if (fresh) list.push({ key: `rep-${t}-${fresh}`, to: '나', text: `새 근로자 제보 ${fresh}건이 있어요.`, link: '/inbox' })
  }
  return list.filter((x) => !state.outboxDone[x.key])
})
async function copy(x) {
  try {
    if (navigator.share) await navigator.share({ text: x.text })
    else { await navigator.clipboard.writeText(x.text); toast('복사했어요. 카톡이나 문자에 붙여 넣어 주세요.') }
    state.outboxDone = { ...state.outboxDone, [x.key]: new Date().toISOString() }
    if (x.key.startsWith('res-')) state.shareLogs = [{ id: x.key, recordId: x.key.slice(4), method: '결과 알림(전자적 방법)', at: new Date().toISOString(), note: '알림 목록에서 보냄' }, ...state.shareLogs]
  } catch { /* 닫음 */ }
}
</script>

<template>
  <main class="page">
    <TopBar title="알림" />
    <section class="head">
      <h1>누구에게 무엇을 알릴까요?</h1>
    </section>
    <template v-for="s in SECTIONS" :key="s.title">
      <div class="sec-head"><h2 style="font-size: 16px; color: var(--text-2)">{{ s.title }}</h2></div>
      <div v-for="[k, label] in s.items" :key="k" class="row plain" style="min-height: 56px">
        <span class="main"><span class="t">{{ label }}</span></span>
        <button type="button" class="switch" :class="{ on: state.notify[k] }" role="switch" :aria-checked="!!state.notify[k]" :aria-label="label" @click="state.notify[k] = !state.notify[k]"></button>
      </div>
    </template>
    <div class="band"></div>
    <div class="sec-head"><h2>보낼 알림</h2><span class="cap num">{{ outbox.length }}개</span></div>
    <p class="pad cap" style="margin: 0 0 8px">카톡 자동 발송은 사업자 채널과 발송 비용이 있어야 해서 아직 없어요. 눌러서 복사하거나 공유해 보내 주세요. 연락처가 없는 근로자는 현장 게시판의 QR로 봐요.</p>
    <div v-if="!outbox.length" class="empty" style="padding: 24px 20px">지금 보낼 알림이 없어요.</div>
    <div v-for="x in outbox" :key="x.key" class="row plain" style="align-items: flex-start">
      <span class="main"><span class="s" style="margin: 0 0 4px">받는 사람 · {{ x.to }}</span><span class="t" style="font-size: 15px; white-space: pre-line">{{ x.text }}</span></span>
      <router-link v-if="x.link" :to="x.link" class="btn xs gray">보기</router-link>
      <button v-else type="button" class="btn xs gray" @click="copy(x)">보내기</button>
    </div>
    <div class="band"></div>
    <router-link to="/print/qr" class="row"><span class="ms lead-icon">qr_code_2</span><span class="main"><span class="t">현장 게시용 QR 포스터</span><span class="s">근로자가 찍으면 오늘 조심할 것과 제보 화면이 열려요</span></span><span class="ms chev">chevron_right</span></router-link>
  </main>
</template>
