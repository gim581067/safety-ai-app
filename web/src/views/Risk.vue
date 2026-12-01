<script setup>
import { STEPS, DRAFT_NOTE } from '../steps.js'
import { clone } from '../hazard.js'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Sheet from '../components/Sheet.vue'
import Haz from '../components/Haz.vue'
import PhotoPicker from '../components/PhotoPicker.vue'
import { state, ui, loadMeta, toast, refreshRemaining, recompute } from '../state.js'
import { api } from '../api.js'
import { photoStore } from '../photos.js'
import { loadExample, hasUserWork } from '../flow.js'

const router = useRouter()
const meta = ref(null)
const running = ref(false)
const steps = ref([])
const finished = ref(false)
const used = ref(0)
const confirm = ref('')
const withCheckPhotos = ref(true)

onMounted(async () => { meta.value = await loadMeta(); refreshRemaining() })

const checkPhotos = computed(() => (state.checklist || []).flatMap((r) => r.사진 || []).filter((id) => !state.riskPhotoIds.includes(id)))
const evaluated = computed(() => state.riskEvaluated || 0)
const newPhotoCount = computed(() => state.riskPhotoIds.length - (state.riskOriginal ? evaluated.value : 0) + (withCheckPhotos.value ? checkPhotos.value.length : 0))
const lawCount = computed(() => (state.checklist || []).filter((r) => r.근거).length)
const calls = computed(() => Math.max(1, Math.ceil(Math.max(0, state.riskOriginal ? newPhotoCount.value : state.riskPhotoIds.length + (withCheckPhotos.value ? checkPhotos.value.length : 0)) / (meta.value?.perCall || 4))))

function changed() {
  return !!state.riskOriginal && (Object.values(state.answers).some(Boolean) || Object.keys(state.edits).length > 0)
}
function ask(kind) {
  if (kind === 'example' && (changed() || hasUserWork())) { confirm.value = 'example'; return }
  if (kind === 'fresh' && changed()) { confirm.value = 'fresh'; return }
  go(kind)
}

async function go(kind) {
  confirm.value = ''
  if (kind === 'example') {
    try { await loadExample(); toast('가상의 제조업 사업장 예시 결과예요'); router.push('/assess/result') } catch (e) { toast(e.message) }
    return
  }
  const more = kind === 'more'
  if (!state.work.trim() && !(more && newPhotoCount.value > 0)) { toast('작업 상황을 먼저 적어주세요.'); return }
  if (withCheckPhotos.value && checkPhotos.value.length) state.riskPhotoIds = [...state.riskPhotoIds, ...checkPhotos.value]
  const start = more ? evaluated.value : 0
  const ids = state.riskPhotoIds.slice(start)
  const per = meta.value?.perCall || 4
  const groups = ids.length ? Array.from({ length: Math.ceil(ids.length / per) }, (_, n) => ids.slice(n * per, n * per + per)) : [[]]
  running.value = true
  finished.value = false
  used.value = 0
  steps.value = [
    { title: '점검 결과와 작업 정리', detail: `점검 ${(state.checklist || []).length}개 · 면담 ${state.interviews.length}건`, s: 'run' },
    ...groups.map((g, n) => ({ title: groups.length > 1 ? `사진 묶음 ${n + 1}/${groups.length} 보기` : (g.length ? `사진 ${g.length}장 보기` : '작업 상황 글 보기'), detail: 'AI가 위험요인을 찾아요', s: 'wait' })),
    { title: '판단표로 위험성 계산', detail: '안전조치 상태 × 다치면 → 높음·중간·낮음', s: 'wait' },
  ]
  await new Promise((r) => setTimeout(r, 350))
  steps.value[0].s = 'done'
  let rows = more ? clone(state.riskOriginal.위험요인) : null
  let added = 0, skipped = 0, done = 0
  for (const [n, g] of groups.entries()) {
    steps.value[n + 1].s = 'run'
    try {
      const photos = (await Promise.all(g.map((id) => photoStore.get(id)))).filter(Boolean)
      const res = await api.post('/api/risk/evaluate', {
        work: state.work, site: state.site, checklist: state.checklist, interviews: state.interviews,
        photos, zone: state.zone, photoOffset: start + n * per, existing: rows, firstBatch: !more && n === 0,
      })
      added += res.더함; skipped += res.같아서뺌
      rows = res.위험요인
      ui.remaining = res.remaining
      used.value += 1
      done += 1
      steps.value[n + 1].s = 'done'
      steps.value[n + 1].detail = `위험요인 ${res.더함}개 찾음`
    } catch (e) {
      steps.value[n + 1].s = 'fail'
      steps.value[n + 1].detail = e.message
      toast(e.message)
      if (done) toast(`사진 묶음 ${groups.length}개 중 ${done}개까지 찾은 위험요인은 넣었어요. 나머지는 '이어서 평가하기'로 해 주세요.`)
      break
    }
  }
  if (!done) { running.value = false; return }
  if (!more && done > 1) rows = (await api.post('/api/risk/sort', { rows })).위험요인
  const evaluatedCount = start + groups.slice(0, done).reduce((s, g) => s + g.length, 0)
  state.riskOriginal = { 사진파일: evaluatedCount ? `사진 ${evaluatedCount}장` : null, 위험요인: rows }
  state.riskEvaluated = evaluatedCount
  state.riskExample = ''
  state.riskPhotoNames = state.riskPhotoIds.map((_, k) => `사진${k + 1}.jpg`)
  if (!more) { state.answers = {}; state.edits = {} }
  const last = steps.value[steps.value.length - 1]
  last.s = 'run'
  await recompute()
  last.s = 'done'
  if (more) toast(`위험요인 ${added}개를 더했어요.` + (skipped ? ` 이미 있는 것과 같은 ${skipped}개는 뺐어요.` : ''))
  finished.value = true
}

