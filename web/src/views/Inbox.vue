<script setup>
import { computed, onMounted, ref } from 'vue'
import TopBar from '../components/TopBar.vue'
import Seg from '../components/Seg.vue'
import Sheet from '../components/Sheet.vue'
import Haz from '../components/Haz.vue'
import Thumb from '../components/Thumb.vue'
import AiTag from '../components/AiTag.vue'
import { state, ui, ensureSite, pullShared, toast } from '../state.js'
import { api } from '../api.js'
import { LANG_KO, timeAgo, todayISO } from '../hazard.js'

const tab = ref('new')
const open = ref(null)
const loading = ref(true)
const translating = ref(false)
const TYPE = { 떨어짐: '떨어짐', 넘어짐: '넘어짐', 끼임: '끼임', 맞음: '물체에 맞음', 감전: '감전', 기타: '기타' }

onMounted(async () => { try { await pullShared() } catch (e) { toast(e.message) } finally { loading.value = false } })
const list = computed(() => ui.reports.map((r, index) => ({ ...r, index })).reverse())
const fresh = computed(() => list.value.filter((r) => r.status === '새것'))
const handled = computed(() => list.value.filter((r) => r.status !== '새것'))

async function update(r, patch) {
  const res = await api.put(`/api/sites/${state.siteCode}/reports/${r.index}`, patch, { token: state.siteToken })
  ui.reports[r.index] = res
  if (open.value?.index === r.index) open.value = { ...res, index: r.index }
}
async function translate(r) {
  translating.value = true
  try {
    const res = await api.post('/api/ai/translate', { texts: [r.text], lang: 'ko' })
    await update(r, { textKo: res.texts[0] })
  } catch (e) { toast(e.message) } finally { translating.value = false }
}
const textOf = (r) => r.textKo || r.text
async function toAssessment(r) {
  // 근로자 청취 기록으로 넣는다 → 다음 AI 평가에 들어가고, 아차사고면 꼭 평가된다 (지침 제10조)
  const n = Math.max(state.interviewMax || 0, ...state.interviews.map((x) => parseInt(String(x.기록번호).replace('청취-', ''), 10) || 0)) + 1
  state.interviewMax = n
  state.interviews.push({ 기록번호: `청취-${String(n).padStart(2, '0')}`, 직군: '근로자 제보', 면담일: r.at.slice(0, 10), 경험담: `[${r.type}] ${textOf(r) || '사진 제보'}`, '근로자 의견': '', '평가자 의견': '', 아차사고: r.nearMiss ? '예' : '아니오' })
  await update(r, { status: '평가에 넣음' })
  toast('다음 평가의 근로자 청취에 넣었어요')
}
async function toAction(r) {
  state.actions = [{
    id: `rep-${r.id}`, recordId: 'report', no: 0, type: TYPE[r.type] || '기타', content: textOf(r) || `${r.type} 위험 제보`, task: '근로자 제보',
    measure: '현장 확인 후 대책 정하기', measureType: '관리적', extra: [], interim: '', risk: r.nearMiss ? '상' : '중', riskAfterPlan: '하',
    owner: '', due: todayISO(r.nearMiss ? 0 : 7), beforePhotoId: '', remotePhotoId: r.photoId, status: 'todo', createdAt: new Date().toISOString(),
  }, ...state.actions]
  await update(r, { status: '조치로', linked: `rep-${r.id}` })
  toast('조치 목록에 넣었어요')
}
async function archive(r) { await update(r, { status: '보관' }); toast('보관했어요') }
async function start() {
  try { await ensureSite(); await pullShared() } catch (e) { toast(e.message) }
}
</script>

