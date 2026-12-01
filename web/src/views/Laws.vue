<script setup>
import { STEPS, DRAFT_NOTE } from '../steps.js'
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import { state, ui, loadMeta, toast } from '../state.js'
import AiTag from '../components/AiTag.vue'
import { api } from '../api.js'

const route = useRoute()
const inFlow = computed(() => route.path.startsWith('/assess'))
const site = computed(() => state.site || state.records[0]?.site || null)
const data = ref(null)
const meta = ref(null)
const showCommon = ref(false)
const q = ref('')
const byText = ref(false)
const found = ref(null)
const searching = ref(false)
// AI 추천: 앱 법령 목록 안에서만 고른다 (조문을 만들지 않음). 원래 '관련'(낱말 겹침) 표시는 그대로.
const picks = ref(state.lawPicks && state.lawPicksFor === JSON.stringify(state.site?.작업상세 || state.site?.주요작업) ? state.lawPicks : null)
const picking = ref(false)
const pickOf = (r) => (picks.value || []).find((p) => p.label === r.label)
const sortedRows = computed(() => {
  const rows = data.value?.rows || []
  if (!picks.value) return rows
  return [...rows].sort((a, b) => (pickOf(b) ? 1 : 0) - (pickOf(a) ? 1 : 0))
})
async function pickLaws() {
  picking.value = true
  try {
    const res = await api.post('/api/ai/pick-laws', { site: site.value })
    picks.value = res.picks
    state.lawPicks = res.picks
    state.lawPicksFor = JSON.stringify(site.value?.작업상세 || site.value?.주요작업)
    ui.remaining = res.remaining
  } catch (e) { toast(e.message) } finally { picking.value = false }
}

onMounted(async () => {
  meta.value = await loadMeta()
  if (!site.value) return
  try {
    data.value = await api.post('/api/laws', { site: site.value })
    q.value = data.value.searchHint
    showCommon.value = !data.value.rows.length
  } catch (e) { toast(e.message) }
})

async function search() {
  if (!q.value.trim()) return
  searching.value = true
  try { found.value = await api.get(`/api/laws/search?q=${encodeURIComponent(q.value.trim())}&by_text=${byText.value}`) }
  catch (e) { toast(e.message) } finally { searching.value = false }
}
</script>

