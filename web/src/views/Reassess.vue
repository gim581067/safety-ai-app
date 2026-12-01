<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Sheet from '../components/Sheet.vue'
import Haz from '../components/Haz.vue'
import Seg from '../components/Seg.vue'
import { state, resetAssessment, recompute, toast } from '../state.js'
import { dayLabel, isOverdue , clone } from '../hazard.js'

const route = useRoute()
const router = useRouter()
const hasRecords = state.records.length > 0
const from = ref(route.query.from || state.records[0]?.id || '')
const rec = computed(() => state.records.find((r) => r.id === from.value))
const kind = ref(route.query.kind || (hasRecords ? '수시' : '최초'))
const reason = ref('')
const notifyWorkers = ref(true)
const busyAsk = ref(false)
const KINDS = [
  { value: '최초', title: '최초평가', desc: '처음 작업을 시작하기 전' },
  { value: '수시', title: '수시평가', desc: '새 작업, 설비·재료·방법 변경, 사고·제보가 있을 때' },
  { value: '정기', title: '정기평가', desc: '최초평가 다음 해부터 매년 1번 이상' },
  { value: '상시', title: '근로자 참여 평가 (상시평가)', desc: '매월 실제 작업하는 근로자와 함께' },
]
const REASONS = ['새 작업', '설비·기계', '재료', '작업 방법', '사고·아차사고', '근로자 제보']

// 지난 평가 항목마다: 다시 점검 / 그대로 / 빼기 (기본: 조치가 안 끝났거나 높음이면 다시 점검)
const choice = ref({})
function defaultChoice(r) {
  const a = state.actions.find((x) => x.recordId === rec.value?.id && x.no === r.번호)
  if (a && a.status !== 'done') return 'check'
  return r.판정 === '상' ? 'check' : 'keep'
}
const items = computed(() => (rec.value?.rows || []).map((r) => {
  const a = state.actions.find((x) => x.recordId === rec.value.id && x.no === r.번호)
  const why = a ? (a.status === 'done' ? '고친 뒤 상태 확인' : isOverdue(a.due) ? '조치 기한이 지났어요' : '조치하는 중') : r.판정 === '하' ? '바뀐 것 없으면 그대로' : ''
  return { r, why, c: choice.value[r.번호] || defaultChoice(r) }
}))
const count = (c) => items.value.filter((x) => x.c === c).length
function set(no, c) { choice.value = { ...choice.value, [no]: c } }

function start() {
  if (kind.value === '수시' && !reason.value) { toast('다시 평가하는 이유를 골라 주세요.'); return }
  const base = rec.value
  resetAssessment({ kind: kind.value, reason: reason.value, keepSite: false })
  if (base && kind.value !== '최초') {
    state.site = clone(base.site)
    state.siteName = state.siteName || base.siteName
    // 그대로·다시 점검 줄만 가져온다. 다시 점검 줄은 '현장에서 확인해 주세요'로 묻는다 (답하면 판정이 바뀜)
    const kept = items.value.filter((x) => x.c !== 'drop').map((x, i) => {
      const r = clone(x.r)
      r.번호 = i + 1
      if (x.c === 'check') {
        r['확인 필요'] = true
        r['확인 질문'] = `지난 평가 뒤로 '${r.내용}'을(를) 막는 안전조치가 지금 있나요?`
        r['확인 위치'] = r.작업 || ''
      }
      r['관련체크리스트_id'] = []
      r.사진번호 = 0
      r['AI 원안 위험성'] = r.판정
      return r
    })
    state.riskOriginal = kept.length ? { 사진파일: null, 위험요인: kept } : null
    state.work = `지난 ${base.kind}평가(${base.date})를 이어서 다시 평가함. 이유: ${reason.value || kind.value}`
  }
  if (notifyWorkers.value) {
    state.shareLogs = [{ id: Math.random().toString(36).slice(2), method: '평가 일정 미리 알림', at: new Date().toISOString(), note: `${kind.value}평가${reason.value ? ' · ' + reason.value : ''}` }, ...state.shareLogs]
  }
  if (!base || kind.value === '최초' || reason.value === '새 작업') { router.push('/assess/site'); return }
  recompute().catch(() => {})
  router.push(count('check') ? '/assess/result' : '/assess/risk')
}
</script>

