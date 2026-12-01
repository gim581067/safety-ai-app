<script setup>
import { computed, onMounted, ref } from 'vue'
import TopBar from '../components/TopBar.vue'
import Sheet from '../components/Sheet.vue'
import { state, ui, loadMeta, ensureSite, wipeAll, toast } from '../state.js'
import { saveBlob } from '../api.js'
import { todayISO } from '../hazard.js'

const meta = ref(null)
const confirmWipe = ref(false)
const showLink = ref(false)
const fileInput = ref(null)
onMounted(async () => { meta.value = await loadMeta() })
const joinUrl = computed(() => (state.siteCode ? `${location.origin}/join/${state.siteCode}/${state.siteToken}` : ''))

async function make() { try { await ensureSite(); toast(`현장 코드 ${state.siteCode}를 만들었어요`) } catch (e) { toast(e.message) } }
async function copy(text, msg) { try { await navigator.clipboard.writeText(text); toast(msg) } catch { toast('복사하지 못했어요') } }
function backup() {
  const data = JSON.parse(JSON.stringify(state))
  saveBlob(new Blob([JSON.stringify(data, null, 1)], { type: 'application/json' }), `위험성평가_백업_${todayISO()}.json`)
}
async function restore(e) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  try {
    const data = JSON.parse(await f.text())
    if (!data || typeof data !== 'object' || !('records' in data)) throw new Error()
    Object.assign(state, data)
    toast('백업을 불러왔어요 (사진은 이 기기에 있던 것만 보여요)')
  } catch { toast('백업 파일을 읽지 못했어요') }
}
function wipe() { wipeAll(); confirmWipe.value = false; toast('이 기기의 기록을 모두 지웠어요') }
</script>

<template>
  <main class="page">
    <TopBar title="다른 기기에서 열기·백업" back="/records" />
    <section class="head"><h1>기록은 이 기기에 저장돼요</h1>
      <p>새로고침해도 사라지지 않아요. 현장 코드를 만들면 근로자 화면(TBM 확인·제보)과 다른 관리 기기에서도 같은 기록을 봐요.</p></section>
    <div v-if="meta && !meta.shared" class="notice"><span class="ms">cloud_off</span>공유 저장소가 아직 연결되지 않았어요. 현장 코드를 만들어도 서버가 다시 시작되면 근로자 제보가 사라질 수 있어요. (관리자: Vercel에서 Upstash Redis를 연결해 주세요)</div>

    <div class="sec-head"><h2>현장 코드</h2></div>
    <template v-if="state.siteCode">
      <div class="kv"><span class="k">코드</span><span class="v num" style="font-size: 20px; font-weight: 700; letter-spacing: 0.08em">{{ state.siteCode }}</span></div>
      <div class="kv"><span class="k">근로자 화면</span><span class="v"><router-link :to="`/w/${state.siteCode}`" class="link">열기</router-link></span></div>
      <div class="kv"><span class="k">동기화</span><span class="v">{{ ui.syncing ? '올리는 중' : ui.shareError || '최신' }}</span></div>
      <button type="button" class="row" @click="showLink = true"><span class="ms lead-icon">devices</span><span class="main"><span class="t">다른 관리 기기에서 열기</span><span class="s">관리 주소를 그 기기에서 열면 기록을 가져와요</span></span><span class="ms chev">chevron_right</span></button>
    </template>
    <div v-else class="pad"><button type="button" class="btn sm" @click="make">현장 코드 만들기</button></div>

    <div class="band"></div>
    <div class="sec-head"><h2>백업</h2></div>
    <button type="button" class="row" @click="backup"><span class="ms lead-icon">download</span><span class="main"><span class="t">백업 파일 받기</span><span class="s">평가·조치·TBM 기록 전부 (사진 제외)</span></span></button>
    <button type="button" class="row" @click="fileInput.click()"><span class="ms lead-icon">upload</span><span class="main"><span class="t">백업 파일 불러오기</span></span></button>
    <input ref="fileInput" type="file" accept="application/json,.json" hidden @change="restore">
    <div class="band"></div>
    <button type="button" class="row" style="color: var(--high)" @click="confirmWipe = true"><span class="ms lead-icon" style="color: var(--high)">delete</span><span class="main"><span class="t">이 기기의 기록 모두 지우기</span></span></button>

    <Sheet v-if="showLink" title="관리 주소" @close="showLink = false">
      <p>이 주소를 가진 사람은 이 현장 기록을 보고 고칠 수 있어요. 관리자끼리만 나눠 주세요.</p>
      <div class="field"><input class="input" :value="joinUrl" readonly aria-label="관리 주소" style="font-size: 13px"></div>
      <div class="btns"><button type="button" class="btn sm" @click="copy(joinUrl, '관리 주소를 복사했어요')">복사</button></div>
    </Sheet>
    <Sheet v-if="confirmWipe" title="이 기기의 기록을 모두 지울까요?" @close="confirmWipe = false">
      <p>평가·조치·TBM 기록이 이 기기에서 지워지고 되돌릴 수 없어요. 서버에 올린 현장 기록은 남아 있어서 관리 주소로 다시 가져올 수 있어요.</p>
      <div class="btns"><button class="btn line sm" type="button" @click="confirmWipe = false">취소</button><button class="btn danger sm" type="button" @click="wipe">지우기</button></div>
    </Sheet>
  </main>
</template>
