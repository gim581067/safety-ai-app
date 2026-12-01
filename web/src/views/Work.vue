<script setup>
import { STEPS, DRAFT_NOTE } from '../steps.js'
import { clone } from '../hazard.js'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import AiTag from '../components/AiTag.vue'
import Sheet from '../components/Sheet.vue'
import { state, ui, loadMeta, toast, refreshRemaining } from '../state.js'
import { api } from '../api.js'

const router = useRouter()
const meta = ref(null)
const saved = state.site || {}
const form = reactive({ industry: saved.업종 || '', workers: saved.근로자수 || 10 })
// 작업 줄: {작업, 하는 일, 설비·장비, 물질, 직접}  (ai/tasks.py와 같은 모양)
const rows = ref(clone(saved.작업상세 || (saved.주요작업 || []).map((t) => ({ 작업: t, '하는 일': '', '설비·장비': '', 물질: '', 직접: true }))))
const aiPicked = ref([])
const oneLine = ref('')
const finding = ref(false)
const custom = ref('')
const askReset = ref(false)
const showIndustry = ref(!saved.업종)

onMounted(async () => {
  meta.value = await loadMeta()
  if (!form.industry) form.industry = meta.value.industries[0]
  refreshRemaining()
})

const options = computed(() => (meta.value?.taskOptions?.[form.industry]) || [])
const preset = computed(() => options.value.map((o) => o.작업))
const picked = computed(() => rows.value.map((r) => r.작업))
const MAX = computed(() => meta.value?.maxTasks || 15)

watch(() => form.industry, (now, before) => {
  if (before && now !== before) rows.value = rows.value.filter((r) => r.직접)
})

function hints(name) {
  const o = options.value.find((x) => x.작업 === name)
  const d = meta.value?.taskHints || {}
  return { '하는 일': o?.['하는 일'] || d['하는 일'], '설비·장비': o?.['설비·장비'] || d['설비·장비'], 물질: o?.물질 || d.물질 }
}
function toggle(name) {
  const i = rows.value.findIndex((r) => r.작업 === name)
  if (i >= 0) rows.value.splice(i, 1)
  else if (rows.value.length >= MAX.value) toast(`작업은 ${MAX.value}개까지 넣을 수 있어요.`)
  else rows.value.push({ 작업: name, '하는 일': '', '설비·장비': '', 물질: '', 직접: false })
}
function addCustom(name = custom.value) {
  name = String(name).trim()
  if (!name) return
  if (picked.value.includes(name)) { toast('이미 고른 작업이에요.'); return }
  if (rows.value.length >= MAX.value) { toast(`작업은 ${MAX.value}개까지 넣을 수 있어요.`); return }
  rows.value.push({ 작업: name, '하는 일': '', '설비·장비': '', 물질: '', 직접: !preset.value.includes(name) })
  custom.value = ''
}
function removeRow(name) { rows.value = rows.value.filter((r) => r.작업 !== name) }

async function find() {
  if (!oneLine.value.trim()) { toast('하는 일을 한 줄로 적어 주세요.'); return }
  finding.value = true
  try {
    const res = await api.post('/api/ai/find-tasks', { industry: form.industry, text: oneLine.value, options: preset.value })
    aiPicked.value = [...res.picked, ...res.extra]
    for (const n of res.picked) if (!picked.value.includes(n)) toggle(n)
    for (const n of res.extra) addCustom(n)
    // 고른 작업의 '하는 일'이 비어 있으면 적은 한 줄을 넣어 둔다
    for (const r of rows.value) if (aiPicked.value.includes(r.작업) && !r['하는 일']) r['하는 일'] = oneLine.value.trim().slice(0, 80)
    ui.remaining = res.remaining
    toast(aiPicked.value.length ? `AI가 작업 ${aiPicked.value.length}개를 골랐어요` : '맞는 작업을 찾지 못했어요. 아래에서 직접 골라 주세요.')
  } catch (e) { toast(e.message) } finally { finding.value = false }
}

