<script setup>
import { onMounted, ref } from 'vue'
import QRCode from 'qrcode'
import TopBar from '../components/TopBar.vue'
import { state, ensureSite, toast } from '../state.js'

const qr = ref('')
const which = ref('report')
async function draw() {
  try {
    await ensureSite()
    const url = `${location.origin}/w/${state.siteCode}${which.value === 'report' ? '/report' : ''}`
    qr.value = await QRCode.toDataURL(url, { margin: 1, width: 640, errorCorrectionLevel: 'M' })
  } catch (e) { toast(e.message) }
}
onMounted(draw)
function printPage() { window.print() }
</script>

<template>
  <main class="page">
    <TopBar title="QR 포스터" back="/inbox">
      <template #right><button type="button" class="icon-btn" aria-label="인쇄" @click="printPage"><span class="ms">print</span></button></template>
    </TopBar>
    <div class="pad no-print" style="padding-bottom: 12px">
      <div class="seg"><button type="button" :class="{ on: which === 'report' }" @click="which = 'report'; draw()">제보용</button><button type="button" :class="{ on: which === 'tbm' }" @click="which = 'tbm'; draw()">작업 전 확인용</button></div>
      <button type="button" class="btn sm" style="margin-top: 12px" @click="printPage"><span class="ms">print</span>인쇄·PDF로 저장 (A4)</button>
    </div>
    <article class="poster">
      <div class="tag">{{ which === 'report' ? '안전 제보' : '작업 전 확인' }}</div>
      <h1 v-if="which === 'report'">위험한 곳을<br>봤나요?</h1>
      <h1 v-else>오늘 조심할 것을<br>확인해 주세요</h1>
      <p class="lead">{{ which === 'report' ? '사진 한 장으로 알려 주세요' : '찍고, 읽고, 확인했어요를 눌러요' }}</p>
      <img v-if="qr" :src="qr" alt="현장 QR 코드" class="qr">
      <ol class="steps">
        <li><b>1</b>카메라로 비추기</li>
        <li><b>2</b>{{ which === 'report' ? '사진 찍기' : '오늘 위험 읽기' }}</li>
        <li><b>3</b>{{ which === 'report' ? '보내기' : '확인했어요' }}</li>
      </ol>
      <p class="anon">이름은 받지 않아요</p>
      <p class="multi" v-if="which === 'report'">Thấy chỗ nguy hiểm? Quét mã QR và gửi một tấm ảnh.<br>Saw something unsafe? Scan and send one photo.</p>
      <p class="multi" v-else>Quét mã để xem điều cần chú ý hôm nay.<br>Scan to see today's safety points.</p>
      <div class="foot-line"><span>{{ state.siteName || '우리 사업장' }}</span><span>위험성평가 도우미 · {{ state.siteCode }}</span></div>
    </article>
  </main>
</template>

<style scoped>
.poster { margin: 0 20px 24px; border: 1px solid var(--line); border-radius: 16px; padding: 36px 28px 24px; text-align: center; }
.tag { display: inline-block; font-size: 15px; font-weight: 700; color: var(--blue); margin-bottom: 12px; }
.poster h1 { font-size: 34px; line-height: 1.3; margin: 0; letter-spacing: -0.03em; }
.lead { font-size: 18px; color: var(--text-2); margin: 12px 0 20px; }
.qr { width: 62%; max-width: 280px; aspect-ratio: 1; display: block; margin: 0 auto; }
.steps { list-style: none; padding: 0; margin: 24px 0 8px; display: flex; justify-content: center; gap: 20px; font-size: 15px; }
.steps li { display: flex; align-items: center; gap: 6px; }
.steps b { width: 24px; height: 24px; border-radius: 50%; background: var(--blue); color: #fff; font-size: 13px; display: inline-flex; align-items: center; justify-content: center; }
.anon { font-size: 15px; font-weight: 700; margin: 12px 0; }
.multi { font-size: 14px; color: var(--text-2); line-height: 1.7; margin: 0 0 20px; }
.foot-line { display: flex; justify-content: space-between; font-size: 12px; color: var(--text-3); border-top: 1px solid var(--line); padding-top: 12px; }
@media print { .poster { border: 0; margin: 0; padding: 20mm 10mm; } .poster h1 { font-size: 44pt; } .lead { font-size: 18pt; } .qr { width: 90mm; max-width: none; } @page { size: A4; margin: 10mm; } }
</style>
