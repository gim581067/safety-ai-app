// 여러 화면이 함께 쓰는 동작
import { api } from './api.js'
import { state, recompute, resetAssessment } from './state.js'
import { todayISO, keepUntil , clone } from './hazard.js'

/** 사람이 적거나 고친 것이 있는지 (예시로 덮어쓰기 전에 묻기, 원래 앱의 알려진 문제 4·5번) */
export function hasUserWork() {
  if (state.checklistExample || state.riskExample) return false
  return !!(state.site || state.interviews.length || state.checklist || state.riskOriginal)
}

/** 예시로 체험하기: 사업장·청취·체크리스트·위험평가를 한꺼번에 예시로 (서로 맞게) */
export async function loadExample() {
  const ex = await api.get('/api/example')
  resetAssessment({ keepSite: false })
  Object.assign(state, {
    site: ex.사업장,
    interviews: clone(ex.청취 || []),
    checklist: ex.체크리스트,
    checklistOriginal: clone(ex.체크리스트),
    checklistSite: clone(ex.사업장),
    checklistExample: true,
    riskOriginal: ex.위험평가,
    riskExample: ex.작업상황,
    work: ex.작업상황,
    siteName: state.siteName || '예시 사업장 (가상)',
  })
  await recompute()
}

/** 위험요인 줄의 담당·기한 (판정 상세에서 정함). 기본 기한: 높음 = 평가일, 중간 = 7일 뒤 (엑셀 실행계획과 같은 규칙) */
export function plan(row) {
  const e = state.edits[row.번호] || {}
  const base = row.판정 === '상' ? 0 : row.판정 === '중' ? 7 : null
  return {
    owner: e.담당 || '',
    due: e.기한 || (base === null ? '' : todayISO(base)),
    interim: e['고치기 전까지'] ?? row['잠정 조치'] ?? '',
    extra: e['더한 대책'] || [],
    dueSet: !!e.기한,
  }
}

export function needsFix(row) {
  return row.판정 === '상' || row.판정 === '중'
}

/** 담당·기한이 비어 있는 '허용 불가' 위험요인 (보고서 빈 칸 알림) */
export function blanks() {
  return state.rows.filter((r) => needsFix(r) && !(state.edits[r.번호]?.담당))
}

/** AI 제안을 사람이 어떻게 했는지: 그대로 / 고침 */
export function adoption() {
  const rows = state.rows
  const changed = rows.filter((r) => r.판정 !== r['AI 원안 위험성'] || r['판단 이유 고침'] || state.edits[r.번호]?.['더한 대책']?.length).length
  return { total: rows.length, kept: rows.length - changed, changed }
}

/** 평가 마치기: 기록 저장 + 조치 목록 만들기 + 다음 TBM에 높음 넣기 */
export function finishAssessment() {
  const today = todayISO()
  const rows = clone(state.rows)
  const recordId = state.assess.id
  const record = {
    id: recordId,
    kind: state.assess.kind,
    reason: state.assess.reason,
    startedAt: state.assess.startedAt,
    date: today,
    planDoneAt: today,
    keepUntil: keepUntil(today),
    siteName: state.siteName,
    site: clone(state.site),
    interviews: clone(state.interviews),
    checklist: clone(state.checklist),
    rows,
    edits: clone(state.edits),
    photoIds: [...state.riskPhotoIds],
    photoNames: [...state.riskPhotoNames],
    adoption: adoption(),
    example: !!state.riskExample,
    workers: state.interviews.length,
    together: state.assess.together || '',
  }
  state.records = [record, ...state.records.filter((r) => r.id !== recordId)]
  // 조치: 허용 불가(높음·중간)마다 하나
  const made = []
  for (const r of rows.filter(needsFix)) {
    const p = plan(r)
    made.push({
      id: `${recordId}-${r.번호}`,
      recordId,
      no: r.번호,
      type: r.재해유형,
      content: r.내용,
      task: r.작업,
      measure: r.개선가이드,
      measureType: r['대책 유형'],
      extra: p.extra,
      interim: p.interim,
      risk: r.판정,
      riskAfterPlan: r['개선 후 위험성'],
      owner: p.owner,
      due: p.due,
      beforePhotoId: r.사진번호 ? state.riskPhotoIds[r.사진번호 - 1] || '' : '',
      status: 'todo',
      createdAt: new Date().toISOString(),
    })
  }
  state.actions = [...made, ...state.actions.filter((a) => a.recordId !== recordId)]
  // 결과 공유 기록 (법 제36조④): 평가 마칠 때 '알림 목록'에 올림
  state.shareLogs = [{ id: recordId + '-result', recordId, method: '결과 알림 준비', at: new Date().toISOString(), note: '근로자 결과 알림을 보낼 목록에 넣었어요' }, ...state.shareLogs]
  return { record, actions: made }
}

/** 엑셀로 보낼 줄: 사람이 고친 '고치기 전까지'(잠정 조치)와 직접 더한 대책을 넣는다 (나머지 칸은 원래 그대로) */
export function rowsForReport(rows, edits = {}) {
  const NAME = { '제거·대체': '없애기·바꾸기', 공학적: '설비', 관리적: '관리', 보호구: '보호구' }
  return clone(rows).map((r) => {
    const e = edits[r.번호] || {}
    if (e['고치기 전까지'] !== undefined && e['고치기 전까지'] !== '') r['잠정 조치'] = e['고치기 전까지']
    const extra = (e['더한 대책'] || []).map((x) => `${NAME[x.type] || x.type}: ${x.text}`)
    if (extra.length) r.개선가이드 = `${r.개선가이드} (추가 대책 ${extra.join('; ')})`
    return r
  })
}
