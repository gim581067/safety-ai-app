<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import Risk from '../../components/Risk.vue'
import Sheet from '../../components/Sheet.vue'
import MatrixTable from '../../components/MatrixTable.vue'
import { state, recompute, toast } from '../../state.js'
import { plan, needsFix } from '../../flow.js'
import { dueText, hazard, dayLabel } from '../../hazard.js'

const router = useRouter()
const showMatrix = ref(false)
onMounted(() => { if (state.riskOriginal && !state.rows.length) recompute().catch((e) => toast(e.message)) })
const rows = computed(() => [...state.rows].sort((a, b) => ['상', '중', '하'].indexOf(a.판정) - ['상', '중', '하'].indexOf(b.판정)))
const count = (k) => state.rows.filter((r) => r.판정 === k).length
const fix = computed(() => state.rows.filter(needsFix).length)
const toCheck = computed(() => state.rows.filter((r) => r['현장 확인 대상']))
const ANS = [{ v: '있음', l: '있어요' }, { v: '없음', l: '없어요' }, { v: '모름', l: '모르겠어요' }]
async function answer(no, value) {
  state.answers = { ...state.answers, [no]: value }
  try { await recompute() } catch (e) { toast(e.message) }
}
import { STEPS as SIX } from '../../steps.js'
</script>

<template>
  <main class="page">
    <header class="dpage-head">
      <div>
        <div class="date">평가 › {{ state.assess.kind }}평가 · {{ dayLabel(state.assess.startedAt.slice(0, 10), false) }} 시작</div>
        <h1>{{ state.rows.length ? `위험요인 ${state.rows.length}개 중 ${fix}개는 고쳐야 해요` : '아직 판정이 없어요' }}</h1>
      </div>
    </header>
    <ol class="dsteps6 dcard" style="display: grid; margin: 0 0 20px; padding: 0 12px; border-radius: 14px" aria-label="진행 단계">
      <li v-for="s in SIX" :key="s.n" :class="{ done: s.n < 5, cur: s.n === 5 }"><router-link :to="s.to"><span class="no">{{ s.n < 5 ? '' : s.n }}<span v-if="s.n < 5" class="ms" aria-hidden="true">check</span></span>{{ s.name }}</router-link></li>
    </ol>

    <div v-if="!state.riskOriginal" class="dcard empty"><span class="ms">fact_check</span>아직 판정이 없어요.<br><router-link to="/assess/risk" class="link">AI 초안 만들기</router-link></div>
    <template v-else>
      <div style="display: flex; flex-direction: column; gap: 20px">
        <div v-if="state.riskExample" class="notice gray" style="margin: 0"><span class="ms">info</span>가상의 제조업 사업장 예시예요. 판정 고치기와 보고서 받기도 똑같이 해 볼 수 있어요.</div>
        <section v-if="toCheck.length" class="dcard">
          <div class="dcard-head"><div><h2>현장에서 한 번 더 봐 주세요</h2><div class="sub">사진이나 글로 안전조치를 확인하지 못한 큰 위험이에요. 답하면 판정이 바로 바뀌어요.</div></div></div>
          <div v-for="r in toCheck" :key="r.번호" style="display: flex; flex-wrap: wrap; align-items: center; gap: 12px 24px; padding: 12px 24px 16px; border-top: 1px solid #F2F4F6">
            <div style="flex: 1 1 360px; min-width: 0"><div style="font-size: 15px; font-weight: 500; line-height: 1.5">{{ r['확인 질문'] || r.내용 }}</div><div class="cap">{{ r['확인 위치'] ? `확인 위치: ${r['확인 위치']}` : r.내용 }}</div></div>
            <div class="seg" style="flex: 0 0 320px"><button v-for="a in ANS" :key="a.v" type="button" :class="{ on: state.answers[r.번호] === a.v }" @click="answer(r.번호, a.v)">{{ a.l }}</button></div>
          </div>
        </section>
        <section class="dcard">
          <div class="dcard-head">
            <div class="legend num" style="margin: 0; font-size: 15px"><span><i style="background: #D92D20"></i>높음 {{ count('상') }}</span><span><i style="background: #F79009"></i>중간 {{ count('중') }}</span><span><i style="background: #D1D6DB"></i>낮음 {{ count('하') }}</span></div>
            <button type="button" class="link" @click="showMatrix = true">판정 기준표</button>
          </div>
          <div class="dtable-wrap">
            <table class="dtable">
              <thead><tr><th scope="col">유형</th><th scope="col">위험요인</th><th scope="col">위험성</th><th scope="col">안전조치</th><th scope="col">다친다면</th><th scope="col">담당</th><th scope="col">기한</th></tr></thead>
              <tbody>
                <tr v-for="r in rows" :key="r.번호" class="clk" @click="router.push(`/assess/result/${r.번호}`)">
                  <td class="nowrap"><span class="haz-cell"><span class="ms" aria-hidden="true">{{ hazard(r.재해유형)[0] }}</span>{{ hazard(r.재해유형)[1] }}</span></td>
                  <td><span style="font-weight: 500">{{ r.내용 }}</span><span class="sub">{{ r.작업 }}{{ r['현장 확인 대상'] && !state.answers[r.번호] ? ' · 확인 필요' : '' }}</span></td>
                  <td class="nowrap"><Risk :value="r.판정" /><span v-if="r.판정 !== r['AI 원안 위험성']" class="sub">사람이 고침</span></td>
                  <td class="nowrap" style="color: var(--text-2)">{{ r['안전조치 상태'] }}</td>
                  <td class="nowrap" style="color: var(--text-2)">{{ r.다치면 }}</td>
                  <td class="nowrap" :style="needsFix(r) && !plan(r).owner ? 'color: var(--notice-text)' : 'color: var(--text-2)'">{{ needsFix(r) ? (plan(r).owner || '정해 주세요') : '-' }}</td>
                  <td class="nowrap" style="color: var(--text-2)">{{ needsFix(r) ? dueText(plan(r).due) : '-' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="dcard-foot">줄을 누르면 판단 근거, 판정 고치기, 대책·담당·기한을 볼 수 있어요. 높음은 바로, 중간은 7일 안에 고쳐요. AI는 안전조치 상태와 다친다면만 제안하고 등급은 판단표로 계산해요.</div>
        </section>
        <div style="display: flex; justify-content: space-between; gap: 8px">
          <router-link to="/assess/risk" class="dbtn">이전</router-link>
          <router-link to="/assess/report" class="dbtn primary">보고서 확인하기</router-link>
        </div>
      </div>
    </template>
    <Sheet v-if="showMatrix" title="판정 기준표" @close="showMatrix = false">
      <MatrixTable />
      <p class="cap" style="margin-top: 8px">출처: 고용노동부 「새로운 위험성평가 안내서」(2023) 3단계 판단법, 우리 팀 판정 기준</p>
    </Sheet>
  </main>
</template>
