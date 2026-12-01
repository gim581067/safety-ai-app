<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import AiTag from '../components/AiTag.vue'
import Thumb from '../components/Thumb.vue'
import PhotoPicker from '../components/PhotoPicker.vue'
import { state, ui, loadMeta, toast } from '../state.js'
import { api } from '../api.js'
import { photoStore, small } from '../photos.js'
import { hazard, level, MEASURE, dueText, dayLabel } from '../hazard.js'

const route = useRoute()
const router = useRouter()
const a = computed(() => state.actions.find((x) => x.id === route.params.id))
const after = ref(a.value?.afterPhotoId ? [a.value.afterPhotoId] : [])
const checking = ref(false)
onMounted(loadMeta)

const record = computed(() => state.records.find((r) => r.id === a.value?.recordId))
const row = computed(() => record.value?.rows.find((r) => r.번호 === a.value?.no))
// 고친 뒤 판정: 안전조치 '잘 되어 있음' × 그 위험의 다치면 (판단표 그대로)
const riskAfter = computed(() => (ui.meta && row.value ? ui.meta.matrix['잘 되어 있음'][row.value.다치면] : '하'))

async function aiCheck() {
  if (!after.value.length) { toast('고친 뒤 사진을 먼저 올려 주세요.'); return }
  checking.value = true
  try {
    const afterData = await photoStore.get(after.value[0])
    const beforeData = a.value.beforePhotoId ? await photoStore.get(a.value.beforePhotoId) : null
    const res = await api.post('/api/ai/fix-check', {
      after: await small(afterData), before: beforeData ? await small(beforeData) : null, hazard: a.value.content, measure: a.value.measure,
    })
    a.value.aiCheck = { fixed: res.fixed, sentence: res.sentence, at: new Date().toISOString() }
    ui.remaining = res.remaining
  } catch (e) { toast(e.message) } finally { checking.value = false }
}

async function confirm(ok) {
  const x = a.value
  if (!ok) {
    x.aiCheck = { ...(x.aiCheck || {}), rejected: true }
    toast('아직 덜 고쳐진 것으로 남겼어요. 다시 고친 뒤 사진을 올려 주세요.')
    return
  }
  x.afterPhotoId = after.value[0] || ''
  x.status = 'done'
  x.doneAt = new Date().toISOString()
  x.riskAfter = riskAfter.value
  x.confirmedBy = 'human'
  // 함께 쓰는 기록이 켜져 있으면 작은 사진을 서버에도 올린다 (다른 기기에서 보이게)
  if (state.siteCode && x.afterPhotoId) {
    try {
      const data = await small(await photoStore.get(x.afterPhotoId))
      x.afterShared = (await api.post('/api/photos', { code: state.siteCode, data }, { token: state.siteToken })).id
    } catch { /* 이 기기에는 남아 있음 */ }
  }
  toast(`고쳤어요. 위험성이 ${level(x.risk).label} → ${level(x.riskAfter).label}로 바뀌었어요`)
  router.push('/actions')
}
function reopen() { Object.assign(a.value, { status: 'todo', doneAt: null, riskAfter: null }) }
</script>