// 결과 요약
const rows = computed(() => state.rows)
const counts = computed(() => ({ 상: rows.value.filter((r) => r.판정 === '상').length, 중: rows.value.filter((r) => r.판정 === '중').length, 하: rows.value.filter((r) => r.판정 === '하').length }))
const mustSee = computed(() => rows.value.flatMap((r) => {
  const why = []
  if (r['현장 확인 대상']) why.push('사진·글로 안전조치를 확인하지 못했어요')
  if (r['청취 기록번호'] && r['찾은 경로'] === '청취·아차사고' && r.재해유형 === '기타') why.push('아차사고라 프로그램이 넣었어요 · 재해유형 확인')
  if (!r.근거) why.push('앱 법령 표에 없어요 · 근거 조항 확인')
  return why.length ? [{ r, why: why[0] }] : []
}).slice(0, 5))
</script>

<template>
  <main class="page has-cta">
    <TopBar title="현장 위험 평가" back="/assess/check" :step="{ kind: state.assess.kind + '평가', n: 5 }" />

    <template v-if="!running">
      <section class="head">
        <h1>{{ STEPS[4].name }}</h1>
        <p>{{ STEPS[4].lead }}</p>
        <p class="cap" style="margin-top: 6px">점검 {{ (state.checklist || []).length }}개 · 사진 {{ state.riskPhotoIds.length + (withCheckPhotos ? checkPhotos.length : 0) }}장 · 면담 {{ state.interviews.length }}건 · 법령 {{ lawCount }}조항</p>
      </section>
      <div v-if="state.riskExample" class="notice gray"><span class="ms">info</span>가상의 제조업 사업장 예시 결과예요. 예시 작업 상황: {{ state.riskExample }}</div>

      <div class="field">
        <label for="work">작업 상황 (필수)</label>
        <textarea id="work" v-model="state.work" class="textarea" rows="4" maxlength="1500" placeholder="예: 지게차로 원료 포대를 하역하고, 컨베이어에서 포장 작업을 합니다. 후방 경보음은 있지만 보행 통로 표시는 없고, 컨베이어 덮개는 설치되어 있습니다."></textarea>
        <div class="help">지금 하고 있는 안전조치(덮개, 난간, 유도자, 보호구 등)도 같이 적어 주세요. 확인되지 않는 안전조치는 '없음'으로 보고 판정해요.</div>
      </div>

      <div class="field" style="padding-bottom: 0"><span class="label">작업장 사진 (선택, 최대 {{ meta?.maxUpload || 20 }}장)</span></div>
      <PhotoPicker v-model="state.riskPhotoIds" :max="meta?.maxUpload || 20" />
      <button v-if="checkPhotos.length" type="button" class="check" :class="{ on: withCheckPhotos }" @click="withCheckPhotos = !withCheckPhotos">
        <span class="box"><span class="ms">check</span></span><span class="t" style="font-size: 15px">현장 점검에서 찍은 사진 {{ checkPhotos.length }}장도 함께 보내기</span>
      </button>
      <p class="pad cap" style="margin: 0">같은 현장을 여러 방향에서 찍으면 더 정확해요. 사진이 4장보다 많으면 4장씩 나눠 AI를 {{ calls }}번 불러요. 얼굴이나 회사 내부 정보가 담긴 사진은 올리지 마세요.</p>

      <div class="field">
        <label for="zone">구역 이름 (선택)</label>
        <input id="zone" v-model="state.zone" class="input" maxlength="30" placeholder="예: 하역장, 2층 포장실">
        <div class="help">넓은 현장을 구역마다 나눠 찍을 때 써요. 구역마다 사진을 바꿔 '이어서 평가하기'를 누르면 한 표에 모여요.</div>
      </div>

      <div class="pad" style="display: flex; flex-direction: column; gap: 8px; margin-top: 8px">
        <button v-if="state.riskOriginal" type="button" class="btn line sm" :disabled="!meta?.hasAiKey" @click="go('more')"><span class="ms">add</span>이어서 평가하기 (지금 결과에 더하기)</button>
        <button type="button" class="btn line sm" @click="ask('example')">예시로 체험하기</button>
      </div>
      <p class="pad cap" style="margin-top: 8px">{{ meta && !meta.hasAiKey ? 'AI 열쇠가 설정되지 않아 지금은 예시만 볼 수 있어요.' : `AI 오늘 ${ui.remaining ?? '-'}번 남음 · 한 사람당 하루 10번` }}</p>
    </template>

    <template v-else>
      <section class="head">
        <h1>{{ finished ? `위험요인 ${rows.length}개` : 'AI가 초안을\n만들고 있어요' }}</h1>
        <p v-if="finished" class="num">AI {{ used }}번 사용 · 오늘 {{ ui.remaining ?? '-' }}번 남음</p>
      </section>
      <div v-if="!finished || true" style="padding: 8px 20px">
        <div v-for="(s, n) in steps" :key="n" style="display: flex; gap: 12px; padding: 10px 0">
          <span style="flex: none; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center"
            :style="s.s === 'done' ? 'background: var(--blue); color: #fff' : s.s === 'fail' ? 'background: var(--high); color: #fff' : 'background: var(--fill)'">
            <span v-if="s.s === 'run'" class="spin" style="width: 18px; height: 18px"></span>
            <span v-else-if="s.s === 'done'" class="ms" style="font-size: 16px">check</span>
            <span v-else-if="s.s === 'fail'" class="ms" style="font-size: 16px">close</span>
          </span>
          <span><span style="display: block; font-size: 15px; font-weight: 500" :style="s.s === 'wait' ? 'color: var(--text-3)' : ''">{{ s.title }}</span><span class="cap">{{ s.detail }}</span></span>
        </div>
      </div>
      <template v-if="finished">
        <div class="pad" style="margin-top: 8px">
          <div class="bar" role="img" :aria-label="`높음 ${counts.상}, 중간 ${counts.중}, 낮음 ${counts.하}`">
            <span v-if="counts.상" :style="{ flex: counts.상, background: '#D92D20' }"></span><span v-if="counts.중" :style="{ flex: counts.중, background: '#F79009' }"></span><span v-if="counts.하" :style="{ flex: counts.하, background: '#D1D6DB' }"></span>
          </div>
          <div class="legend num"><span><i style="background: #D92D20"></i>높음 {{ counts.상 }}</span><span><i style="background: #F79009"></i>중간 {{ counts.중 }}</span><span><i style="background: #D1D6DB"></i>낮음 {{ counts.하 }}</span></div>
        </div>
        <template v-if="mustSee.length">
          <div class="band" style="margin-top: 20px"></div>
          <div class="sec-head"><h2>사람이 꼭 볼 것 <span class="num">{{ mustSee.length }}</span>개</h2></div>
          <router-link v-for="m in mustSee" :key="m.r.번호" :to="`/assess/result/${m.r.번호}`" class="row">
            <Haz :type="m.r.재해유형" />
            <span class="main"><span class="t">{{ m.r.내용 }}</span><span class="s">{{ m.why }}</span></span>
            <span class="ms chev">chevron_right</span>
          </router-link>
        </template>
        <div class="pad" style="margin-top: 12px"><button type="button" class="btn text" @click="running = false">입력 화면으로</button></div>
      </template>
    </template>

    <Cta>
      <router-link v-if="finished || (state.riskOriginal && !running)" to="/assess/result" class="btn">판정 확인하기</router-link>
      <button v-else type="button" class="btn" :disabled="running || !meta?.hasAiKey" @click="ask('fresh')">
        <span v-if="running" class="spin"></span>{{ running ? '만드는 중' : 'AI 초안 만들기' }}
      </button>
      <button v-if="state.riskOriginal && !running" type="button" class="btn text" style="width: 100%" :disabled="!meta?.hasAiKey" @click="ask('fresh')">처음부터 다시 만들기</button>
    </Cta>

    <Sheet v-if="confirm" :title="confirm === 'fresh' ? '판정을 새로 만들까요?' : '예시로 바꿀까요?'" @close="confirm = ''">
      <p v-if="confirm === 'fresh'">'현장에서 확인해 주세요' 답과 사람이 고친 판정·이유·담당·기한이 사라져요.</p>
      <p v-else>지금 적은 작업, 근로자 청취, 점검 항목, 판정이 가상의 예시로 바뀌어요.</p>
      <div class="btns"><button class="btn line sm" type="button" @click="confirm = ''">취소</button><button class="btn sm" type="button" @click="go(confirm)">{{ confirm === 'fresh' ? '새로 만들기' : '예시로 바꾸기' }}</button></div>
    </Sheet>
  </main>
</template>
