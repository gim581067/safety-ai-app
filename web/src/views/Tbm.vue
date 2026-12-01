<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import QRCode from 'qrcode'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Haz from '../components/Haz.vue'
import Risk from '../components/Risk.vue'
import AiTag from '../components/AiTag.vue'
import { state, ui, ensureSite, pullShared, toast } from '../state.js'
import { api } from '../api.js'
import { LANGS, LANG_KO, todayISO, dayLabel } from '../hazard.js'

const day = todayISO()
const saved = state.tbm[day]
const record = computed(() => state.records[0])
const sourceRows = computed(() => (state.rows.length ? state.rows : record.value?.rows || []))
const site = computed(() => state.site || record.value?.site)
const taskNames = computed(() => site.value?.주요작업 || [])
const tasks = ref(saved?.tasks || [...taskNames.value])
const note = ref(saved?.note || '')
const langs = ref(saved?.languages || ['ko'])
const removed = ref(new Set(saved?.removed || []))
const saving = ref(false)
const qr = ref('')

onMounted(async () => {
  pullShared().catch(() => {})
  if (state.siteCode) qr.value = await QRCode.toDataURL(`${location.origin}/w/${state.siteCode}`, { margin: 1, width: 360 })
})

const plain = (t) => String(t || '').replace(/^\[[^\]]*\]\s*/, '')
const items = computed(() => {
  const picked = sourceRows.value.filter((r) => tasks.value.some((t) => plain(r.작업).includes(t) || t.includes(plain(r.작업))))
  const list = (picked.length ? picked : sourceRows.value)
    .filter((r) => !removed.value.has(r.번호))
    .sort((a, b) => ['상', '중', '하'].indexOf(a.판정) - ['상', '중', '하'].indexOf(b.판정))
  return list.slice(0, 5).map((r) => ({ no: r.번호, type: r.재해유형, risk: r.판정, content: r.내용, todo: r['잠정 조치'] || r.개선가이드 }))
})
const attendToday = computed(() => ui.attendance.filter((a) => a.date === day).length)
const history = computed(() => Object.entries(state.tbm).filter(([d]) => d !== day).sort((a, b) => b[0].localeCompare(a[0])).slice(0, 7))

function toggleTask(t) { tasks.value = tasks.value.includes(t) ? tasks.value.filter((x) => x !== t) : [...tasks.value, t] }
function toggleLang(k) {
  if (k === 'ko') return
  langs.value = langs.value.includes(k) ? langs.value.filter((x) => x !== k) : [...langs.value, k]
}
function drop(no) { removed.value = new Set([...removed.value, no]) }

async function openWorker() {
  try {
    await ensureSite()
    qr.value = await QRCode.toDataURL(`${location.origin}/w/${state.siteCode}`, { margin: 1, width: 360 })
  } catch (e) { toast(e.message) }
}

async function save() {
  if (!items.value.length) { toast('오늘 조심할 것이 없어요. 평가를 먼저 마쳐 주세요.'); return }
  saving.value = true
  const translations = { ...(saved?.translations || {}) }
  const texts = [...items.value.flatMap((x) => [x.content, x.todo]), note.value || '-']
  try {
    for (const k of langs.value.filter((l) => l !== 'ko')) {
      const res = await api.post('/api/ai/translate', { texts, lang: k })
      translations[k] = res.texts
      ui.remaining = res.remaining
    }
  } catch (e) { toast(`번역은 못 했어요: ${e.message}`) }
  state.tbm = { ...state.tbm, [day]: { tasks: tasks.value, items: items.value, note: note.value.trim(), languages: langs.value, translations, removed: [...removed.value], savedAt: new Date().toISOString() } }
  state.shareLogs = [{ id: `tbm-${day}`, method: 'TBM(작업 전 안전점검회의)', at: new Date().toISOString(), note: `${items.value.length}개 위험 공유` }, ...state.shareLogs.filter((s) => s.id !== `tbm-${day}`)]
  saving.value = false
  if (!state.siteCode) await openWorker()
  toast('TBM 일지를 저장했어요. 근로자는 QR로 확인해요.')
}
watch(langs, () => {}, { deep: true })
</script>