<template>
  <main class="page">
    <TopBar title="근로자 제보" />
    <div v-if="!state.siteCode" class="empty">
      <span class="ms">campaign</span>근로자가 QR을 찍어 이름 없이 위험을 알릴 수 있어요.<br>먼저 현장 코드를 만들어 주세요.
      <div style="margin-top: 16px; display: flex; flex-direction: column; gap: 8px; align-items: center">
        <button type="button" class="btn sm" style="width: auto" @click="start">제보 받기 켜기</button>
      </div>
    </div>
    <template v-else>
      <div class="pad" style="padding-top: 8px; padding-bottom: 8px">
        <Seg v-model="tab" :options="[{ value: 'new', label: `새 제보 ${fresh.length}` }, { value: 'done', label: `처리한 것 ${handled.length}` }]" label="제보 보기" />
      </div>
      <div v-if="loading" class="empty"><span class="spin" style="margin: 0 auto"></span></div>
      <div v-else-if="!(tab === 'new' ? fresh : handled).length" class="empty"><span class="ms">inbox</span>{{ tab === 'new' ? '새 제보가 없어요.' : '처리한 제보가 없어요.' }}</div>
      <button v-for="r in (tab === 'new' ? fresh : handled)" :key="r.id" type="button" class="row" @click="open = r">
        <span v-if="r.photoId" class="photo" style="width: 52px; height: 52px; border-radius: 8px"><Thumb :id="r.photoId" :code="state.siteCode" remote /></span>
        <Haz v-else :type="TYPE[r.type]" />
        <span class="main">
          <span class="t" style="font-size: 15px">{{ textOf(r) || `${r.type} 위험` }}</span>
          <span class="s">{{ r.type }}{{ r.nearMiss ? ' · 다칠 뻔함' : '' }} · {{ timeAgo(r.at) }}{{ r.lang !== 'ko' ? ' · ' + (LANG_KO[r.lang] || r.lang) : '' }}{{ r.status !== '새것' ? ' · ' + r.status : '' }}</span>
        </span>
        <span class="ms chev">chevron_right</span>
      </button>
      <div class="band"></div>
      <router-link to="/print/qr" class="row"><span class="ms lead-icon">qr_code_2</span><span class="main"><span class="t">QR 포스터 인쇄</span></span><span class="ms chev">chevron_right</span></router-link>
    </template>

    <Sheet v-if="open" :title="`${open.type} 위험 제보`" @close="open = null">
      <div v-if="open.photoId" class="big-photo"><Thumb :id="open.photoId" :code="state.siteCode" remote /></div>
      <div class="kv"><span class="k">받은 때</span><span class="v">{{ timeAgo(open.at) }}</span></div>
      <div class="kv"><span class="k">다칠 뻔했나요</span><span class="v" :style="open.nearMiss ? 'color: var(--high); font-weight: 700' : ''">{{ open.nearMiss ? '네 (아차사고)' : '아니요' }}</span></div>
      <div v-if="open.text" class="kv"><span class="k">설명</span><span class="v">{{ open.text }}</span></div>
      <div v-if="open.textKo" class="kv"><span class="k">한국어</span><span class="v">{{ open.textKo }} <AiTag label="AI 번역" /></span></div>
      <div v-if="open.text && open.lang !== 'ko' && !open.textKo" class="pad"><button type="button" class="btn line sm" :disabled="translating" @click="translate(open)"><span v-if="translating" class="spin"></span>한국어로 번역</button></div>
      <p v-if="open.nearMiss" class="cap" style="margin-top: 12px">다칠 뻔한 일은 위험성평가에 꼭 넣어야 해요 (지침 제10조).</p>
      <div v-if="open.status === '새것'" style="display: flex; flex-direction: column; gap: 8px; padding: 12px 20px 0">
        <button type="button" class="btn sm" @click="toAssessment(open)">평가에 넣기</button>
        <button type="button" class="btn line sm" @click="toAction(open)">조치로 바로 만들기</button>
        <button type="button" class="btn text" style="width: 100%" @click="archive(open)">보관</button>
      </div>
      <p v-else class="pad cap" style="margin-top: 12px">처리: {{ open.status }}</p>
    </Sheet>
  </main>
</template>
