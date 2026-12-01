<script setup>
import { STEPS, DRAFT_NOTE } from '../steps.js'
import { reactive, computed } from 'vue'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Seg from '../components/Seg.vue'
import { state, toast } from '../state.js'

const blank = () => ({ 직군: '', 면담일: '', 경험담: '', '근로자 의견': '', '평가자 의견': '', 아차사고: '아니오' })
const form = reactive(blank())

// ai/interview.py clean()과 같은 규칙. 번호는 지운 번호를 다시 쓰지 않게 가장 큰 번호 다음으로 (원래 앱의 알려진 문제 21번)
function nextNo() {
  const nums = state.interviews.map((r) => parseInt(String(r.기록번호).replace('청취-', ''), 10)).filter((n) => !isNaN(n))
  const used = state.interviewMax || 0
  const n = Math.max(used, ...nums, 0) + 1
  state.interviewMax = n
  return `청취-${String(n).padStart(2, '0')}`
}
function add() {
  const rec = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, String(v || '').trim()]))
  if (!rec.직군 && !rec.경험담 && !rec['근로자 의견'] && !rec['평가자 의견']) { toast('직군, 경험담, 의견 중 하나 이상 적어 주세요.'); return }
  state.interviews.push({ 기록번호: nextNo(), ...rec, 면담일: rec.면담일.slice(0, 10) })
  Object.assign(form, blank())
  toast('청취 기록을 넣었어요')
}
function remove(no) { state.interviews = state.interviews.filter((r) => r.기록번호 !== no) }
const near = computed(() => state.interviews.filter((r) => r.아차사고 === '예').length)
</script>

<template>
  <main class="page has-cta">
    <TopBar title="근로자 청취" :step="{ kind: state.assess.kind + '평가', n: 1 }" />
    <section class="head">
      <h1>근로자에게 들은 이야기가 있나요?</h1>
      <p>다칠 뻔한 일(아차사고)은 위험성평가에 꼭 들어가요. 서명은 종이 면담 기록지에만 받아요.</p>
    </section>
    <div class="notice"><span class="ms">error</span>이름·병명·치료 내용은 적지 마세요.</div>

    <form @submit.prevent="add">
      <div class="field" style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px">
        <div><label for="job">직군</label><input id="job" v-model="form.직군" class="input" maxlength="30" placeholder="예: 하역 담당"></div>
        <div><label for="day">면담일</label><input id="day" v-model="form.면담일" class="input" type="date"></div>
      </div>
      <div class="field"><label for="story">경험담</label><textarea id="story" v-model="form.경험담" class="textarea" maxlength="400" placeholder="언제·어디서·무엇을·어떻게 (예: 하역장 입구에서 지게차가 갑자기 후진해 부딪힐 뻔함)"></textarea></div>
      <div class="field"><label for="wn">근로자 의견</label><input id="wn" v-model="form['근로자 의견']" class="input" maxlength="200" placeholder="예: 보행 통로를 따로 표시해 주면 좋겠음"></div>
      <div class="field"><label for="rn">평가자 의견</label><input id="rn" v-model="form['평가자 의견']" class="input" maxlength="200" placeholder="예: 통로 분리와 유도자 배치 검토"></div>
      <div class="field"><span class="label">다칠 뻔한 일(아차사고)인가요?</span><Seg v-model="form.아차사고" :options="[{ value: '예', label: '네' }, { value: '아니오', label: '아니요' }]" label="아차사고" /></div>
      <div class="pad" style="margin-top: 4px"><button type="submit" class="btn line sm">청취 넣기</button></div>
    </form>

    <template v-if="state.interviews.length">
      <div class="band" style="margin-top: 20px"></div>
      <div class="sec-head"><h2>청취 <span class="num">{{ state.interviews.length }}</span>건</h2><span class="cap">아차사고 {{ near }}건</span></div>
      <div v-for="r in state.interviews" :key="r.기록번호" class="row plain" style="align-items: flex-start">
        <span class="main">
          <span class="t">{{ r.기록번호 }} · {{ r.직군 || '직군 없음' }}<span v-if="r.아차사고 === '예'" style="color: var(--high); font-size: 13px; font-weight: 700"> · 아차사고</span></span>
          <span class="s">{{ [r.경험담, r['근로자 의견'] && '근로자: ' + r['근로자 의견'], r['평가자 의견'] && '평가자: ' + r['평가자 의견']].filter(Boolean).join(' / ') }}</span>
        </span>
        <button type="button" class="btn text" style="color: var(--text-3); font-size: 14px; height: 32px" @click="remove(r.기록번호)">지우기</button>
      </div>
    </template>

    <Cta><router-link to="/assess/site" class="btn">다 적었어요</router-link></Cta>
  </main>
</template>
