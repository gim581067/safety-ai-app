<script setup>
import { STEPS, DRAFT_NOTE } from '../steps.js'
import DeskResult from './desk/DeskResult.vue'
import { isDesk } from '../desk.js'
import { computed, onMounted, ref } from 'vue'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Sheet from '../components/Sheet.vue'
import Haz from '../components/Haz.vue'
import MatrixTable from '../components/MatrixTable.vue'
import { state, recompute, toast } from '../state.js'
import { plan, needsFix } from '../flow.js'
import { dueText } from '../hazard.js'

const asking = ref(false)
const showMatrix = ref(false)
onMounted(() => { if (state.riskOriginal && !state.rows.length) recompute().catch((e) => toast(e.message)) })

const rows = computed(() => state.rows)
const groups = computed(() => [
  { key: '상', label: '높음', color: 'var(--high)', rows: rows.value.filter((r) => r.판정 === '상') },
  { key: '중', label: '중간', color: 'var(--mid)', rows: rows.value.filter((r) => r.판정 === '중') },
  { key: '하', label: '낮음', color: 'var(--text-2)', rows: rows.value.filter((r) => r.판정 === '하') },
])
const toCheck = computed(() => rows.value.filter((r) => r['현장 확인 대상']))
const unanswered = computed(() => toCheck.value.filter((r) => !state.answers[r.번호]))
const fixCount = computed(() => rows.value.filter(needsFix).length)
const linked = computed(() => rows.value.some((r) => (r['관련체크리스트_id'] || []).length))

function sub(r) {
  if (r['현장 확인 대상'] && !state.answers[r.번호]) return { text: '확인 필요 · 답하면 판정이 바뀔 수 있어요', warn: true }
  if (state.answers[r.번호]) return { text: `현장 확인: ${({ 있음: '있어요', 없음: '없어요', 모름: '모르겠어요' })[state.answers[r.번호]]}` + (needsFix(r) && !plan(r).owner ? ' · 담당을 정해 주세요' : ''), warn: needsFix(r) && !plan(r).owner }
  if (!needsFix(r)) return { text: r['현재 안전조치'] || '지금 상태를 지켜요' }
  const p = plan(r)
  if (!p.owner) return { text: '담당과 기한을 정해 주세요', warn: true }
  return { text: `${p.owner} · ${dueText(p.due)}` }
}
async function answer(no, value) {
  state.answers = { ...state.answers, [no]: value }
  try { await recompute() } catch (e) { toast(e.message) }
}
const ANS = [{ v: '있음', l: '있어요' }, { v: '없음', l: '없어요' }, { v: '모름', l: '모르겠어요' }]
</script>

