<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Sheet from '../components/Sheet.vue'
import PhotoPicker from '../components/PhotoPicker.vue'
import { state, toast } from '../state.js'
import { api, saveBlob } from '../api.js'
import { todayISO } from '../hazard.js'

const router = useRouter()
const list = computed(() => state.checklist || [])
const i = computed({
  get: () => Math.min(Math.max(0, state.checkIndex || 0), Math.max(0, list.value.length - 1)),
  set: (v) => { state.checkIndex = v },
})
const item = computed(() => list.value[i.value])
const showAll = ref(false)
const done = computed(() => list.value.filter((r) => r.결과).length)
const bad = computed(() => list.value.filter((r) => r.결과 === '부적합').length)

// 화면 글자 ↔ 저장 값 (원래 4단계 RESULTS 그대로 저장, 모르겠어요는 비워 둠 = '점검 안 함')
const OPTIONS = [
  { id: 'yes', label: '있어요', value: '적합', hint: '사진이 안전조치를 했다는 근거로 남아요.' },
  { id: 'no', label: '없어요', value: '부적합', hint: '판정할 때 ‘안전조치 불충분’으로 들어가요. 무엇이 문제인지 메모해 주세요.' },
  { id: 'na', label: '해당 없어요', value: '해당없음', hint: '이 작업장에는 없는 항목이에요. 판정 근거에서 빠져요.' },
  { id: 'unk', label: '모르겠어요', value: '', hint: '‘확인 필요’로 남겨 두고, 판정 화면에서 다시 물어볼게요.' },
]
const current = computed(() => {
  const r = item.value
  if (!r) return null
  if (r.결과) return OPTIONS.find((o) => o.value === r.결과)
  return r.모름 ? OPTIONS[3] : null
})
function pick(o) {
  const r = item.value
  r.결과 = o.value
  r.모름 = o.id === 'unk'
}
const photos = computed({
  get: () => item.value?.사진 || [],
  set: (ids) => { item.value.사진 = ids },
})
function go(d) {
  const n = i.value + d
  if (n < 0) return
  if (n >= list.value.length) { finish(); return }
  i.value = n
  window.scrollTo({ top: 0 })
}
function finish() {
  const left = list.value.length - done.value
  if (left) toast(`아직 답하지 않은 항목 ${left}개는 '점검 안 함'으로 AI에 보내요`)
  router.push('/assess/risk')
}
async function download() {
  try { saveBlob(await api.file('/api/checklist/file', { checklist: state.checklist, site: state.site, blank: false }), `점검결과_${todayISO()}.xlsx`) }
  catch (e) { toast(e.message) }
}
</script>

<template>
  <main class="page has-cta">
    <TopBar title="현장 점검" back="/assess/checklist" :step="{ kind: state.assess.kind + '평가', n: 2 }">
      <template #right><button type="button" class="icon-btn" aria-label="전체 항목 보기" @click="showAll = true"><span class="ms">list</span></button></template>
    </TopBar>

    <div v-if="!item" class="empty"><span class="ms">checklist</span>점검할 항목이 없어요.<br><router-link to="/assess/checklist" class="link">점검 항목 만들기</router-link></div>

    <template v-else>
      <section class="head">
        <div class="eyebrow num" style="color: var(--text-3); font-weight: 500">점검 {{ i + 1 }} / {{ list.length }}</div>
        <h1>{{ item.항목 }}</h1>
      </section>

      <div class="field" style="padding-top: 12px">
        <span class="label">현장 사진 (선택)</span>
      </div>
      <PhotoPicker v-model="photos" :max="4" label="사진 찍기" />
      <p class="pad cap" style="margin: 0 0 8px">얼굴이 나오거나 회사 내부 정보가 담긴 사진은 올리지 마세요.</p>

      <div class="field">
        <span class="label">현장에서 확인한 결과</span>
        <div class="answers" role="radiogroup" aria-label="현장에서 확인한 결과">
          <button v-for="o in OPTIONS" :key="o.id" type="button" role="radio" :aria-checked="current?.id === o.id" :class="[o.id, { on: current?.id === o.id }]" @click="pick(o)">{{ o.label }}</button>
        </div>
        <div v-if="current" class="help">{{ current.hint }}</div>
      </div>

      <div class="field">
        <label for="memo">메모</label>
        <input id="memo" v-model="item.메모" class="input" maxlength="200" :placeholder="item.결과 === '부적합' ? '무엇이 문제인지 적어 주세요' : '예: 동쪽 끝 2m 정도 난간 없음'">
      </div>
      <div class="field">
        <label for="together">같이 점검한 근로자</label>
        <input id="together" v-model="state.assess.together" class="input" maxlength="60" placeholder="예: 도장공 2, 비계공 1 (이름 대신 직군)">
      </div>

      <div class="row plain" style="min-height: 48px">
        <span class="ms lead-icon" style="font-size: 20px">gavel</span>
        <span class="main"><span class="s" style="margin: 0">근거 법령 · {{ item.근거 || '앱 목록에 없음' }}</span></span>
      </div>
    </template>

    <Cta v-if="item">
      <div class="btns">
        <button type="button" class="btn line" style="flex: 1" :disabled="i === 0" @click="go(-1)">이전</button>
        <button type="button" class="btn" style="flex: 2" @click="go(1)">{{ i === list.length - 1 ? '점검 마치기' : '다음' }}</button>
      </div>
    </Cta>

    <Sheet v-if="showAll" title="점검 항목" @close="showAll = false">
      <p>확인한 항목 {{ done }} / {{ list.length }}개 · 없어요 {{ bad }}개</p>
      <button v-for="(r, n) in list" :key="r.id || r.번호" type="button" class="row" @click="i = n; showAll = false">
        <span class="num" style="width: 22px; flex: none; font-weight: 700; color: var(--text-3)">{{ r.번호 }}</span>
        <span class="main"><span class="t" style="font-size: 15px">{{ r.항목 }}</span></span>
        <span class="r" :style="r.결과 === '부적합' ? 'color: var(--high); font-weight: 700' : ''">{{ r.결과 ? OPTIONS.find((o) => o.value === r.결과).label : r.모름 ? '모르겠어요' : '' }}</span>
      </button>
      <div class="btns" style="padding-top: 16px"><button type="button" class="btn line sm" @click="download">점검 결과 엑셀로 받기</button></div>
    </Sheet>
  </main>
</template>
