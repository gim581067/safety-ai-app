// 재해유형(설정/재해유형.json 20개) → 아이콘과 짧은 이름 (docs/redesign 04_디자인_시스템 4절)
export const HAZARD = {
  '떨어짐': ['falling', '떨어짐'],
  '넘어짐': ['directions_walk', '넘어짐'],
  '물체에 맞음': ['package_2', '맞음'],
  '부딪힘': ['forklift', '부딪힘'],
  '깔림·뒤집힘': ['weight', '깔림'],
  '무너짐': ['destruction', '무너짐'],
  '끼임': ['precision_manufacturing', '끼임'],
  '절단·베임·찔림': ['content_cut', '베임'],
  '감전': ['electric_bolt', '감전'],
  '화재': ['local_fire_department', '화재'],
  '폭발·파열': ['brightness_alert', '폭발'],
  '화학물질 누출·접촉': ['science', '화학물질'],
  '이상온도 접촉': ['thermostat', '고온·저온'],
  '산소결핍': ['air', '산소결핍'],
  '불균형 및 무리한 동작': ['accessibility_new', '무리한 동작'],
  '사업장 내 교통사고': ['local_shipping', '교통사고'],
  '동물상해': ['pets', '동물'],
  '근골격계질환': ['back_hand', '근골격계'],
  '온열·한랭질환': ['device_thermostat', '온열·한랭'],
  '기타': ['warning', '기타'],
}

export function hazard(type) {
  return HAZARD[type] || HAZARD['기타']
}

// 판정: 저장 값 상/중/하 → 화면 이름 (이슈 #51: 높음·중간·낮음)
export const LEVEL = {
  '상': { label: '높음', cls: 'high', color: '#D92D20', desc: '바로 고쳐야 해요', due: 0 },
  '중': { label: '중간', cls: 'mid', color: '#F79009', desc: '기한을 정해 고쳐요', due: 7 },
  '하': { label: '낮음', cls: 'low', color: '#D1D6DB', desc: '지금 상태를 지켜요', due: null },
}

export function level(v) {
  return LEVEL[v] || LEVEL['상']
}

// 대책 유형 (효과가 큰 순서) → 화면 이름
export const MEASURE = {
  '제거·대체': '없애기·바꾸기',
  '공학적': '막기 · 설비',
  '관리적': '관리',
  '보호구': '보호구',
}

export const WEEK = ['일', '월', '화', '수', '목', '금', '토']

export function todayISO(offset = 0) {
  const d = new Date()
  d.setDate(d.getDate() + offset)
  const z = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`
}

export function dayLabel(iso, withWeek = true) {
  if (!iso) return ''
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  const date = new Date(y, m - 1, d)
  return `${m}월 ${d}일` + (withWeek ? ` ${WEEK[date.getDay()]}요일` : '')
}

/** 기한 글: 오늘까지 / N일 지남 / 12월 4일까지 */
export function dueText(iso) {
  if (!iso) return ''
  const t = new Date(todayISO()).getTime()
  const d = new Date(iso.slice(0, 10)).getTime()
  const diff = Math.round((d - t) / 86400000)
  if (diff < 0) return `기한 ${-diff}일 지남`
  if (diff === 0) return '오늘까지'
  if (diff === 1) return '내일까지'
  return `${dayLabel(iso, false)}까지`
}

export function isOverdue(iso) {
  return !!iso && iso.slice(0, 10) < todayISO()
}

export function timeAgo(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const now = new Date()
  const z = (n) => String(n).padStart(2, '0')
  const hm = `${z(d.getHours())}:${z(d.getMinutes())}`
  const days = Math.round((new Date(now.toDateString()) - new Date(d.toDateString())) / 86400000)
  if (days === 0) return `오늘 ${hm}`
  if (days === 1) return `어제 ${hm}`
  return `${d.getMonth() + 1}월 ${d.getDate()}일 ${hm}`
}

/** 보관 기한: 개선대책 수립 완료 다음 날부터 3년 (지침 제21조) */
export function keepUntil(planDoneISO) {
  const d = new Date(planDoneISO.slice(0, 10))
  d.setDate(d.getDate() + 1)
  d.setFullYear(d.getFullYear() + 3)
  const z = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`
}

export const LANGS = [
  ['ko', '한국어'], ['vi', 'Tiếng Việt'], ['en', 'English'], ['zh', '中文'], ['th', 'ไทย'],
  ['uz', 'Oʻzbek'], ['ne', 'नेपाली'], ['km', 'ខ្មែរ'], ['id', 'Indonesia'],
]
export const LANG_KO = { ko: '한국어', vi: '베트남어', en: '영어', zh: '중국어', th: '태국어', uz: '우즈베크어', ne: '네팔어', km: '크메르어', id: '인도네시아어' }

/** 깊은 복사 (Vue 반응형 객체도 됨) */
export function clone(v) {
  return v === undefined ? undefined : JSON.parse(JSON.stringify(v))
}
