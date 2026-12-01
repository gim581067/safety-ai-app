<script setup>
import { STEPS, DRAFT_NOTE } from '../steps.js'
import { clone } from '../hazard.js'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Sheet from '../components/Sheet.vue'
import AiTag from '../components/AiTag.vue'
import { state, ui, loadMeta, toast, refreshRemaining } from '../state.js'
import { api, saveBlob } from '../api.js'
import { loadExample, hasUserWork } from '../flow.js'

const router = useRouter()
const meta = ref(null)
const busy = ref('')
const confirm = ref('')      // 'ai' | 'example'
const editing = ref(false)
const editNo = ref(null)
const draft = ref({ text: '', basis: '' })
const deleted = ref(null)
const adding = ref({ text: '', basis: '' })
const basisLabels = ref([])
const MAX_LEN = 200

onMounted(async () => {
  meta.value = await loadMeta()
  refreshRemaining()
  if (state.site) {
    try { basisLabels.value = (await api.get(`/api/basis?industry=${encodeURIComponent(state.site.업종)}`)).labels } catch { basisLabels.value = [] }
  }
})

const list = computed(() => state.checklist || [])
const filled = computed(() => list.value.filter((r) => r.근거).length)

// 사람이 손댄 게 있는지 (원래 3단계 checklist_changed)
function changed() {
  if (!state.checklist) return false
  if (state.checklist.some((r) => r.결과 || r.메모)) return true
  if (!state.checklistOriginal) return false
  const shape = (rows) => JSON.stringify(rows.map((r) => [r.항목, r.근거 || '']))
  return shape(state.checklist) !== shape(state.checklistOriginal)
}

function ask(kind) {
  if (kind === 'ai' && changed()) { confirm.value = 'ai'; return }
  if (kind === 'example' && (changed() || hasUserWork())) { confirm.value = 'example'; return }
  run(kind)
}
async function run(kind) {
  confirm.value = ''
  busy.value = kind
  try {
    if (kind === 'example') {
      await loadExample()
      toast('가상의 제조업 사업장 예시 점검 항목이에요')
    } else {
      const res = await api.post('/api/checklist', { site: state.site })
      Object.assign(state, {
        checklist: res.checklist, checklistOriginal: clone(res.checklist), checklistSite: clone(state.site),
        checklistExample: false, checkIndex: 0,
      })
      ui.remaining = res.remaining
    }
    editing.value = false
    deleted.value = null
  } catch (e) { toast(e.message) } finally { busy.value = '' }
}

function renumber() { state.checklist.forEach((r, i) => { r.번호 = i + 1 }) }
function problem(text, skip) {
  if (!text) return '항목 내용을 적어 주세요.'
  if (text.length > MAX_LEN) return `항목은 ${MAX_LEN}자까지 적을 수 있어요.`
  const dup = state.checklist.find((r) => r.번호 !== skip && r.항목.trim() === text)
  return dup ? `${dup.번호}번에 같은 항목이 이미 있어요.` : ''
}
function startEdit(r) { editNo.value = r.번호; draft.value = { text: r.항목, basis: r.근거 || '' } }
function saveEdit(r) {
  const text = draft.value.text.trim()
  const p = problem(text, r.번호)
  if (p) { toast(p); return }
  if (text !== r.항목) { r.항목 = text; r.결과 = ''; r.메모 = '' } // 내용이 바뀌면 예전 점검 결과는 비운다
  r.근거 = draft.value.basis
  editNo.value = null
}
function remove(i) {
  deleted.value = { at: i, item: state.checklist.splice(i, 1)[0] }
  renumber()
  editNo.value = null
}
function undo() {
  state.checklist.splice(Math.min(deleted.value.at, state.checklist.length), 0, deleted.value.item)
  renumber()
  deleted.value = null
}
function add() {
  const text = adding.value.text.trim()
  const p = problem(text)
  if (p) { toast(p); return }
  state.checklist.push({ 번호: state.checklist.length + 1, 항목: text, 근거: adding.value.basis, 출처: '자체', 결과: '', 메모: '', id: Math.random().toString(16).slice(2, 10) })
  adding.value = { text: '', basis: '' }
  deleted.value = null
}
const options = (current) => (current && !basisLabels.value.includes(current) ? [current, ...basisLabels.value] : basisLabels.value)