<template>
  <main class="page has-cta">
    <TopBar title="완료 사진 올리기" back="/actions" />
    <div v-if="!a" class="empty">조치를 찾지 못했어요.<br><router-link to="/actions" class="link">조치 목록으로</router-link></div>
    <template v-else>
      <section class="head" style="padding-top: 12px">
        <div style="display: flex; align-items: center; gap: 6px; font-size: 14px; color: var(--text-2); margin-bottom: 8px">
          <span class="ms" style="font-size: 20px">{{ hazard(a.type)[0] }}</span>{{ a.task }} · {{ a.type }} · <span class="risk nodot" :class="level(a.risk).cls">{{ level(a.risk).label }}</span>
        </div>
        <h1>{{ a.content }}</h1>
      </section>

      <div class="sec-head"><h2>정한 대책</h2></div>
      <div class="row plain" style="align-items: flex-start">
        <span style="flex: none; width: 76px; font-size: 13px; font-weight: 700; color: var(--blue); padding-top: 2px">{{ MEASURE[a.measureType] || a.measureType }}</span>
        <span class="main"><span class="t" style="font-size: 15px">{{ a.measure }}</span></span>
      </div>
      <div v-for="(x, k) in a.extra || []" :key="k" class="row plain" style="align-items: flex-start">
        <span style="flex: none; width: 76px; font-size: 13px; font-weight: 700; color: var(--text-2); padding-top: 2px">{{ MEASURE[x.type] || x.type }}</span>
        <span class="main"><span class="t" style="font-size: 15px">{{ x.text }}</span></span>
      </div>
      <div v-if="a.interim" class="kv"><span class="k">고치기 전까지</span><span class="v">{{ a.interim }}</span></div>
      <div class="field" style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px">
        <div><label for="o">담당</label><input id="o" v-model="a.owner" class="input" maxlength="20" placeholder="역할로 (예: 반장)"></div>
        <div><label for="d">기한</label><input id="d" v-model="a.due" class="input" type="date"></div>
      </div>
      <p class="pad cap" style="margin: 0">{{ dueText(a.due) }}</p>

      <div class="band"></div>
      <div class="sec-head"><h2>고치기 전 · 고친 뒤</h2></div>
      <div class="pad" style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px">
        <div>
          <div class="cap" style="margin-bottom: 6px">고치기 전 (평가 때)</div>
          <div class="photo" style="width: 100%; height: auto; aspect-ratio: 1"><Thumb :id="a.beforePhotoId" /></div>
        </div>
        <div>
          <div class="cap" style="margin-bottom: 6px">고친 뒤</div>
          <div v-if="a.status === 'done'" class="photo" style="width: 100%; height: auto; aspect-ratio: 1"><Thumb :id="a.afterPhotoId" /></div>
          <PhotoPicker v-else v-model="after" :max="1" label="사진 찍기" style="padding: 0" />
        </div>
      </div>

      <template v-if="a.status !== 'done'">
        <div v-if="a.aiCheck?.sentence" class="field" style="padding-top: 16px">
          <div style="background: var(--blue-softer); border-radius: 12px; padding: 14px 16px">
            <AiTag label="AI 확인" />
            <div style="font-size: 16px; font-weight: 500; margin-top: 6px; line-height: 1.5">{{ a.aiCheck.sentence }}</div>
            <div class="cap" style="margin-top: 4px">AI 판단: {{ a.aiCheck.fixed }} · 맞는지 사람이 확인해 주세요</div>
          </div>
        </div>
        <div class="pad" style="margin-top: 12px">
          <button type="button" class="btn line sm" :disabled="checking || !after.length || !ui.meta?.hasAiKey" @click="aiCheck">
            <span v-if="checking" class="spin"></span><span v-else class="ms">auto_awesome</span>AI로 확인하기
          </button>
        </div>
        <p class="pad cap" style="margin-top: 8px">고친 것이 맞으면 위험성이 <strong>{{ level(a.risk).label }} → {{ level(riskAfter).label }}</strong>(으)로 바뀌고, 이행 결과에 날짜와 함께 남아요.</p>
      </template>
      <template v-else>
        <div class="notice blue" style="margin-top: 16px"><span class="ms">check_circle</span>{{ dayLabel(a.doneAt, false) }}에 고쳤어요 · {{ level(a.risk).label }} → {{ level(a.riskAfter).label }}<button type="button" class="act" @click="reopen">되돌리기</button></div>
      </template>
    </template>

    <Cta v-if="a && a.status !== 'done'">
      <div class="btns">
        <button type="button" class="btn line" style="flex: 1" :disabled="!after.length" @click="confirm(false)">아니에요</button>
        <button type="button" class="btn" style="flex: 2" :disabled="!after.length" @click="confirm(true)">맞아요, 고쳤어요</button>
      </div>
    </Cta>
  </main>
</template>