<template>
  <main class="page" :class="{ 'has-cta': inFlow }">
    <TopBar title="관련 법령" :step="inFlow ? { kind: state.assess.kind + '평가', n: 2 } : null" />
    <section class="head">
      <h1>{{ STEPS[1].name }}</h1>
      <p>{{ STEPS[1].lead }}</p>
      <p v-if="site" class="cap" style="margin-top: 6px">{{ site.업종 }} · {{ site.주요작업.join(', ') }}</p>
    </section>

    <div v-if="!site" class="empty"><span class="ms">gavel</span>먼저 작업을 골라 주세요.<br><router-link to="/assess/site" class="link">작업 고르기</router-link></div>

    <template v-else-if="data">
      <div class="notice blue" style="flex-direction: column; gap: 4px"><div v-for="line in data.duty" :key="line">{{ line }}</div></div>
      <div v-if="data.missing.length" class="notice gray"><span class="ms">info</span><span><strong>{{ data.missing.join(', ') }}</strong>에 맞는 조항은 아직 목록에 없어요. 지금은 건설업·제조업·시설관리(조경)의 대표 작업 조항만 들어 있어요. {{ meta?.hasLawKey ? '아래에서 다른 법령을 찾아보세요.' : '국가법령정보센터에서 작업 이름으로 확인해 주세요.' }}</span></div>
      <div v-if="data.otherLaws" class="notice"><span class="ms">warning</span>위험물·화약류·고압가스·화학물질을 다루는 작업은 「위험물안전관리법」, 「총포·도검·화약류 등의 안전관리에 관한 법률」, 「고압가스 안전관리법」, 「화학물질관리법」 같은 법령도 따로 확인해야 해요. 이 앱은 산업안전보건 법령만 다뤄요.</div>

      <div class="sec-head"><h2>업종별 관련 조항</h2><span class="cap num">{{ data.rows.length }}개</span></div>
      <p v-if="!data.rows.length" class="pad cap">'{{ site.업종 }}'의 법령 자료는 아직 준비 중이에요. 아래 공통 법령을 참고해 주세요.</p>
      <div v-if="data.rows.length" class="pad" style="display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 4px">
        <span class="cap">{{ picks ? `AI가 우리 작업에 맞는 조항 ${picks.length}개를 골랐어요 (이 목록 안에서만)` : '"관련"은 작업 이름과 낱말이 겹치는 조항이에요.' }}</span>
        <button v-if="!picks" type="button" class="btn xs gray" :disabled="picking || !meta?.hasAiKey" @click="pickLaws">
          <span v-if="picking" class="spin" style="width: 16px; height: 16px"></span><span v-else class="ms" style="font-size: 18px">auto_awesome</span>AI로 고르기
        </button>
      </div>
      <a v-for="(r, i) in sortedRows" :key="i" :href="r.원문링크" target="_blank" rel="noopener" class="row" style="align-items: flex-start">
        <span class="main">
          <span class="t" style="font-size: 15px">{{ r.label }}</span>
          <span class="s">{{ r.주요작업 }}{{ r.사진판단포인트 ? ' · ' + r.사진판단포인트 : '' }}</span>
          <span v-if="pickOf(r)" class="s" style="color: var(--blue)"><AiTag label="AI 추천" /> {{ pickOf(r).task }} · {{ pickOf(r).why }}</span>
        </span>
        <span v-if="r.관련" class="r" style="color: var(--blue); font-weight: 700">관련</span>
        <span class="ms chev">open_in_new</span>
      </a>

      <template v-if="meta?.hasLawKey">
        <div class="band"></div>
        <div class="sec-head"><h2>다른 법령 찾아보기</h2></div>
        <p class="pad cap" style="margin: 0 0 8px">국가법령정보센터의 현행 법령 전체에서 찾아요. 예: 연구실, 화약, 위험물, 가스</p>
        <form class="field" style="display: flex; gap: 8px" @submit.prevent="search">
          <input v-model="q" class="input" placeholder="검색어" aria-label="법령 검색어">
          <button class="btn gray sm" type="submit" style="width: 72px; flex: none" :disabled="searching">찾기</button>
        </form>
        <div class="field" style="padding-top: 0"><div class="seg"><button type="button" :class="{ on: !byText }" @click="byText = false">법령 이름</button><button type="button" :class="{ on: byText }" @click="byText = true">법령 내용</button></div></div>
        <template v-if="found">
          <p class="pad cap">'{{ q }}' 검색 결과 {{ found.법령.length }}개{{ found.전체 > found.법령.length ? ` (전체 ${found.전체}개 중)` : '' }}</p>
          <a v-for="l in found.법령" :key="l.이름" :href="l.링크" target="_blank" rel="noopener" class="row">
            <span class="main"><span class="t" style="font-size: 15px">{{ l.이름 }}</span><span class="s">{{ [l.종류, l.소관부처, l.시행일자 && '시행 ' + l.시행일자].filter(Boolean).join(' · ') }}</span></span>
            <span class="ms chev">open_in_new</span>
          </a>
        </template>
      </template>

      <div class="band"></div>
      <button type="button" class="row" :aria-expanded="showCommon" @click="showCommon = !showCommon">
        <span class="main"><span class="t">모든 업종에 공통으로 해당하는 법령</span></span>
        <span class="ms chev">{{ showCommon ? 'expand_less' : 'expand_more' }}</span>
      </button>
      <template v-if="showCommon">
        <a v-for="(r, i) in data.common" :key="'c' + i" :href="r.원문링크" target="_blank" rel="noopener" class="row" style="align-items: flex-start">
          <span class="main"><span class="t" style="font-size: 15px">{{ r.label }}</span><span class="s">{{ r.내용 }}</span></span>
          <span class="ms chev">open_in_new</span>
        </a>
      </template>
      <p class="foot">법령 자료 확인일 {{ data.checkedOn }} · 최신 조문은 원문 링크에서 꼭 확인해 주세요. 이 안내는 참고용이고, 법적 판단은 전문가의 확인이 필요해요.</p>
    </template>
    <div v-else class="empty"><span class="spin" style="margin: 0 auto"></span></div>

    <Cta v-if="inFlow"><router-link to="/assess/checklist" class="btn">점검 항목 만들기</router-link></Cta>
  </main>
</template>