async function blankSheet() {
  try { saveBlob(await api.file('/api/checklist/file', { checklist: state.checklist, site: state.site, blank: true }), '점검표_빈칸.xlsx') }
  catch (e) { toast(e.message) }
}
function start() {
  if (!list.value.length) { toast('점검할 항목이 없어요. 항목을 넣어 주세요.'); return }
  state.checkIndex = Math.max(0, list.value.findIndex((r) => !r.결과))
  router.push('/assess/check')
}
</script>

<template>
  <main class="page" :class="{ 'has-cta': state.checklist }">
    <TopBar title="체크리스트 만들기" :step="{ kind: state.assess.kind + '평가', n: 3 }">
      <template #right>
        <button v-if="state.checklist" type="button" class="icon-btn" :aria-label="editing ? '편집 끝내기' : '항목 편집하기'" @click="editing = !editing; editNo = null">
          <span class="ms" :class="{ fill: editing }" :style="editing ? 'color: var(--blue)' : ''">edit</span>
        </button>
      </template>
    </TopBar>

    <div v-if="!state.site" class="empty">
      <span class="ms">checklist</span>먼저 작업을 골라 주세요.<br><router-link to="/assess/site" class="link">작업 고르기</router-link>
      <div style="margin-top: 16px"><button type="button" class="btn line sm" style="width: auto" @click="ask('example')">예시로 체험하기</button></div>
    </div>

    <template v-else>
      <section class="head">
        <h1>{{ STEPS[2].name }}</h1>
        <p>{{ STEPS[2].lead }}</p>
        <p class="cap" style="margin-top: 6px">{{ state.site.업종 }} · 근로자 {{ state.site.근로자수 }}명 · {{ state.site.주요작업.join(', ') }}
          <router-link to="/assess/site" class="link" style="margin-left: 4px">고치기</router-link></p>
      </section>

      <div v-if="state.checklistExample" class="notice gray"><span class="ms">info</span>가상의 제조업 사업장 예시예요. 내 사업장으로 하려면 작업 고르기부터 다시 해 주세요.</div>

      <div class="pad" style="display: flex; gap: 8px; margin: 12px 0 4px">
        <button type="button" class="btn sm" :class="{ line: state.checklist }" style="flex: 3" :disabled="!!busy || !meta?.hasAiKey" @click="ask('ai')">
          <span v-if="busy === 'ai'" class="spin"></span>{{ busy === 'ai' ? 'AI가 만드는 중' : state.checklist ? 'AI로 다시 만들기' : 'AI로 점검 항목 만들기' }}
        </button>
        <button type="button" class="btn line sm" style="flex: 2" :disabled="!!busy" @click="ask('example')">예시로 체험하기</button>
      </div>
      <p class="pad cap" style="margin: 4px 0 0">{{ meta && !meta.hasAiKey ? 'AI 열쇠가 설정되지 않아 지금은 예시만 볼 수 있어요.' : `AI 오늘 ${ui.remaining ?? '-'}번 남음 · 한 사람당 하루 10번` }}</p>

      <template v-if="state.checklist">
        <div class="band" style="margin-top: 16px"></div>
        <div class="sec-head">
          <h2>점검 항목</h2>
          <span class="cap">근거 붙은 항목 {{ filled }}/{{ list.length }}</span>
        </div>
        <div v-if="deleted" class="notice gray"><span>"{{ deleted.item.항목 }}" 항목을 지웠어요.</span><button type="button" class="act" @click="undo">되돌리기</button></div>

        <div v-for="(r, i) in list" :key="r.id || r.번호" class="row plain" style="align-items: flex-start; flex-wrap: wrap">
          <template v-if="editNo === r.번호">
            <div style="width: 100%; display: flex; flex-direction: column; gap: 8px">
              <textarea v-model="draft.text" class="textarea" :maxlength="MAX_LEN" rows="2" style="min-height: 72px" :aria-label="`${r.번호}번 항목`"></textarea>
              <select v-model="draft.basis" class="select" aria-label="근거"><option value="">근거 없음</option><option v-for="l in options(r.근거)" :key="l" :value="l">{{ l }}</option></select>
              <div class="btns"><button type="button" class="btn line sm" @click="editNo = null">취소</button><button type="button" class="btn sm" @click="saveEdit(r)">저장</button></div>
            </div>
          </template>
          <template v-else>
            <span class="num" style="width: 22px; flex: none; font-weight: 700; color: var(--text-3); padding-top: 1px">{{ r.번호 }}</span>
            <span class="main">
              <span class="t" style="font-size: 15px">{{ r.항목 }}</span>
              <span class="s">{{ r.근거 || '앱 목록에 없음' }} · <AiTag v-if="r.출처 !== '자체'" label="AI 제안" style="font-size: 12px" /><span v-else>직접 추가</span>{{ r.결과 ? ' · ' + r.결과 : '' }}</span>
            </span>
            <span v-if="editing" style="display: flex; gap: 0; flex: none">
              <button type="button" class="icon-btn" :aria-label="`${r.번호}번 고치기`" @click="startEdit(r)"><span class="ms" style="font-size: 20px">edit</span></button>
              <button type="button" class="icon-btn" :aria-label="`${r.번호}번 지우기`" @click="remove(i)"><span class="ms" style="font-size: 20px">delete</span></button>
            </span>
          </template>
        </div>
        <p v-if="!list.length" class="pad cap">항목이 없어요. 아래에서 넣어 주세요.</p>

        <form v-if="editing || !list.length" style="padding: 12px 0 0; border-top: 1px solid var(--line)" @submit.prevent="add">
          <div class="field"><label for="add">항목 더하기 (회사에서 쓰는 항목)</label><input id="add" v-model="adding.text" class="input" :maxlength="MAX_LEN" placeholder="예: 소화기가 정해진 자리에 있고 압력이 정상인가"></div>
          <div class="field" style="padding-top: 0"><select v-model="adding.basis" class="select" aria-label="근거"><option value="">근거 없음</option><option v-for="l in basisLabels" :key="l" :value="l">{{ l }}</option></select></div>
          <div class="pad"><button type="submit" class="btn line sm">항목 더하기</button></div>
        </form>
        <p class="foot">{{ DRAFT_NOTE }} 근거는 법령 표에 있는 조항에서만 골라요. "앱 목록에 없음"은 법 근거가 없다는 뜻이 아니니 국가법령정보센터에서 확인해 주세요.</p>
        <div class="pad"><button type="button" class="btn line sm" @click="blankSheet"><span class="ms">print</span>빈 점검표 받기 (인쇄용 엑셀)</button></div>
      </template>
    </template>

    <Cta v-if="state.checklist"><button type="button" class="btn" @click="start">현장 점검 시작</button></Cta>

    <Sheet v-if="confirm" :title="confirm === 'ai' ? '점검 항목을 새로 만들까요?' : '예시로 바꿀까요?'" @close="confirm = ''">
      <p v-if="confirm === 'ai'">고친 항목과 현장 점검 결과(있어요·없어요·메모)가 사라져요.</p>
      <p v-else>지금 적은 작업, 근로자 청취, 점검 항목, 판정이 가상의 예시로 바뀌어요.</p>
      <div class="btns"><button class="btn line sm" type="button" @click="confirm = ''">취소</button><button class="btn sm" type="button" @click="run(confirm)">{{ confirm === 'ai' ? '새로 만들기' : '예시로 바꾸기' }}</button></div>
    </Sheet>
  </main>
</template>