<template>
  <main class="page has-cta">
    <TopBar title="TBM 일지" back="/" />
    <section class="head">
      <div class="eyebrow">{{ dayLabel(day) }}</div>
      <h1>오늘 하는 작업을 골라 주세요</h1>
      <p>평가 결과에서 그 작업의 위험과 대책을 가져와요.</p>
    </section>
    <div v-if="!taskNames.length" class="empty"><span class="ms">groups</span>평가를 한 번 마치면 TBM 일지를 쓸 수 있어요.<br><router-link to="/assess" class="link">평가하러 가기</router-link></div>
    <template v-else>
      <button v-for="t in taskNames" :key="t" type="button" class="check" :class="{ on: tasks.includes(t) }" @click="toggleTask(t)">
        <span class="box"><span class="ms">check</span></span><span class="t">{{ t }}</span>
      </button>

      <div class="band"></div>
      <div class="sec-head"><h2>오늘 조심할 것</h2><span class="cap">평가 결과에서</span></div>
      <div v-for="x in items" :key="x.no" class="row plain" style="align-items: flex-start">
        <Haz :type="x.type" />
        <span class="main"><span class="t" style="font-size: 15px">{{ x.content }}</span><span class="s" style="color: var(--text); font-weight: 500">{{ x.todo }}</span></span>
        <span style="display: flex; flex-direction: column; align-items: flex-end; gap: 4px"><Risk :value="x.risk" /><button type="button" class="btn text" style="height: 28px; font-size: 13px; color: var(--text-3)" @click="drop(x.no)">빼기</button></span>
      </div>
      <p v-if="!items.length" class="pad cap">고른 작업에 맞는 위험이 없어요.</p>

      <div class="field"><label for="note">오늘 특이사항</label><input id="note" v-model="note" class="input" maxlength="120" placeholder="예: 오후 강풍 예보 · 크레인 작업 15시 전 마치기"></div>
      <div class="field"><span class="label">근로자 언어</span>
        <div class="chips"><button v-for="[k, l] in LANGS" :key="k" type="button" :class="{ on: langs.includes(k) }" :aria-pressed="langs.includes(k)" @click="toggleLang(k)">{{ l }}</button></div>
        <div class="help" v-if="langs.length > 1">저장할 때 <AiTag label="AI 번역" />으로 {{ langs.filter((l) => l !== 'ko').map((l) => LANG_KO[l]).join(', ') }} 안내를 만들어요 (언어마다 AI 1번).</div>
      </div>

      <div class="band"></div>
      <div class="sec-head"><h2>참석 확인</h2><span class="cap num">오늘 {{ attendToday }}명</span></div>
      <div v-if="qr" class="pad" style="display: flex; gap: 16px; align-items: center">
        <img :src="qr" alt="근로자 화면 QR" style="width: 120px; height: 120px; border-radius: 8px; border: 1px solid var(--line)">
        <div class="cap" style="font-size: 14px; line-height: 1.6">근로자가 찍으면 오늘 조심할 것을 각자 언어로 보고 '확인했어요'를 눌러요. 이름 없이 인원만 세요.<br>
          <router-link :to="`/w/${state.siteCode}`" class="link">근로자 화면 보기</router-link> · <router-link to="/print/qr" class="link">QR 인쇄</router-link></div>
      </div>
      <div v-else class="pad"><button type="button" class="btn line sm" @click="openWorker"><span class="ms">qr_code_2</span>근로자 화면 켜기</button>
        <p class="cap" style="margin-top: 8px">현장 코드를 만들어 근로자 휴대폰에서 볼 수 있게 해요.{{ ui.meta && !ui.meta.shared ? ' (공유 저장소가 연결되지 않아 서버가 다시 시작되면 사라질 수 있어요)' : '' }}</p></div>

      <template v-if="history.length">
        <div class="band"></div>
        <div class="sec-head"><h2>지난 일지</h2></div>
        <div v-for="[d, t] in history" :key="d" class="row plain"><span class="main"><span class="t" style="font-size: 15px">{{ dayLabel(d) }}</span><span class="s">위험 {{ t.items.length }}개 · {{ t.tasks.join(', ') }}</span></span><span class="r num">{{ ui.attendance.filter((a) => a.date === d).length }}명</span></div>
      </template>
    </template>
    <Cta v-if="taskNames.length"><button type="button" class="btn" :disabled="saving" @click="save"><span v-if="saving" class="spin"></span>{{ saved ? '다시 저장하고 공유' : '저장하고 공유' }}</button></Cta>
  </main>
</template>
