<script setup>
import { STEPS, DRAFT_NOTE } from '../steps.js'
import { computed, ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Sheet from '../components/Sheet.vue'
import Haz from '../components/Haz.vue'
import Risk from '../components/Risk.vue'
import AiTag from '../components/AiTag.vue'
import { state, ui, recompute, toast, resetAssessment } from '../state.js'
import { api, saveBlob } from '../api.js'
import { photoStore, small } from '../photos.js'
import { blanks, adoption, finishAssessment, needsFix, rowsForReport } from '../flow.js'
import { LANGS, LANG_KO, todayISO, keepUntil, dayLabel } from '../hazard.js'

const router = useRouter()
const downloading = ref(false)
const showIn = ref(false)
const lang = ref('vi')
const translated = ref(null)
const translating = ref(false)
const confirmFinish = ref(false)
onMounted(() => { if (state.riskOriginal && !state.rows.length) recompute().catch(() => {}) })

const rows = computed(() => state.rows)
const counts = computed(() => ['상', '중', '하'].map((k) => rows.value.filter((r) => r.판정 === k).length))
const empty = computed(() => blanks())
const adopt = computed(() => adoption())
const pct = computed(() => (adopt.value.total ? Math.round((adopt.value.kept / adopt.value.total) * 100) : 0))
const record4 = computed(() => [
  { t: '유해·위험요인', s: `${rows.value.length}개`, ok: rows.value.length > 0 },
  { t: '위험성 결정 내용', s: `높음 ${counts.value[0]} · 중간 ${counts.value[1]} · 낮음 ${counts.value[2]}`, ok: rows.value.length > 0 },
  { t: '결정에 따른 조치 내용', s: empty.value.length ? `담당 빈 칸 ${empty.value.length}개` : '대책·담당·기한', ok: !empty.value.length },
  { t: '평가 일시·참여', s: `${dayLabel(todayISO(), false)}${state.assess.together ? ' · ' + state.assess.together : ''}${state.interviews.length ? ` · 청취 ${state.interviews.length}건` : ''}`, ok: true },
])
const shareItems = computed(() => rows.value.filter(needsFix).slice(0, 5).map((r) => `${r.내용} → ${r['잠정 조치'] || r.개선가이드}`))

async function translate() {
  if (lang.value === 'ko') { translated.value = shareItems.value; return }
  translating.value = true
  try {
    const res = await api.post('/api/ai/translate', { texts: shareItems.value, lang: lang.value })
    translated.value = res.texts
    ui.remaining = res.remaining
  } catch (e) { toast(e.message) } finally { translating.value = false }
}
function shareText() {
  const head = `[${state.siteName || '우리 사업장'}] 위험성평가 결과 (${dayLabel(todayISO(), false)})`
  const ko = shareItems.value.map((t, i) => `${i + 1}. ${t}`).join('\n')
  const other = translated.value && lang.value !== 'ko' ? `\n\n[${LANG_KO[lang.value]}]\n` + translated.value.map((t, i) => `${i + 1}. ${t}`).join('\n') : ''
  return `${head}\n${ko}${other}\n\n위험한 곳을 보면 바로 알려 주세요.`
}
async function share() {
  const text = shareText()
  try {
    if (navigator.share) await navigator.share({ text })
    else { await navigator.clipboard.writeText(text); toast('알릴 내용을 복사했어요. 카톡·게시판에 붙여 넣어 주세요.') }
    state.shareLogs = [{ id: Math.random().toString(36).slice(2), recordId: state.assess.id, method: '결과 공유(전자적 방법)', at: new Date().toISOString(), note: translated.value && lang.value !== 'ko' ? `한국어 + ${LANG_KO[lang.value]}` : '한국어' }, ...state.shareLogs]
  } catch { /* 공유 창을 닫음 */ }
}

async function excel() {
  downloading.value = true
  try {
    const photos = []
    for (const id of state.riskPhotoIds) {
      const data = await photoStore.get(id)
      photos.push(data ? await small(data) : '')
    }
    const blob = await api.file('/api/report', {
      rows: rowsForReport(rows.value, state.edits), site: state.site, interviews: state.interviews, checklist: state.checklist,
      photos, photoNames: state.riskOriginal?.사진파일, date: todayISO(),
    })
    saveBlob(blob, `위험성평가보고서_${todayISO()}.xlsx`)
  } catch (e) { toast(e.message) } finally { downloading.value = false }
}
function finish() {
  confirmFinish.value = false
  finishAssessment()
  resetAssessment({ kind: '수시', keepSite: false })
  router.push('/assess/done')
}
</script>

<template>
  <main class="page has-cta">
    <TopBar title="보고서 다운로드" back="/assess/result" :step="{ kind: state.assess.kind + '평가', n: 6 }" />
    <div v-if="!rows.length" class="empty"><span class="ms">description</span>먼저 판정을 만들어 주세요.<br><router-link to="/assess/risk" class="link">AI 초안 만들기</router-link></div>
    <template v-else>
      <section class="head">
        <h1>{{ STEPS[5].name }}</h1>
        <p>{{ STEPS[5].lead }}</p>
      </section>

      <div v-if="empty.length" class="notice">
        <span class="ms">edit_note</span>
        <span>담당·기한이 빈 위험요인 {{ empty.length }}개가 있어요</span>
        <router-link :to="`/assess/result/${empty[0].번호}`" class="act">채우기</router-link>
      </div>

      <div class="sec-head"><h2>위험성평가표</h2><span class="cap num">{{ rows.length }}개</span></div>
      <router-link v-for="r in rows" :key="r.번호" :to="`/assess/result/${r.번호}`" class="row">
        <Haz :type="r.재해유형" />
        <span class="main"><span class="t" style="font-size: 15px">{{ r.내용 }}</span><span class="s">{{ r.개선가이드 }}</span></span>
        <Risk :value="r.판정" />
      </router-link>

      <div class="band"></div>
      <div class="sec-head"><h2>기록에 꼭 들어가는 것</h2></div>
      <div v-for="x in record4" :key="x.t" class="row plain" style="min-height: 52px">
        <span class="ms" :style="{ color: x.ok ? 'var(--done)' : 'var(--notice-text)', fontSize: '22px' }">{{ x.ok ? 'check_circle' : 'error' }}</span>
        <span class="main"><span class="t" style="font-size: 15px">{{ x.t }}</span><span class="s">{{ x.s }}</span></span>
      </div>
      <p class="pad cap" style="margin: 4px 0 0">산업안전보건법 시행규칙 제37조의4 · 전자 문서로 {{ keepUntil(todayISO()).slice(0, 4) }}년 {{ dayLabel(keepUntil(todayISO()), false) }}까지 3년 보관 · 인쇄·서명은 필요할 때만</p>

      <div class="band"></div>
      <div class="sec-head"><h2>AI 제안을 이렇게 썼어요</h2><AiTag :label="`채택 ${pct}%`" /></div>
      <div class="pad">
        <div class="bar"><span :style="{ flex: adopt.kept || 0.0001, background: 'var(--blue)' }"></span><span v-if="adopt.changed" :style="{ flex: adopt.changed, background: '#A9BEEA' }"></span></div>
        <div class="legend num"><span><i style="background: var(--blue)"></i>그대로 {{ adopt.kept }}</span><span><i style="background: #A9BEEA"></i>사람이 고침 {{ adopt.changed }}</span></div>
      </div>

      <div class="band"></div>
      <div class="sec-head"><h2>근로자에게 알리기</h2></div>
      <p class="pad cap" style="margin: 0 0 8px">작업 전 회의(TBM), 게시, 카톡 같은 전자적 방법으로 알려요 (법 제36조④). 새로 온 근로자에게도요.</p>
      <div class="field" style="padding-top: 0"><span class="label">보낼 언어</span>
        <div class="chips"><button v-for="[k, l] in LANGS" :key="k" type="button" :class="{ on: lang === k }" @click="lang = k; translated = null">{{ l }}</button></div>
      </div>
      <div style="padding: 4px 20px">
        <div style="background: var(--fill); border-radius: 12px; padding: 14px 16px; font-size: 14px; line-height: 1.7">
          <div v-for="(t, k) in (translated || shareItems)" :key="k">{{ k + 1 }}. {{ t }}</div>
          <div v-if="!shareItems.length" class="muted">고쳐야 할 위험요인이 없어요.</div>
          <div v-if="translated && lang !== 'ko'" style="margin-top: 8px"><AiTag label="AI 번역" /> <span class="cap">원문도 함께 보내요</span></div>
        </div>
      </div>
      <div class="pad" style="display: flex; gap: 8px; margin-top: 8px">
        <button v-if="lang !== 'ko'" type="button" class="btn line sm" :disabled="translating || !shareItems.length" @click="translate"><span v-if="translating" class="spin"></span>번역 미리보기</button>
        <button type="button" class="btn line sm" :disabled="!shareItems.length" @click="share"><span class="ms">share</span>카톡·게시판으로 보내기</button>
      </div>

      <div class="band"></div>
      <div class="sec-head"><h2>따로 파일로 받기</h2></div>
      <button type="button" class="row" :disabled="downloading" @click="excel">
        <span class="ms lead-icon">table_view</span>
        <span class="main"><span class="t">보관용 엑셀</span><span class="s">위험성평가표, 감소대책 실행계획(개선 전 사진), 점검 체크리스트, 근로자 청취, 판정기준</span></span>
        <span v-if="downloading" class="spin"></span><span v-else class="ms chev">download</span>
      </button>
      <button type="button" class="row" @click="showIn = true">
        <span class="ms lead-icon">info</span><span class="main"><span class="t">엑셀에 들어가는 것</span></span><span class="ms chev">chevron_right</span>
      </button>
      <p class="foot">AI 결과는 참고용 초안입니다. 최종 판단은 사업주와 안전 전문가가 확인하고 서명해 주세요.</p>
      <div class="notice gray"><span class="ms">lock</span>면담 기록지와 참여 명단 시트에는 근로자 이름·서명이 들어가요. 게시하거나 회의에서 나눌 때는 이 두 시트를 빼 주세요.</div>
    </template>

    <Cta v-if="rows.length"><button type="button" class="btn" @click="empty.length ? (confirmFinish = true) : finish()">평가 마치기</button></Cta>

    <Sheet v-if="confirmFinish" title="담당이 빈 칸이 있어요" @close="confirmFinish = false">
      <p>담당을 정하지 않은 조치 {{ empty.length }}개가 '담당 미정'으로 조치 목록에 들어가요. 나중에 조치 화면에서 정할 수 있어요.</p>
      <div class="btns"><router-link :to="`/assess/result/${empty[0].번호}`" class="btn line sm">채우러 가기</router-link><button class="btn sm" type="button" @click="finish">그대로 마치기</button></div>
    </Sheet>
    <Sheet v-if="showIn" title="엑셀에 들어가는 것" @close="showIn = false">
      <div class="pad" style="font-size: 14px; line-height: 1.75; color: var(--text-2)">
        <p style="margin: 0 0 8px"><strong>기본정보</strong> 업종, 근로자 수, 평가일, 평가 대상 작업. 사업장명·평가 구분·서명은 출력 후 적어요.</p>
        <p style="margin: 0 0 8px"><strong>근로자 청취</strong> 작업 고르기에서 적은 청취 기록과 평가표 반영 번호.</p>
        <p style="margin: 0 0 8px"><strong>점검 체크리스트</strong> 점검 항목과 고른 결과·메모.</p>
        <p style="margin: 0 0 8px"><strong>위험성평가표</strong> 판정 결과. 안전조치 상태·다치면을 엑셀에서 바꿔도 위험성이 다시 계산돼요.</p>
        <p style="margin: 0 0 8px"><strong>감소대책 실행계획</strong> 높음·중간만. 조치 기한은 평가일 기준(높음 = 당일, 중간 = 7일 뒤). 개선 전 사진은 올린 사진에서 자동으로.</p>
        <p style="margin: 0 0 8px"><strong>판정기준</strong> 앱이 쓴 3단계 판단법 표.</p>
        <p style="margin: 0"><strong>면담 기록지, 참여 명단</strong> 인쇄해서 손으로 쓰는 빈 양식.</p>
        <p class="cap" style="margin: 8px 0 0">칸 색: 흰색 = AI가 채움(고칠 수 있음), 회색 = 자동 계산, 노란색 = 출력 후 손으로 적음</p>
      </div>
    </Sheet>
  </main>
</template>