<template>
  <DeskResult v-if="isDesk" />
  <main v-else class="page has-cta">
    <TopBar title="위험성평가 결과" back="/assess/risk" :step="{ kind: state.assess.kind + '평가', n: 5 }">
      <template #right><button type="button" class="icon-btn" aria-label="판정 기준표" @click="showMatrix = true"><span class="ms">table_view</span></button></template>
    </TopBar>

    <div v-if="!state.riskOriginal" class="empty"><span class="ms">fact_check</span>아직 판정이 없어요.<br><router-link to="/assess/risk" class="link">AI 초안 만들기</router-link></div>

    <template v-else>
      <section class="head">
        <h1>{{ rows.length ? `위험요인 ${rows.length}개 중 ${fixCount}개는\n고쳐야 해요` : 'AI가 뚜렷한 위험요인을\n찾지 못했어요' }}</h1>
        <p v-if="!rows.length">작업 상황을 조금 더 자세히 적고 다시 만들어 주세요.</p>
      </section>
      <div class="pad legend num" style="margin: 4px 0 8px; font-size: 15px">
        <span><i style="background: #D92D20"></i>높음 {{ groups[0].rows.length }}</span><span><i style="background: #F79009"></i>중간 {{ groups[1].rows.length }}</span><span><i style="background: #D1D6DB"></i>낮음 {{ groups[2].rows.length }}</span>
      </div>
      <div v-if="state.riskExample" class="notice gray"><span class="ms">info</span>가상의 제조업 사업장 예시예요. 판정 고치기와 보고서 받기도 똑같이 해 볼 수 있어요.</div>
      <div v-if="toCheck.length" class="notice">
        <span class="ms">visibility</span>
        <span>현장에서 한 번 더 봐 주세요<br><span style="font-size: 13px">사진이나 글로 안전조치를 확인하지 못한 큰 위험 {{ toCheck.length }}개{{ unanswered.length ? ` · 남은 것 ${unanswered.length}개` : ' · 다 답했어요' }}</span></span>
        <button type="button" class="act" @click="asking = true">답하기</button>
      </div>
      <p v-if="linked" class="pad cap" style="margin: 4px 0">현장 점검에서 답한 항목은 그 답으로 안전조치 상태를 정해요 (있어요 → 잘 되어 있음, 없어요 → 불충분).</p>

      <template v-for="g in groups" :key="g.key">
        <template v-if="g.rows.length">
          <div class="band"></div>
          <div class="sec-head"><h2 :style="{ color: g.color }">{{ g.label }} <span class="num">{{ g.rows.length }}</span></h2></div>
          <router-link v-for="r in g.rows" :key="r.번호" :to="`/assess/result/${r.번호}`" class="row">
            <Haz :type="r.재해유형" />
            <span class="main">
              <span class="t">{{ r.내용 }}</span>
              <span class="s" :style="sub(r).warn ? 'color: var(--notice-text)' : ''">{{ sub(r).text }}<span v-if="r.판정 !== r['AI 원안 위험성']" class="human"> · 사람이 고침</span></span>
            </span>
            <span class="ms chev">chevron_right</span>
          </router-link>
        </template>
      </template>
      <p class="foot">높음은 허용 불가로 바로 개선, 중간은 허용 불가로 7일 이내 개선, 낮음은 허용 가능이에요. 위험성은 안전조치 상태와 다치면으로 판단표가 정해요. AI 결과는 참고용이고, 최종 판단은 사업주와 안전 전문가의 확인이 필요해요.</p>
      <p class="foot" style="padding-top: 0">{{ DRAFT_NOTE }}</p>
    </template>

    <Cta v-if="state.riskOriginal"><router-link to="/assess/report" class="btn">보고서 확인하기</router-link></Cta>

    <Sheet v-if="asking" title="현장에서 확인해 주세요" @close="asking = false">
      <p>답하면 판정이 바로 바뀌어요. 답하지 않으면 높음과 '확인 필요'로 남아요.</p>
      <div v-for="r in toCheck" :key="r.번호" style="padding: 12px 20px; border-top: 1px solid var(--line)">
        <div style="font-size: 16px; font-weight: 500; line-height: 1.5">{{ r['확인 질문'] || r.내용 }}</div>
        <div class="cap" style="margin: 2px 0 10px">{{ r['확인 위치'] ? `확인 위치: ${r['확인 위치']} · ` : '' }}위험요인: {{ r.내용 }}</div>
        <div class="seg"><button v-for="a in ANS" :key="a.v" type="button" :class="{ on: state.answers[r.번호] === a.v }" @click="answer(r.번호, a.v)">{{ a.l }}</button></div>
      </div>
      <div class="btns" style="padding-top: 16px"><button type="button" class="btn sm" @click="asking = false">다 했어요</button></div>
    </Sheet>
    <Sheet v-if="showMatrix" title="판정 기준표" @close="showMatrix = false">
      <MatrixTable />
      <p class="cap" style="margin-top: 8px">출처: 고용노동부 「새로운 위험성평가 안내서」(2023) 3단계 판단법, 우리 팀 판정 기준</p>
    </Sheet>
  </main>
</template>
