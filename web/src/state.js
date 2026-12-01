// 앱 전체가 함께 쓰는 기록. 원래 Streamlit 앱의 st.session_state 칸 이름을 그대로 따른다.
// 브라우저(localStorage)에 저장해서 새로고침해도 사라지지 않는다. 현장 코드를 만들면 서버에도 올린다.
import { reactive, watch, computed } from 'vue'
import { api } from './api.js'

const KEY = 'ra.state.v1'

function blankAssess(kind = '최초', reason = '') {
  return { id: Math.random().toString(36).slice(2, 10), kind, reason, startedAt: new Date().toISOString(), savedAt: null }
}

function initial() {
  return {
    // 원래 앱과 같은 칸
    site: null,            // 사업장 {업종, 근로자수, 주요작업, 작업상세}
    interviews: [],        // 청취
    checklist: null,       // 체크리스트
    checklistOriginal: null,
    checklistSite: null,
    checklistExample: false,
    riskOriginal: null,    // 위험평가_원본 {사진파일, 위험요인}
    riskExample: '',       // 위험평가_예시 (예시 작업 상황 글)
    riskPhotoIds: [],      // 위험평가_사진 (IndexedDB 번호, 올린 순서 = 사진번호)
    riskPhotoNames: [],
    work: '',              // 작업 상황 글 (원래 앱은 남지 않았음 → 새 앱은 남김)
    zone: '',
    answers: {},           // 현장확인_답 {번호: 있음/없음/모름}
    edits: {},             // 위험평가_고친값 {번호: {...}} + 새 칸(담당, 기한, 고치기 전까지, 더한 대책)
    rows: [],              // 지금 판정 (서버가 계산)
    checkIndex: 0,         // 현장 점검에서 보던 항목
    // 새 앱
    siteName: '',
    assess: blankAssess(),
    records: [],
    actions: [],
    tbm: {},
    notify: {
      ownerDayBefore: true, ownerOverdue: true, ownerAssigned: true,
      workerSchedule: true, workerResult: true, workerTbm: true,
      meReports: true, meDaily: false,
    },
    outboxDone: {},
    shareLogs: [],
    consults: [],
    weekly: [],
    rule: null,
    siteCode: '',
    siteToken: '',
    savedAt: null,
  }
}

function load() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || 'null')
    if (saved && typeof saved === 'object') return { ...initial(), ...saved }
  } catch { /* 깨진 저장값은 버림 */ }
  return initial()
}

export const state = reactive(load())
export const ui = reactive({ savedAt: localStorage.getItem('ra.savedAt') || null, meta: null, toast: '', toastTimer: null, syncing: false, shareError: '', remaining: null, reports: [], attendance: [] })

let timer = null
watch(state, () => {
  clearTimeout(timer)
  timer = setTimeout(() => {
    ui.savedAt = new Date().toISOString()
    try {
      localStorage.setItem(KEY, JSON.stringify(state))
      localStorage.setItem('ra.savedAt', ui.savedAt)
    } catch { /* 저장 공간 부족 */ }
    pushShared()
  }, 400)
}, { deep: true })

export function toast(message) {
  ui.toast = message
  clearTimeout(ui.toastTimer)
  ui.toastTimer = setTimeout(() => (ui.toast = ''), 2600)
}

export async function loadMeta() {
  if (!ui.meta) ui.meta = await api.get('/api/meta')
  return ui.meta
}

export async function refreshRemaining() {
  try { ui.remaining = (await api.get('/api/remaining')).remaining } catch { /* 안내만 못 함 */ }
}

// ---------------- 판정 다시 계산 (원래 5단계 base_rows → apply_edits) ----------------

let viewSeq = 0
export async function recompute() {
  if (!state.riskOriginal?.위험요인?.length) {
    state.rows = []
    return
  }
  const seq = ++viewSeq
  const res = await api.post('/api/risk/view', {
    original: state.riskOriginal.위험요인, checklist: state.checklist, answers: state.answers, edits: state.edits,
  })
  if (seq === viewSeq) state.rows = res.rows
}

// ---------------- 새 평가 시작 / 지우기 ----------------

