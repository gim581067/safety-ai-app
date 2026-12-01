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

const router = useRouter()
const askName = ref(false)
const nameInput = ref(state.siteName)
const busy = ref(false)

onMounted(() => { pullShared().catch(() => {}) })

const started = computed(() => !!(state.site || state.checklist || state.riskOriginal))
const firstTime = computed(() => !started.value && !state.records.length)
const s = computed(() => stage.value)
const headline = computed(() => {
  const st = s.value
  if (st.step === 1) return '작업을 고르면\n평가를 시작해요'
  if (st.step === 2 && st.total) return `현장 점검 ${st.total}개 중\n${st.done}개 했어요`
  if (st.step === 2) return '점검 항목을\n만들 차례예요'
  if (st.step === 3) return '점검이 끝났어요\nAI 초안을 만들어요'
  const fix = state.rows.filter((r) => r.판정 !== '하').length
  return `위험요인 ${state.rows.length}개 중\n${fix}개는 고쳐야 해요`
})
const pct = computed(() => {
  const st = s.value
  if (st.total) return Math.round(((st.step - 1) + st.done / st.total) / 4 * 100)
  return Math.round((st.step - 1) / 4 * 100)
})
const ctaLabel = computed(() => ({ 1: '작업 고르기', 2: s.value.total ? '이어서 점검하기' : '점검 항목 만들기', 3: 'AI 초안 만들기', 4: '판정 확인하기' })[s.value.step])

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

    <!-- 처음 온 사람 -->
    <template v-if="firstTime">
      <section class="head" style="padding-top: 28px">
        <div class="eyebrow">위험성평가 도우미</div>
        <h1>작은 사업장도{{ '\n' }}위험성평가를 쉽게</h1>
        <p>작업을 고르고 현장을 점검하면 AI가 위험요인을 찾아 판정 초안을 만들어요. 그 뒤 조치, 근로자 공유, 다시 평가까지 한 기록으로 이어져요.</p>
      </section>
      <div class="pad" style="margin-top: 20px; display: flex; flex-direction: column; gap: 8px">
        <router-link to="/assess/site" class="btn">시작하기</router-link>
        <button type="button" class="btn line sm" :disabled="busy" @click="example">{{ busy ? '불러오는 중' : '예시로 둘러보기' }}</button>
      </div>
      <div class="band" style="margin-top: 28px"></div>
      <section class="sec">
        <div class="sec-head"><h2>이렇게 진행돼요</h2></div>
        <div class="row plain"><span class="ms lead-icon">checklist</span><span class="main"><span class="t">작업 고르기</span><span class="s">업종과 하는 일을 고르면 관련 법령을 찾아요</span></span></div>
        <div class="row plain"><span class="ms lead-icon">photo_camera</span><span class="main"><span class="t">현장 점검</span><span class="s">점검 항목에 있어요·없어요로 답하고 사진을 남겨요</span></span></div>
        <div class="row plain"><span class="ms lead-icon">auto_awesome</span><span class="main"><span class="t">AI 초안과 판정</span><span class="s">위험성은 판단표로 계산하고, 사람이 확인해 고쳐요</span></span></div>
        <div class="row plain"><span class="ms lead-icon">description</span><span class="main"><span class="t">보고서와 조치</span><span class="s">엑셀 보고서를 받고, 고친 사진으로 조치를 끝내요</span></span></div>
      </section>
      <div class="band"></div>
      <section class="sec">
        <div class="sec-head"><h2>알아두세요</h2></div>
        <p class="pad cap" style="font-size: 14px; color: var(--text-2); line-height: 1.7; margin: 4px 0 0">
          AI 결과는 참고용 초안이에요. 최종 판단은 사업주와 안전 전문가가 확인해 주세요.<br>
          얼굴이 나오거나 회사 내부 정보가 담긴 사진은 올리지 마세요.<br>
          무료 AI를 함께 써서 한 사람이 하루에 쓸 수 있는 횟수가 정해져 있어요.
        </p>
      </section>
    </template>

    <!-- 진행 중 -->
    <template v-else>
      <section v-if="started" aria-label="진행 중인 평가" style="padding: 16px 20px 24px; display: flex; flex-direction: column">
        <div style="font-size: 14px; font-weight: 700; color: var(--blue)">{{ state.assess.kind }}평가 하는 중{{ state.riskExample ? ' · 예시' : '' }}</div>
        <h1 style="margin: 6px 0 0; font-size: 24px; line-height: 1.4; font-weight: 700; letter-spacing: -0.02em; white-space: pre-line">{{ headline }}</h1>
        <div class="progress" style="margin-top: 16px" role="progressbar" :aria-valuenow="pct" aria-valuemin="0" aria-valuemax="100"><span :style="{ width: pct + '%' }"></span></div>
        <div class="cap" style="margin-top: 8px">{{ ui.savedAt ? timeAgo(ui.savedAt) + ' 저장됨' : '' }}</div>
        <router-link :to="s.to" class="btn" style="margin-top: 20px; height: 52px; font-size: 16px">{{ ctaLabel }}</router-link>
      </section>
      <section v-else style="padding: 16px 20px 24px">
        <div style="font-size: 14px; font-weight: 700; color: var(--blue)">최근 평가 {{ dayLabel(lastRecord.date, false) }} 마침</div>
        <h1 style="margin: 6px 0 0; font-size: 24px; line-height: 1.4; font-weight: 700; letter-spacing: -0.02em">{{ todo.length ? `고칠 것 ${todo.length}개가 남았어요` : '지금은 할 일을 다 했어요' }}</h1>
        <router-link :to="todo.length ? '/actions' : '/reassess'" class="btn" style="margin-top: 20px; height: 52px; font-size: 16px">{{ todo.length ? '조치 보러 가기' : '새 평가 시작' }}</router-link>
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

    <TabBar />

    <Sheet v-if="askName" title="사업장 이름" @close="askName = false">
      <p>보고서와 근로자 화면 위에 보여요. 회사 내부 정보는 적지 마세요.</p>
      <div class="field"><input v-model="nameInput" class="input" maxlength="30" placeholder="예: 3층 외벽 도장 현장"></div>
      <div class="btns"><button class="btn sm" type="button" @click="saveName">저장</button></div>
    </Sheet>
  </main>
</template>