const missing = computed(() => rows.value.filter((r) => !r['하는 일']).map((r) => r.작업))

function newSite() {
  const detail = rows.value.map((r) => ({ 작업: r.작업, '하는 일': r['하는 일'].trim(), '설비·장비': r['설비·장비'].trim(), 물질: r.물질.trim(), 직접: !!r.직접 }))
  return { 업종: form.industry, 근로자수: Math.max(1, parseInt(form.workers, 10) || 1), 주요작업: detail.map((r) => r.작업), 작업상세: detail }
}
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)

function next() {
  if (!rows.value.length) { toast('작업을 하나 이상 골라 주세요.'); return }
  const site = newSite()
  const old = state.checklistSite
  // 작업이 바뀌었는데 예전 점검 항목·판정이 있으면 먼저 묻는다 (원래 앱의 알려진 문제 6번)
  if ((state.checklist || state.riskOriginal) && old && !same({ ...old, 작업상세: undefined }, { ...site, 작업상세: undefined })) {
    askReset.value = true
    return
  }
  state.site = site
  router.push('/assess/law')
}
function confirmReset() {
  Object.assign(state, { site: newSite(), checklist: null, checklistOriginal: null, checklistSite: null, checklistExample: false, riskOriginal: null, riskExample: '', answers: {}, edits: {}, rows: [] })
  askReset.value = false
  router.push('/assess/law')
}
</script>

