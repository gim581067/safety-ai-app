<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import Haz from '../components/Haz.vue'
import AiTag from '../components/AiTag.vue'
import { api } from '../api.js'
import { tr } from '../worker-i18n.js'
import { LANGS, dayLabel } from '../hazard.js'

const route = useRoute()
const code = String(route.params.code || '').toUpperCase()
const data = ref(null)
const error = ref('')
const lang = ref(localStorage.getItem('ra.wlang') || 'ko')
const done = ref(null)
const sending = ref(false)

function device() {
  let d = localStorage.getItem('ra.device')
  if (!d) { d = Math.random().toString(36).slice(2, 12); localStorage.setItem('ra.device', d) }
  return d
}
onMounted(async () => {
  try {
    data.value = await api.get(`/api/public/${code}`)
    if (!data.value.languages.includes(lang.value)) lang.value = 'ko'
  } catch (e) { error.value = e.message }
})
const t = computed(() => tr(lang.value))
const tbm = computed(() => data.value?.tbm || {})
const items = computed(() => {
  const list = tbm.value.items || []
  const tx = lang.value !== 'ko' ? tbm.value.translations?.[lang.value] : null
  return list.map((x, i) => ({ ...x, content: tx?.[i * 2] || x.content, todo: tx?.[i * 2 + 1] || x.todo }))
})
const note = computed(() => {
  const tx = lang.value !== 'ko' ? tbm.value.translations?.[lang.value] : null
  const n = tx ? tx[(tbm.value.items || []).length * 2] : tbm.value.note
  return n && n !== '-' ? n : ''
})
const langs = computed(() => LANGS.filter(([k]) => (data.value?.languages || ['ko']).includes(k)))
function setLang(k) { lang.value = k; localStorage.setItem('ra.wlang', k) }
async function confirm() {
  sending.value = true
  try { done.value = await api.post(`/api/public/${code}/attend`, { device: device(), lang: lang.value }) }
  catch (e) { error.value = e.message } finally { sending.value = false }
}
</script>

<template>
  <main class="page has-cta">
    <header class="top" style="padding-left: 20px">
      <div class="title left" style="padding-left: 0">{{ data?.name || '현장' }}</div>
    </header>
    <div v-if="error" class="empty"><span class="ms">error</span>{{ error }}</div>
    <template v-else-if="data">
      <div v-if="langs.length > 1" class="pad" style="padding-top: 4px"><div class="seg" role="radiogroup" :aria-label="t.lang">
        <button v-for="[k, l] in langs" :key="k" type="button" :class="{ on: lang === k }" @click="setLang(k)">{{ l }}</button>
      </div></div>
      <section class="head">
        <div class="eyebrow">{{ dayLabel(data.date) }}</div>
        <h1>{{ t.title }} {{ items.length ? t.n(items.length) : '' }}</h1>
        <p v-if="lang !== 'ko' && items.length"><AiTag :label="t.ai" /></p>
      </section>
      <div v-if="!items.length" class="empty">{{ t.none }}</div>
      <div v-for="x in items" :key="x.no" class="row plain" style="align-items: flex-start; padding-top: 14px; padding-bottom: 14px">
        <Haz :type="x.type" />
        <span class="main"><span class="s" style="margin: 0 0 4px; font-size: 14px">{{ x.content }}</span><span class="t" style="font-weight: 700; font-size: 17px">{{ x.todo }}</span></span>
      </div>
      <template v-if="note">
        <div class="band"></div>
        <div class="sec-head"><h2 style="font-size: 16px">{{ t.note }}</h2></div>
        <p class="pad" style="margin: 0; font-size: 16px; line-height: 1.6">{{ note }}</p>
      </template>
      <div class="band"></div>
      <router-link :to="`/w/${code}/report`" class="row"><span class="ms lead-icon">campaign</span><span class="main"><span class="t">{{ t.report }}</span><span class="s">{{ t.anon }}</span></span><span class="ms chev">chevron_right</span></router-link>
    </template>
    <div v-else class="empty"><span class="spin" style="margin: 0 auto"></span></div>

    <div v-if="data && items.length" class="cta"><div class="in">
      <div v-if="done" class="btn" style="background: var(--done)"><span class="ms">check_circle</span>{{ t.done(done.order) }}</div>
      <button v-else type="button" class="btn" :disabled="sending" @click="confirm">{{ t.ok }}</button>
      <div class="hint">{{ t.anon }}</div>
    </div></div>
  </main>
</template>
