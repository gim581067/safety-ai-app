<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import TopBar from '../components/TopBar.vue'
import Cta from '../components/Cta.vue'
import Haz from '../components/Haz.vue'
import Risk from '../components/Risk.vue'
import { state, toast } from '../state.js'
import { api, saveBlob } from '../api.js'
import { photoStore, small } from '../photos.js'
import { dayLabel } from '../hazard.js'
import { rowsForReport } from '../flow.js'

const route = useRoute()
const rec = computed(() => state.records.find((r) => r.id === route.params.id))
const acts = computed(() => state.actions.filter((a) => a.recordId === rec.value?.id))
const busy = ref(false)
function actFor(no) { return acts.value.find((a) => a.no === no) }
async function excel() {
  busy.value = true
  try {
    const photos = []
    for (const id of rec.value.photoIds || []) {
      const d = await photoStore.get(id)
      photos.push(d ? await small(d) : '')
    }
    saveBlob(await api.file('/api/report', { rows: rowsForReport(rec.value.rows, rec.value.edits || {}), site: rec.value.site, interviews: rec.value.interviews, checklist: rec.value.checklist, photos, date: rec.value.date }), `위험성평가보고서_${rec.value.date}.xlsx`)
  } catch (e) { toast(e.message) } finally { busy.value = false }
}
</script>

<template>
  <main class="page has-cta">
    <TopBar title="평가 기록" back="/records" />
    <div v-if="!rec" class="empty">기록을 찾지 못했어요.</div>
    <template v-else>
      <section class="head">
        <div class="eyebrow">{{ rec.kind }}평가{{ rec.reason ? ' · ' + rec.reason : '' }}</div>
        <h1>{{ dayLabel(rec.date) }}</h1>
        <p>{{ rec.site?.업종 }} · {{ (rec.site?.주요작업 || []).join(', ') }}</p>
      </section>
      <div class="kv"><span class="k">보관 기한</span><span class="v">{{ rec.keepUntil }}까지 (대책 수립 다음 날부터 3년)</span></div>
      <div class="kv"><span class="k">참여</span><span class="v">{{ rec.together || '-' }}{{ rec.workers ? ` · 청취 ${rec.workers}건` : '' }}</span></div>
      <div class="kv"><span class="k">AI 제안</span><span class="v">그대로 {{ rec.adoption?.kept }} · 사람이 고침 {{ rec.adoption?.changed }}</span></div>
      <div class="band"></div>
      <div class="sec-head"><h2>위험요인과 이행 결과</h2></div>
      <router-link v-for="r in rec.rows" :key="r.번호" :to="actFor(r.번호) ? `/actions/${actFor(r.번호).id}` : $route.path" class="row">
        <Haz :type="r.재해유형" />
        <span class="main"><span class="t" style="font-size: 15px">{{ r.내용 }}</span>
          <span class="s">{{ actFor(r.번호) ? (actFor(r.번호).status === 'done' ? `${dayLabel(actFor(r.번호).doneAt, false)} 고침` : `조치 중 · ${actFor(r.번호).owner || '담당 미정'}`) : '지금 상태 유지' }}</span></span>
        <span style="display: flex; align-items: center; gap: 4px"><Risk :value="r.판정" nodot /><template v-if="actFor(r.번호)?.status === 'done'"><span class="ms" style="font-size: 16px; color: var(--text-3)">arrow_forward</span><Risk :value="actFor(r.번호).riskAfter" nodot /></template></span>
      </router-link>
      <div class="band"></div>
      <button type="button" class="row" :disabled="busy" @click="excel"><span class="ms lead-icon">table_view</span><span class="main"><span class="t">보관용 엑셀 받기</span></span><span v-if="busy" class="spin"></span><span v-else class="ms chev">download</span></button>
    </template>
    <Cta v-if="rec"><router-link :to="`/reassess?from=${rec.id}`" class="btn">이걸로 다시 평가</router-link></Cta>
  </main>
</template>