<template>
  <main class="page has-cta">
    <TopBar title="사업장 정보" back="/" :step="{ kind: state.assess.kind + '평가', n: 1 }" />
    <section class="head">
      <h1>{{ STEPS[0].name }}</h1>
      <p>{{ STEPS[0].lead }}</p>
    </section>
    <div class="sec-head" style="padding-top: 4px"><h2>어떤 작업을 평가할까요?</h2><span class="cap">여러 개 골라도 돼요</span></div>

    <div class="field">
      <label for="oneline">하는 일을 한 줄로 적으면 AI가 작업을 찾아 드려요</label>
      <textarea id="oneline" v-model="oneLine" class="textarea" rows="2" maxlength="300" placeholder="예: 3층 외벽 칠하고, 크레인으로 페인트 통 올려요. 비계 위에서 해요" style="min-height: 76px"></textarea>
      <div style="display: flex; align-items: center; justify-content: space-between; margin-top: 8px; gap: 12px">
        <span class="cap">{{ aiPicked.length ? `AI가 작업 ${aiPicked.length}개를 골랐어요` : (ui.remaining !== null ? `AI 오늘 ${ui.remaining}번 남음` : '') }}</span>
        <button type="button" class="btn xs gray" :disabled="finding || !meta?.hasAiKey" @click="find">
          <span v-if="finding" class="spin" style="width: 16px; height: 16px"></span>작업 찾기
        </button>
      </div>
    </div>

    <div class="band"></div>

    <div class="sec-head">
      <h2>{{ form.industry }}에서 자주 하는 작업</h2>
      <button type="button" class="more" @click="showIndustry = !showIndustry">{{ showIndustry ? '닫기' : '업종 바꾸기' }}</button>
    </div>
    <div v-if="showIndustry" class="field" style="display: grid; grid-template-columns: 1fr 120px; gap: 8px">
      <div>
        <label for="industry">업종</label>
        <select id="industry" v-model="form.industry" class="select">
          <option v-for="i in meta?.industries || []" :key="i" :value="i">{{ i }}</option>
        </select>
      </div>
      <div>
        <label for="workers">근로자 수</label>
        <input id="workers" v-model="form.workers" class="input num" type="number" min="1" max="100000" inputmode="numeric">
      </div>
    </div>
    <p v-else class="pad cap" style="margin: 0 0 4px">근로자 {{ form.workers }}명</p>

    <div role="group" aria-label="작업 목록">
      <button v-for="name in preset" :key="name" type="button" class="check" :class="{ on: picked.includes(name) }" :aria-pressed="picked.includes(name)" @click="toggle(name)">
        <span class="box"><span class="ms">check</span></span>
        <span class="t">{{ name }}</span>
        <AiTag v-if="aiPicked.includes(name)" label="AI 추천" />
      </button>
      <p v-if="!preset.length" class="pad cap">이 업종은 아직 작업 목록이 없어요. 아래에 직접 적어 주세요.</p>
    </div>

    <form class="field" style="display: flex; gap: 8px; margin-top: 4px" @submit.prevent="addCustom()">
      <input v-model="custom" class="input" maxlength="40" placeholder="목록에 없는 작업 직접 적기" aria-label="목록에 없는 작업 직접 적기">
      <button type="submit" class="btn gray sm" style="width: 72px; flex: none">추가</button>
    </form>

    <template v-if="rows.length">
      <div class="band"></div>
      <div class="sec-head"><h2>고른 작업을 자세히 적어 주세요</h2></div>
      <p class="pad cap" style="margin: 0 0 8px">자세히 적을수록 AI가 위험을 더 정확히 찾아요. 이름·회사 내부 문서 번호는 적지 마세요.</p>
      <div v-for="r in rows" :key="r.작업" style="padding: 12px 0 8px; border-top: 1px solid var(--line)">
        <div class="pad" style="display: flex; align-items: center; justify-content: space-between; gap: 8px">
          <strong style="font-size: 16px">{{ r.작업 }}<span v-if="r.직접" class="cap" style="font-weight: 400"> · 직접 적음</span>
            <AiTag v-if="aiPicked.includes(r.작업)" label="AI 추천" style="margin-left: 6px" /></strong>
          <button type="button" class="btn text" style="color: var(--text-3); font-size: 14px" @click="removeRow(r.작업)">빼기</button>
        </div>
        <div class="field" style="padding-top: 4px"><input v-model="r['하는 일']" class="input" maxlength="120" :placeholder="hints(r.작업)['하는 일']" :aria-label="`${r.작업}: 무슨 일을 하나요?`"></div>
        <div class="field" style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding-top: 0">
          <input v-model="r['설비·장비']" class="input" maxlength="80" :placeholder="hints(r.작업)['설비·장비']" :aria-label="`${r.작업}: 쓰는 설비·장비`">
          <input v-model="r.물질" class="input" maxlength="80" :placeholder="hints(r.작업).물질" :aria-label="`${r.작업}: 쓰는 물질`">
        </div>
      </div>
      <div v-if="missing.length" class="notice"><span class="ms">lightbulb</span>'{{ missing.join(', ') }}'의 하는 일이 비어 있어요. 자세히 적을수록 AI가 위험을 더 정확히 찾아요.</div>
    </template>

    <div class="band"></div>
    <router-link to="/assess/interview" class="row">
      <span class="ms lead-icon">record_voice_over</span>
      <span class="main"><span class="t">근로자 청취 (선택)</span><span class="s">다칠 뻔한 일은 평가에 꼭 들어가요</span></span>
      <span class="r num">{{ state.interviews.length ? `${state.interviews.length}건` : '' }}</span><span class="ms chev">chevron_right</span>
    </router-link>

    <p class="foot">{{ DRAFT_NOTE }}</p>
    <Cta>
      <button type="button" class="btn" :disabled="!rows.length" @click="next">{{ rows.length ? `${rows.length}개 작업 평가하기` : '작업을 골라 주세요' }}</button>
    </Cta>

    <Sheet v-if="askReset" title="작업이 바뀌었어요" @close="askReset = false">
      <p>업종·근로자 수·작업이 바뀌면 예전 점검 항목과 판정이 맞지 않아요. 점검 항목부터 새로 만들까요?</p>
      <div class="btns"><button class="btn line sm" type="button" @click="askReset = false">취소</button><button class="btn sm" type="button" @click="confirmReset">새로 만들기</button></div>
    </Sheet>
  </main>
</template>
