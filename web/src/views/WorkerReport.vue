<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api.js'
import { shrink, small } from '../photos.js'
import { rtr, REPORT_TYPES, REPORT_ICONS } from '../worker-i18n.js'
import { LANGS } from '../hazard.js'

const route = useRoute()
const code = String(route.params.code || '').toUpperCase()
const lang = ref(localStorage.getItem('ra.wlang') || 'ko')
const t = computed(() => rtr(lang.value))
const photo = ref('')
const kind = ref('')
const near = ref(null)
const text = ref('')
const sending = ref(false)
const sent = ref(false)
const error = ref('')
const input = ref(null)

async function onFile(e) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  try { photo.value = await small(await shrink(f)) } catch { error.value = '사진을 읽지 못했어요.' }
}
async function send() {
  sending.value = true
  error.value = ''
  try {
    await api.post(`/api/public/${code}/report`, { photo: photo.value, type: kind.value || '기타', nearMiss: !!near.value, text: text.value, lang: lang.value })
    sent.value = true
  } catch (e) { error.value = e.message } finally { sending.value = false }
}
function again() { photo.value = ''; kind.value = ''; near.value = null; text.value = ''; sent.value = false }
</script>

<template>
  <main class="page has-cta">
    <header class="top">
      <router-link :to="`/w/${code}`" class="icon-btn" aria-label="뒤로"><span class="ms">arrow_back_ios_new</span></router-link>
      <div class="title"></div>
    </header>
    <template v-if="!sent">
      <section class="head" style="padding-top: 4px"><h1>{{ t.title }}</h1></section>
      <div class="pad" style="margin-top: 8px">
        <button type="button" class="big-photo" style="margin: 0; width: 100%; border: 1px dashed var(--line-2); cursor: pointer; flex-direction: column; gap: 6px; font-size: 15px" @click="input.click()">
          <img v-if="photo" :src="photo" alt="">
          <template v-else><span class="ms" style="font-size: 36px">photo_camera</span>{{ t.photo }}</template>
        </button>
        <input ref="input" type="file" accept="image/*" capture="environment" hidden @change="onFile">
      </div>
      <div class="field"><span class="label">{{ t.kind }}</span>
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px">
          <button v-for="(k, i) in REPORT_TYPES" :key="k" type="button" :aria-pressed="kind === k" @click="kind = k"
            style="min-height: 72px; border-radius: 12px; border: 1px solid var(--line-2); background: #fff; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; font-size: 14px; cursor: pointer"
            :style="kind === k ? 'border-color: var(--blue); background: var(--blue-softer); color: var(--blue); font-weight: 700' : ''">
            <span class="ms" style="font-size: 24px">{{ REPORT_ICONS[i] }}</span>{{ t.types[i] }}
          </button>
        </div>
      </div>
      <div class="field"><span class="label">{{ t.near }}</span>
        <div class="seg"><button type="button" :class="{ on: near === true }" @click="near = true">{{ t.yes }}</button><button type="button" :class="{ on: near === false }" @click="near = false">{{ t.no }}</button></div>
      </div>
      <div class="field"><label for="tx">{{ t.text }}</label><input id="tx" v-model="text" class="input" maxlength="200"></div>
      <div class="field"><div class="chips"><button v-for="[k, l] in LANGS.slice(0, 4)" :key="k" type="button" :class="{ on: lang === k }" @click="lang = k">{{ l }}</button></div></div>
      <div v-if="error" class="notice"><span class="ms">error</span>{{ error }}</div>
    </template>
    <div v-else class="empty" style="padding-top: 96px"><span class="ms fill" style="color: var(--done); font-size: 48px">check_circle</span><strong style="font-size: 20px; color: var(--text)">{{ t.sent }}</strong></div>
    <div class="cta"><div class="in">
      <button v-if="!sent" type="button" class="btn" :disabled="sending || (!photo && !text && !kind)" @click="send"><span v-if="sending" class="spin"></span>{{ t.send }}</button>
      <button v-else type="button" class="btn line" @click="again">{{ t.again }}</button>
    </div></div>
  </main>
</template>
