<script setup>
import DeskHome from './desk/DeskHome.vue'
import { isDesk } from '../desk.js'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import TabBar from '../components/TabBar.vue'
import Haz from '../components/Haz.vue'
import Risk from '../components/Risk.vue'
import Sheet from '../components/Sheet.vue'
import { state, ui, stage, pullShared, toast } from '../state.js'
import { loadExample } from '../flow.js'
import { dueText, isOverdue, timeAgo, todayISO, dayLabel } from '../hazard.js'
import SixSteps from '../components/SixSteps.vue'
import ResetSheet from '../components/ResetSheet.vue'
import { HOME, TOTAL } from '../steps.js'

const router = useRouter()
const askName = ref(false)
const nameInput = ref(state.siteName)
const busy = ref(false)
const askReset = ref(false)

onMounted(() => { pullShared().catch(() => {}) })

const started = computed(() => !!(state.site || state.checklist || state.riskOriginal))
const firstTime = computed(() => !started.value && !state.records.length)
const s = computed(() => stage.value)
const headline = computed(() => {
  const st = s.value
  if (st.step === 1) return '1단계 사업장 정보부터\n시작해요'
  if (st.step === 3) return '3단계 체크리스트를\n만들 차례예요'
  if (st.step === 4) return `체크리스트 ${st.total}개 중\n${st.done}개 점검했어요`
  if (st.to === '/assess/risk') return '점검이 끝났어요\n5단계 현장 위험 평가를 해요'
  const fix = state.rows.filter((r) => r.판정 !== '하').length
  return `위험요인 ${state.rows.length}개 중\n${fix}개는 고쳐야 해요`
})
const pct = computed(() => {
  const st = s.value
  if (st.total) return Math.round(((st.step - 1) + st.done / st.total) / TOTAL * 100)
  return Math.round((st.step - 1) / TOTAL * 100)
})
const ctaLabel = computed(() => (s.value.step === 4 ? '이어서 점검하기' : s.value.step === 5 && s.value.to === '/assess/result' ? '판정 확인하기' : `${s.value.name.slice(2)} 하기`))

const todo = computed(() => state.actions.filter((a) => a.status !== 'done')
  .sort((a, b) => (a.due || '9999').localeCompare(b.due || '9999')))
const tbmToday = computed(() => state.tbm[todayISO()])
const newReports = computed(() => ui.reports.filter((r) => r.status === '새것').length)
const lastRecord = computed(() => state.records[0])
const nextRegular = computed(() => {
  if (!lastRecord.value) return ''
  const d = new Date(lastRecord.value.date)
  d.setFullYear(d.getFullYear() + 1)
  return `다음 정기평가 ${String(d.getFullYear()).slice(2)}년 ${d.getMonth() + 1}월`
})

function saveName() {
  state.siteName = nameInput.value.trim().slice(0, 30)
  askName.value = false
}
async function example() {
  busy.value = true
  try {
    await loadExample()
    toast('가상의 제조업 사업장 예시를 넣었어요')
    router.push('/assess/result')
  } catch (e) { toast(e.message) } finally { busy.value = false }
}
</script>

