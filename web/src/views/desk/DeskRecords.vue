<script setup>
import { computed, ref } from 'vue'
import Sheet from '../../components/Sheet.vue'
import { useRouter } from 'vue-router'
import { state, stage } from '../../state.js'
import { dayLabel, todayISO, timeAgo } from '../../hazard.js'

const router = useRouter()
const addConsult = ref(false)
const consultText = ref('')
function saveConsult() {
  if (!consultText.value.trim()) return
  state.consults = [{ id: Math.random().toString(36).slice(2), at: new Date().toISOString(), summary: consultText.value.trim() }, ...state.consults]
  consultText.value = ''
  addConsult.value = false
}
const active = computed(() => !!(state.site || state.checklist || state.riskOriginal))
function fixed(rec) {
  const acts = state.actions.filter((a) => a.recordId === rec.id)
  return { done: acts.filter((a) => a.status === 'done').length, total: acts.length }
}
const month = todayISO().slice(0, 7)
const weekAgo = todayISO(-7)
const regular = computed(() => [
  { k: '매일', t: '작업 전 TBM', s: (() => { const n = Object.keys(state.tbm).filter((d) => d >= weekAgo).length; return n ? `지난 7일 중 ${n}일 했어요` : '아직 기록이 없어요' })() },
  { k: '매주', t: '관리자 점검 회의', s: (() => { const n = state.weekly.filter((w) => w.date.slice(0, 7) === month).length; return n ? `이번 달 ${n}번` : '아직 기록이 없어요' })() },
  { k: '매월', t: '근로자 참여 평가', s: (() => { const n = state.records.filter((r) => r.date.slice(0, 7) === month && (r.workers || r.together)).length; return n ? `이번 달 ${n}번` : '아직 기록이 없어요' })() },
])
</script>

<template>
  <main class="page">
    <header class="dpage-head">
      <div><h1>보고서·기록</h1><div class="date" style="margin-top: 4px">전자 문서로 3년 보관 (개선대책 수립 다음 날부터)</div></div>
      <div class="acts"><router-link to="/reassess" class="dbtn primary"><span class="ms">add</span>새 평가</router-link></div>
    </header>
    <div class="dgrid">
      <div class="dcol-main">
        <section class="dcard">
          <div class="dcard-head"><h2>평가 기록 <span class="num">{{ state.records.length }}</span></h2></div>
          <div class="dtable-wrap">
            <table class="dtable" style="min-width: 640px">
              <thead><tr><th scope="col">평가</th><th scope="col">위험요인</th><th scope="col">이행 결과</th><th scope="col">참여</th><th scope="col">보관 기한</th><th scope="col" class="r"><span class="sr">할 일</span></th></tr></thead>
              <tbody>
                <tr v-if="active" class="clk" @click="router.push(stage.to)">
                  <td><span style="font-weight: 500">{{ state.assess.kind }}평가</span> <span style="color: var(--blue); font-size: 13px; font-weight: 700">하는 중</span><span class="sub">{{ dayLabel(state.assess.startedAt.slice(0, 10), false) }} · {{ stage.name }}</span></td>
                  <td>{{ state.rows.length || '-' }}</td><td>-</td><td>{{ state.assess.together || '-' }}</td><td class="cap">대책을 다 정하면 정해져요</td>
                  <td class="r"><router-link :to="stage.to" class="dbtn sm soft" @click.stop>이어서 하기</router-link></td>
                </tr>
                <tr v-for="r in state.records" :key="r.id" class="clk" @click="router.push(`/records/${r.id}`)">
                  <td><span style="font-weight: 500">{{ r.kind }}평가{{ r.example ? ' (예시)' : '' }}</span><span class="sub">{{ dayLabel(r.date, false) }}{{ r.reason ? ' · ' + r.reason : '' }}</span></td>
                  <td class="num">{{ r.rows.length }}</td>
                  <td>{{ fixed(r).total ? (fixed(r).done === fixed(r).total ? '모두 고침' : `고친 것 ${fixed(r).done} / ${fixed(r).total}`) : '고칠 것 없음' }}</td>
                  <td>{{ r.together || (r.workers ? `청취 ${r.workers}건` : '-') }}</td>
                  <td class="nowrap">{{ r.keepUntil }}</td>
                  <td class="r"><router-link :to="`/reassess?from=${r.id}`" class="dbtn sm" @click.stop>이걸로 다시 평가</router-link></td>
                </tr>
                <tr v-if="!active && !state.records.length"><td colspan="6" class="cap">아직 마친 평가가 없어요.</td></tr>
              </tbody>
            </table>
          </div>
        </section>
        <section class="dcard">
          <div class="dcard-head"><h2>참여·공유 기록</h2></div>
          <div v-for="l in state.shareLogs.slice(0, 6)" :key="l.id" class="row plain" style="min-height: 52px"><span class="main"><span class="t" style="font-size: 15px">{{ l.method }}</span><span class="s">{{ l.note }}</span></span><span class="r">{{ timeAgo(l.at) }}</span></div>
          <div class="row plain" style="min-height: 52px"><span class="main"><span class="t" style="font-size: 15px">근로자대표 참여</span><span class="s">{{ state.consults[0]?.summary || '요청 없음' }}</span></span><button type="button" class="dbtn sm" @click="addConsult = true">기록하기</button></div>
        </section>
      </div>
      <div class="dcol-side">
        <section class="dcard">
          <div class="dcard-head"><div><h2>상시평가로 바꿀 수 있어요</h2><div class="sub">꾸준히 하면 정기평가를 따로 안 해도 돼요</div></div></div>
          <div v-for="x in regular" :key="x.k" class="row plain" style="min-height: 56px">
            <span style="flex: none; width: 36px; font-size: 13px; font-weight: 700; color: var(--blue)">{{ x.k }}</span>
            <span class="main"><span class="t" style="font-size: 15px">{{ x.t }}</span><span class="s">{{ x.s }}</span></span>
          </div>
          <div style="padding: 8px 24px 20px"><router-link to="/regular" class="dbtn" style="width: 100%">상시평가 운영 보기</router-link></div>
        </section>
        <section class="dcard">
          <router-link to="/rule" class="row"><span class="main"><span class="t" style="font-size: 15px">실시규정</span><span class="s">{{ state.rule ? `${dayLabel(state.rule.updatedAt.slice(0, 10), false)} 작성` : '초안 만들기 · 5명 미만은 생략 가능' }}</span></span><span class="ms chev">chevron_right</span></router-link>
          <router-link to="/share" class="row"><span class="main"><span class="t" style="font-size: 15px">다른 기기에서 열기·백업</span><span class="s">{{ state.siteCode ? `현장 코드 ${state.siteCode}` : '현장 코드 만들기' }}</span></span><span class="ms chev">chevron_right</span></router-link>
          <router-link to="/laws" class="row"><span class="main"><span class="t" style="font-size: 15px">관련 법령</span></span><span class="ms chev">chevron_right</span></router-link>
        </section>
      </div>
    </div>
    <Sheet v-if="addConsult" title="근로자대표 참여 기록" @close="addConsult = false">
      <p>근로자대표가 요구하면 평가에 참여시키고 일정·범위·방법을 협의해요 (법 제36조③). 이름 대신 역할로 적어 주세요.</p>
      <div class="field"><textarea v-model="consultText" class="textarea" maxlength="200" placeholder="예: 근로자대표와 다음 정기평가 순회 점검 일정 협의"></textarea></div>
      <div class="btns"><button class="btn sm" type="button" @click="saveConsult">저장</button></div>
    </Sheet>
  </main>
</template>
