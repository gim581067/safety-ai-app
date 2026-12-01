<script setup>
import { computed, reactive, ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Seg from '../components/Seg.vue'
import Sheet from '../components/Sheet.vue'
import AiTag from '../components/AiTag.vue'
import Thumb from '../components/Thumb.vue'
import MatrixTable from '../components/MatrixTable.vue'
import { state, ui, recompute, loadMeta, toast } from '../state.js'
import { plan, needsFix } from '../flow.js'
import { hazard, level, MEASURE , clone } from '../hazard.js'

const route = useRoute()
const router = useRouter()
const no = Number(route.params.no)
const row = computed(() => state.rows.find((r) => r.번호 === no))
const showMatrix = ref(false)
const saving = ref(false)
const e = state.edits[no] || {}
const r0 = state.rows.find((r) => r.번호 === no) || {}
const p0 = r0.번호 ? plan(r0) : { owner: '', due: '', interim: '', extra: [] }
const d = reactive({
  safety: e['안전조치 상태'] || r0['안전조치 상태'],
  harm: e.다치면 || r0.다치면,
  after: e['개선 후 안전조치 상태'] || r0['개선 후 안전조치 상태'],
  reason: e['고친 이유'] || '',
  owner: p0.owner, due: p0.due, interim: p0.interim,
  extra: clone(p0.extra || []),
})
const newExtra = reactive({ type: '관리적', text: '' })
onMounted(loadMeta)

const m = computed(() => ui.meta)
const now = computed(() => (m.value ? m.value.matrix[d.safety]?.[d.harm] : row.value?.판정) || '상')
const after = computed(() => (m.value ? m.value.matrix[d.after]?.[d.harm] : row.value?.['개선 후 위험성']) || '하')
const changedFromAi = computed(() => row.value && now.value !== row.value['AI 원안 위험성'])
const photoId = computed(() => (row.value?.사진번호 ? state.riskPhotoIds[row.value.사진번호 - 1] : ''))
const linkedChecks = computed(() => (state.checklist || []).filter((c) => (row.value?.['관련체크리스트_id'] || []).includes(c.id)))

function addExtra() {
  if (!newExtra.text.trim()) return
  d.extra.push({ type: newExtra.type, text: newExtra.text.trim() })
  newExtra.text = ''
}
async function save() {
  if (changedFromAi.value && !d.reason.trim()) { toast('판정을 바꿨다면 바꾼 이유를 한 줄 적어 주세요.'); return }
  saving.value = true
  state.edits = {
    ...state.edits,
    [no]: {
      '안전조치 상태': d.safety, 다치면: d.harm, '개선 후 안전조치 상태': d.after, '고친 이유': d.reason.trim(),
      담당: d.owner.trim(), 기한: d.due, '고치기 전까지': d.interim.trim(), '더한 대책': d.extra,
    },
  }
  try { await recompute(); router.push('/assess/result') } catch (err) { toast(err.message) } finally { saving.value = false }
}
</script>

<template>
  <main class="page has-cta">
    <TopBar :title="`위험요인 ${no}`" back="/assess/result">
      <template #right><button type="button" class="icon-btn" aria-label="판정 기준표" @click="showMatrix = true"><span class="ms">table_view</span></button></template>
    </TopBar>
    <div v-if="!row" class="empty">위험요인을 찾지 못했어요.<br><router-link to="/assess/result" class="link">판정 목록으로</router-link></div>
    <template v-else>
      <section class="head" style="padding-top: 12px">
        <div style="display: flex; align-items: center; gap: 6px; font-size: 14px; color: var(--text-2); margin-bottom: 8px">
          <span class="ms" style="font-size: 20px">{{ hazard(row.재해유형)[0] }}</span>{{ row.작업 }} · {{ row.재해유형 }}
        </div>
        <h1>{{ row.내용 }}</h1>
      </section>
      <div class="pad" style="display: flex; align-items: baseline; gap: 10px; margin: 8px 0 4px">
        <span class="risk nodot" :class="level(now).cls" style="font-size: 22px">{{ level(now).label }}</span>
        <span style="font-size: 15px; color: var(--text-2)">{{ level(now).desc }}</span>
        <span v-if="changedFromAi" class="human" style="margin-left: auto">사람이 고침 (AI: {{ level(row['AI 원안 위험성']).label }})</span>
      </div>

      <div v-if="photoId" class="big-photo"><Thumb :id="photoId" /></div>

      <div class="band"></div>
      <div class="sec-head"><h2>이렇게 판정했어요</h2><AiTag /></div>
      <p class="pad" style="margin: 4px 0 8px; font-size: 15px; line-height: 1.65; color: var(--text-2)">{{ row['판단 이유'] }}</p>
      <div class="kv" v-if="row['현재 안전조치']"><span class="k">지금 안전조치</span><span class="v">{{ row['현재 안전조치'] }}</span></div>
      <div class="kv"><span class="k">근거</span><span class="v">{{ row.근거 || '앱 법령 표에 없음' }}</span></div>
      <div class="kv"><span class="k">찾은 경로</span><span class="v">{{ row['찾은 경로'] }}{{ row['청취 기록번호'] ? ' · ' + row['청취 기록번호'] : '' }}</span></div>
      <div v-if="linkedChecks.length" class="kv"><span class="k">관련 점검</span><span class="v">{{ linkedChecks.map((c) => `${c.번호}번 ${c.결과 || (c.모름 ? '모르겠어요' : '점검 안 함')}`).join(', ') }}</span></div>

      <div class="field" style="padding-top: 16px"><span class="label">안전조치</span><Seg v-model="d.safety" :options="m?.safetyStates || []" label="안전조치" /></div>
      <div class="field"><span class="label">다친다면</span><Seg v-model="d.harm" :options="m?.severities || []" label="다친다면" /></div>
      <div v-if="changedFromAi || d.reason" class="field">
        <label for="reason">바꾼 이유</label>
        <input id="reason" v-model="d.reason" class="input" maxlength="120" placeholder="예: 현장에 덮개가 이미 있음">
        <div class="help">보고서의 판단 이유 뒤에 붙어요.</div>
      </div>
      <div class="pad"><button type="button" class="btn text" style="font-size: 14px" @click="showMatrix = true">판정 기준표 보기</button></div>

      <template v-if="needsFix({ 판정: now })">
        <div class="band"></div>
        <div class="sec-head"><h2>대책</h2><span class="cap">효과가 큰 순서: 없애기 → 막기 → 관리 → 보호구</span></div>
        <div class="row plain" style="align-items: flex-start">
          <span class="num" style="flex: none; width: 76px; font-size: 13px; font-weight: 700; color: var(--blue); padding-top: 2px">{{ MEASURE[row['대책 유형']] || row['대책 유형'] }}</span>
          <span class="main"><span class="t" style="font-size: 15px">{{ row.개선가이드 }}</span><span class="s"><AiTag /></span></span>
        </div>
        <div v-for="(x, k) in d.extra" :key="k" class="row plain" style="align-items: flex-start">
          <span style="flex: none; width: 76px; font-size: 13px; font-weight: 700; color: var(--text-2); padding-top: 2px">{{ MEASURE[x.type] || x.type }}</span>
          <span class="main"><span class="t" style="font-size: 15px">{{ x.text }}</span><span class="s">직접 더함</span></span>
          <button type="button" class="icon-btn" aria-label="대책 빼기" @click="d.extra.splice(k, 1)"><span class="ms" style="font-size: 20px">close</span></button>
        </div>
        <form class="field" style="display: grid; grid-template-columns: 116px 1fr auto; gap: 8px" @submit.prevent="addExtra">
          <select v-model="newExtra.type" class="select" aria-label="대책 종류"><option v-for="t in m?.measureTypes || []" :key="t" :value="t">{{ MEASURE[t] }}</option></select>
          <input v-model="newExtra.text" class="input" maxlength="120" placeholder="직접 대책 추가" aria-label="직접 대책">
          <button type="submit" class="btn gray sm" style="width: 64px">추가</button>
        </form>

        <div class="field"><label for="interim">고치기 전까지</label><input id="interim" v-model="d.interim" class="input" maxlength="120" placeholder="예: 그 구간 작업 중지"></div>
        <div class="field" style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px">
          <div><label for="owner">담당</label><input id="owner" v-model="d.owner" class="input" maxlength="20" placeholder="예: 현장소장 (역할로)"></div>
          <div><label for="due">기한</label><input id="due" v-model="d.due" class="input" type="date"></div>
        </div>
        <div class="field">
          <span class="label">고친 뒤 안전조치</span>
          <Seg v-model="d.after" :options="m?.safetyStates || []" label="고친 뒤 안전조치" />
          <div class="help">대책을 하면 위험성이 <span class="risk nodot" :class="level(after).cls">{{ level(after).label }}</span>(으)로 내려가요. 실제 결과는 고친 사진을 올리면 정해져요.</div>
        </div>
      </template>
    </template>

    <Cta v-if="row"><button type="button" class="btn" :disabled="saving" @click="save">저장</button></Cta>
    <Sheet v-if="showMatrix" title="판정 기준표" @close="showMatrix = false">
      <MatrixTable :state="d.safety" :severity="d.harm" />
      <p class="cap" style="margin-top: 8px">안전조치 상태와 다치면으로 위험성이 정해져요. AI는 두 값만 제안하고, 등급은 이 표로 프로그램이 계산해요.</p>
    </Sheet>
  </main>
</template>