<template>
  <DeskHome v-if="isDesk" />
  <main v-else class="page has-tabs">
    <header class="top" style="padding-left: 12px">
      <button type="button" class="btn text" style="color: var(--text); font-size: 18px; font-weight: 700; gap: 4px" @click="askName = true">
        {{ state.siteName || '내 사업장' }}<span class="ms" style="font-size: 20px">expand_more</span>
      </button>
      <span style="flex: 1"></span>
      <router-link to="/notify" class="icon-btn" aria-label="알림 설정"><span class="ms">notifications</span></router-link>
    </header>

    <!-- 처음 온 사람: 원래 앱 홈 글 그대로 -->
    <template v-if="firstTime">
      <section class="head" style="padding-top: 24px">
        <div class="eyebrow">{{ HOME.title }}</div>
        <h1>{{ HOME.sub }}</h1>
        <p>{{ HOME.body }}</p>
      </section>
      <div class="pad" style="margin-top: 20px; display: flex; flex-direction: column; gap: 8px">
        <router-link to="/assess/site" class="btn">시작하기</router-link>
        <button type="button" class="btn line sm" :disabled="busy" @click="example">{{ busy ? '불러오는 중' : '예시로 둘러보기' }}</button>
      </div>
      <div class="band" style="margin-top: 28px"></div>
      <section class="sec">
        <div class="sec-head"><h2>이렇게 진행돼요</h2></div>
        <SixSteps />
      </section>
      <div class="band"></div>
      <section class="sec">
        <div class="sec-head"><h2>알아두세요</h2></div>
        <ul class="pad" style="margin: 4px 0 0; padding-left: 40px; font-size: 15px; color: var(--text-2); line-height: 1.8">
          <li v-for="(n, k) in HOME.notes" :key="k"><template v-if="n.length === 3">{{ n[0] }}<strong style="color: var(--text)">{{ n[1] }}</strong>{{ n[2] }}</template><template v-else>{{ n[0] }}</template></li>
        </ul>
      </section>
      <p class="foot">{{ HOME.source }}</p>
    </template>

    <!-- 진행 중 -->
    <template v-else>
      <section v-if="started" aria-label="진행 중인 평가" style="padding: 16px 20px 24px; display: flex; flex-direction: column">
        <div style="font-size: 14px; font-weight: 700; color: var(--blue)">{{ state.assess.kind }}평가 하는 중{{ state.riskExample ? ' · 예시' : '' }}</div>
        <h1 style="margin: 6px 0 0; font-size: 24px; line-height: 1.4; font-weight: 700; letter-spacing: -0.02em; white-space: pre-line">{{ headline }}</h1>
        <div class="progress" style="margin-top: 16px" role="progressbar" :aria-valuenow="pct" aria-valuemin="0" aria-valuemax="100"><span :style="{ width: pct + '%' }"></span></div>
        <div class="cap" style="margin-top: 8px">{{ ui.savedAt ? timeAgo(ui.savedAt) + ' 저장됨' : '' }}</div>
        <router-link :to="s.to" class="btn" style="margin-top: 20px; height: 52px; font-size: 16px">{{ ctaLabel }}</router-link>
        <button type="button" class="btn text" style="width: 100%; margin-top: 4px; color: var(--text-3); font-size: 14px" @click="askReset = true">처음부터 다시</button>
      </section>
      <section v-else style="padding: 16px 20px 24px">
        <div style="font-size: 14px; font-weight: 700; color: var(--blue)">최근 평가 {{ dayLabel(lastRecord.date, false) }} 마침</div>
        <h1 style="margin: 6px 0 0; font-size: 24px; line-height: 1.4; font-weight: 700; letter-spacing: -0.02em">{{ todo.length ? `고칠 것 ${todo.length}개가 남았어요` : '지금은 할 일을 다 했어요' }}</h1>
        <router-link :to="todo.length ? '/actions' : '/reassess'" class="btn" style="margin-top: 20px; height: 52px; font-size: 16px">{{ todo.length ? '조치 보러 가기' : '새 평가 시작' }}</router-link>
        <button type="button" class="btn text" style="width: 100%; margin-top: 4px; color: var(--text-3); font-size: 14px" @click="askReset = true">처음부터 다시</button>
      </section>

      <template v-if="todo.length">
        <div class="band" style="margin: 0"></div>
        <section class="sec" aria-label="해야 할 조치">
          <div class="sec-head"><h2>해야 할 조치 <span class="num">{{ todo.length }}</span></h2><router-link to="/actions" class="more">전체</router-link></div>
          <router-link v-for="a in todo.slice(0, 3)" :key="a.id" :to="`/actions/${a.id}`" class="row">
            <Haz :type="a.type" />
            <span class="main"><span class="t">{{ a.measure || a.content }}</span>
              <span class="s">{{ a.owner || '담당 미정' }} · <span :style="isOverdue(a.due) ? 'color: var(--high); font-weight: 500' : ''">{{ dueText(a.due) || '기한 미정' }}</span></span></span>
            <Risk :value="a.risk" />
          </router-link>
        </section>
      </template>

      <div class="band" style="margin: 0"></div>
      <nav class="sec" aria-label="현장 메뉴">
        <router-link to="/tbm" class="row" style="min-height: 56px"><span class="ms lead-icon">groups</span><span class="main"><span class="t">오늘 TBM 일지</span></span><span class="r">{{ tbmToday ? '썼어요' : '아직 안 썼어요' }}</span><span class="ms chev">chevron_right</span></router-link>
        <router-link to="/inbox" class="row" style="min-height: 56px"><span class="ms lead-icon">campaign</span><span class="main"><span class="t">근로자 제보</span></span><span class="r" :style="newReports ? 'color: var(--blue); font-weight: 700' : ''">{{ newReports ? `새 제보 ${newReports}` : '' }}</span><span class="ms chev">chevron_right</span></router-link>
        <router-link to="/reassess" class="row" style="min-height: 56px"><span class="ms lead-icon">add</span><span class="main"><span class="t">새 평가 시작</span></span><span class="ms chev">chevron_right</span></router-link>
        <router-link to="/records" class="row" style="min-height: 56px"><span class="ms lead-icon">folder_open</span><span class="main"><span class="t">보고서·기록</span></span><span class="r">{{ nextRegular }}</span><span class="ms chev">chevron_right</span></router-link>
        <router-link to="/laws" class="row" style="min-height: 56px"><span class="ms lead-icon">gavel</span><span class="main"><span class="t">관련 법령</span></span><span class="ms chev">chevron_right</span></router-link>
      </nav>
    </template>

    <template v-if="started">
      <div class="band" style="margin: 0"></div>
      <section class="sec">
        <div class="sec-head"><h2>이렇게 진행돼요</h2><span class="cap num">{{ s.step }}/{{ TOTAL }}</span></div>
        <SixSteps :current="s.step" />
      </section>
    </template>
    <TabBar />
    <ResetSheet v-if="askReset" @close="askReset = false" />

    <Sheet v-if="askName" title="사업장 이름" @close="askName = false">
      <p>보고서와 근로자 화면 위에 보여요. 회사 내부 정보는 적지 마세요.</p>
      <div class="field"><input v-model="nameInput" class="input" maxlength="30" placeholder="예: 3층 외벽 도장 현장"></div>
      <div class="btns"><button class="btn sm" type="button" @click="saveName">저장</button></div>
    </Sheet>
  </main>
</template>