<template>
  <main class="page has-cta">
    <TopBar title="새 평가" back="/" />
    <section class="head"><h1>어떤 평가를 할까요?</h1></section>
    <div role="radiogroup" aria-label="평가 구분">
      <button v-for="k in KINDS" :key="k.value" type="button" role="radio" class="row" :aria-checked="kind === k.value" :disabled="k.value === '최초' && hasRecords" :style="k.value === '최초' && hasRecords ? 'opacity: 0.45' : ''" @click="kind = k.value">
        <span style="flex: none; width: 22px; height: 22px; border-radius: 50%; box-sizing: border-box" :style="kind === k.value ? 'border: 7px solid var(--blue)' : 'border: 2px solid var(--line-2)'"></span>
        <span class="main"><span class="t">{{ k.title }}</span><span class="s">{{ k.value === '최초' && hasRecords ? '이미 했어요' : k.desc }}</span></span>
      </button>
    </div>
    <template v-if="kind === '수시'">
      <div class="field" style="padding-top: 16px"><span class="label">다시 평가하는 이유</span>
        <div class="chips"><button v-for="r in REASONS" :key="r" type="button" :class="{ on: reason === r }" @click="reason = r">{{ r }}</button></div>
      </div>
    </template>

    <template v-if="rec && kind !== '최초'">
      <div class="band" style="margin-top: 16px"></div>
      <section class="head" style="padding-top: 12px">
        <div class="eyebrow">{{ dayLabel(rec.date, false) }} {{ rec.kind }}평가에서 불러왔어요</div>
        <h1 style="font-size: 20px">{{ items.length }}개 중 {{ count('check') }}개만 다시 점검해요</h1>
      </section>
      <div v-if="state.records.length > 1" class="field" style="padding-top: 0"><select v-model="from" class="select" aria-label="불러올 평가"><option v-for="r in state.records" :key="r.id" :value="r.id">{{ r.date }} {{ r.kind }}평가</option></select></div>
      <div v-for="x in items" :key="x.r.번호" style="padding: 10px 20px; border-top: 1px solid var(--line)">
        <div style="display: flex; gap: 12px; align-items: flex-start; margin-bottom: 8px">
          <Haz :type="x.r.재해유형" />
          <span style="flex: 1"><span style="display: block; font-size: 15px; font-weight: 500">{{ x.r.내용 }}</span><span class="cap">{{ x.why }}</span></span>
        </div>
        <Seg :model-value="x.c" :options="[{ value: 'check', label: '다시 점검' }, { value: 'keep', label: '그대로' }, { value: 'drop', label: '빼기' }]" label="이 항목" @update:model-value="(v) => set(x.r.번호, v)" />
      </div>
      <p class="pad cap num" style="margin-top: 8px">다시 점검 {{ count('check') }} · 그대로 {{ count('keep') }} · 빼기 {{ count('drop') }}</p>
    </template>

    <button type="button" class="check" :class="{ on: notifyWorkers }" style="margin-top: 8px" @click="notifyWorkers = !notifyWorkers">
      <span class="box"><span class="ms">check</span></span><span class="t" style="font-size: 15px">평가 일정을 근로자에게 미리 알리기</span>
    </button>

    <Cta><button type="button" class="btn" @click="(state.site || state.checklist || state.riskOriginal) ? (busyAsk = true) : start()">
      {{ !rec || kind === '최초' || reason === '새 작업' ? '다음: 작업 고르기' : count('check') ? `다시 점검 ${count('check')}개 시작` : '다음: 현장 사진' }}
    </button></Cta>

    <Sheet v-if="busyAsk" title="하던 평가가 있어요" @close="busyAsk = false">
      <p>새 평가를 시작하면 마치지 않은 평가는 지워져요. 마친 평가 기록은 그대로 남아요.</p>
      <div class="btns"><button class="btn line sm" type="button" @click="busyAsk = false">취소</button><button class="btn sm" type="button" @click="busyAsk = false; start()">새로 시작</button></div>
    </Sheet>
  </main>
</template>