export function resetAssessment({ kind = '최초', reason = '', keepSite = true } = {}) {
  const site = keepSite ? state.site : null
  Object.assign(state, {
    interviews: [], checklist: null, checklistOriginal: null, checklistSite: null, checklistExample: false,
    riskOriginal: null, riskExample: '', riskPhotoIds: [], riskPhotoNames: [], riskEvaluated: 0, work: '', zone: '',
    answers: {}, edits: {}, rows: [], checkIndex: 0, assess: blankAssess(kind, reason), site,
    lawPicks: null, lawPicksFor: '',
  })
}

/** 이 기기의 기록을 모두 지우고 처음 상태로: 저장값, 화면 메모리, 사진까지 */
export function wipeAll() {
  localStorage.removeItem(KEY)
  localStorage.removeItem('ra.savedAt')
  const fresh = initial()
  for (const k of Object.keys(state)) if (!(k in fresh)) delete state[k]
  Object.assign(state, fresh)
  Object.assign(ui, { savedAt: null, reports: [], attendance: [], shareError: '', syncing: false })
  try { indexedDB.deleteDatabase('ra-photos') } catch { /* 사진 저장소가 없음 */ }
}

// ---------------- 함께 쓰는 기록 (현장 코드) ----------------

export function sharedData() {
  // 서버에 올리는 것: 근로자·다른 기기가 봐야 하는 것만 (사진 원본은 올리지 않음)
  return {
    site: state.site, siteName: state.siteName, records: state.records.map((r) => ({ ...r, photoIds: undefined })),
    actions: state.actions, tbm: state.tbm, notify: state.notify, shareLogs: state.shareLogs,
    consults: state.consults, weekly: state.weekly, rule: state.rule,
  }
}

let pushTimer = null
function pushShared() {
  if (!state.siteCode || !state.siteToken) return
  clearTimeout(pushTimer)
  pushTimer = setTimeout(async () => {
    ui.syncing = true
    try {
      await api.put(`/api/sites/${state.siteCode}`, { data: sharedData(), name: state.siteName }, { token: state.siteToken })
      ui.shareError = ''
    } catch (e) {
      ui.shareError = e.message
    } finally {
      ui.syncing = false
    }
  }, 1200)
}

export async function ensureSite() {
  if (state.siteCode && state.siteToken) return state.siteCode
  const res = await api.post('/api/sites', { name: state.siteName || state.site?.업종 || '' })
  state.siteCode = res.code
  state.siteToken = res.token
  return res.code
}

export async function pullShared() {
  if (!state.siteCode || !state.siteToken) return
  const res = await api.get(`/api/sites/${state.siteCode}`, { token: state.siteToken })
  ui.reports = res.reports || []
  ui.attendance = res.attendance || []
  return res
}

/** 다른 기기에서 관리 주소로 열었을 때: 서버 기록을 이 기기로 가져온다 */
export async function adoptSite(code, token) {
  const res = await api.get(`/api/sites/${code}`, { token })
  const d = res.data || {}
  Object.assign(state, {
    siteCode: code, siteToken: token, siteName: res.name || d.siteName || '',
    site: d.site || state.site, records: d.records || [], actions: d.actions || [], tbm: d.tbm || {},
    notify: d.notify || state.notify, shareLogs: d.shareLogs || [], consults: d.consults || [],
    weekly: d.weekly || [], rule: d.rule || null,
  })
  ui.reports = res.reports || []
  ui.attendance = res.attendance || []
}

// ---------------- 계산 ----------------

export const stage = computed(() => {
  // 평가가 원래 6단계 중 어디까지 왔는지 (홈 "이어서 하기")
  if (state.riskOriginal) return { step: 5, name: '5 현장 위험 평가 (판정 확인)', to: '/assess/result' }
  if (!state.site) return { step: 1, name: '1 사업장 정보', to: '/assess/site' }
  if (!state.checklist) return { step: 3, name: '3 체크리스트 만들기', to: '/assess/checklist' }
  const done = state.checklist.filter((c) => c.결과).length
  if (done < state.checklist.length) return { step: 4, name: '4 체크리스트 점검', to: '/assess/check', done, total: state.checklist.length }
  return { step: 5, name: '5 현장 위험 평가', to: '/assess/risk' }
})
