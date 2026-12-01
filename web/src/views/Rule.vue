<script setup>
import { computed, reactive } from 'vue'
import TopBar from '../components/TopBar.vue'
import { state, toast } from '../state.js'
import { todayISO , clone } from '../hazard.js'

const site = computed(() => state.site || state.records[0]?.site || {})
const r = reactive(clone(state.rule?.roles || { boss: '사업주', rater: '현장소장', doer: '작업반장, 안전담당' }))
const fmt = (iso) => (iso ? `${iso.slice(0, 4)}. ${Number(iso.slice(5, 7))}. ${Number(iso.slice(8, 10))}.` : '')
const small = computed(() => Number(site.value.근로자수 || 0) < 5)
function save() {
  const now = todayISO()
  state.rule = { roles: { ...r }, createdAt: state.rule?.createdAt || now, updatedAt: now }
  toast('실시규정을 저장했어요')
}
function print() { save(); window.print() }
</script>

<template>
  <main class="page">
    <TopBar title="실시규정" back="/records">
      <template #right><button type="button" class="icon-btn" aria-label="인쇄" @click="print"><span class="ms">print</span></button></template>
    </TopBar>
    <div class="no-print">
      <div v-if="small" class="notice gray"><span class="ms">info</span>상시근로자 5명 미만 사업장(건설공사는 1억원 미만)은 실시규정을 생략할 수 있어요 (지침 제19조).</div>
      <div class="sec-head"><h2>맡는 사람 (역할로)</h2></div>
      <div class="field"><label for="b">총괄 책임자</label><input id="b" v-model="r.boss" class="input" maxlength="30"></div>
      <div class="field"><label for="ra">평가 담당자</label><input id="ra" v-model="r.rater" class="input" maxlength="30"></div>
      <div class="field"><label for="d">조치 담당자</label><input id="d" v-model="r.doer" class="input" maxlength="40"></div>
      <div class="pad" style="display: flex; gap: 8px"><button type="button" class="btn line sm" @click="save">저장</button><button type="button" class="btn sm" @click="print">인쇄·PDF로 저장</button></div>
      <div class="band" style="margin-top: 20px"></div>
    </div>

    <article class="rule-doc">
      <div class="rule-sub">{{ state.siteName || '우리 사업장' }}</div>
      <h1>위험성평가 실시규정</h1>
      <p>이 규정은 산업안전보건법 제36조, 같은 법 시행규칙 제37조부터 제37조의4까지, 「사업장 위험성평가에 관한 지침」(고용노동부고시 제2026-73호)에 따라 이 사업장의 위험성평가 방법을 정한다.</p>
      <table class="rule-table"><tbody>
        <tr><th>사업장</th><td>{{ state.siteName || '-' }}</td><th>업종</th><td>{{ site.업종 || '-' }}</td></tr>
        <tr><th>상시근로자</th><td>{{ site.근로자수 || '-' }}명</td><th>제정</th><td>{{ fmt(state.rule?.createdAt || todayISO()) }}</td></tr>
      </tbody></table>
      <h2>1. 목적과 방법</h2>
      <p>근로자에게 노출되었거나 노출될 것으로 예상되는 유해·위험요인을 찾고, 위험성이 허용 가능한 수준인지 정하며, 허용할 수 없는 위험은 개선대책을 세워 이행한다.</p>
      <p>위험성은 고용노동부 위험성 수준 3단계 판단법으로 정한다. 안전조치 상태와 다쳤을 때의 정도를 확인하고, 판단표에 따라 높음(상)·중간(중)·낮음(하)으로 결정한다.</p>
      <p>위험성평가 도우미(AI 도구)는 위험요인 후보, 근거 조항, 대책 초안을 제안하는 데에만 쓴다. 위험성 결정과 개선대책은 평가 담당자가 현장에서 확인하여 정한다.</p>
      <h2>2. 평가 담당자와 책임자</h2>
      <table class="rule-table"><thead><tr><th>구분</th><th>맡는 사람</th><th>역할</th></tr></thead><tbody>
        <tr><td>총괄 책임자</td><td>{{ r.boss }}</td><td>평가 총괄, 결과 승인, 개선에 필요한 예산과 인력 지원</td></tr>
        <tr><td>평가 담당자</td><td>{{ r.rater }}</td><td>평가 실시, 위험성 결정, 개선대책 수립, 기록</td></tr>
        <tr><td>조치 담당자</td><td>{{ r.doer }}</td><td>맡은 개선대책 이행, 완료 사진 등록</td></tr>
        <tr><td>근로자</td><td>해당 작업 종사자</td><td>순회 점검 참여, 위험 제보, 결과 확인</td></tr>
      </tbody></table>
      <h2>3. 평가 시기</h2>
      <p><strong>최초평가</strong> 이 사업장에서 처음 작업을 시작하기 전까지 실시한다.</p>
      <p><strong>정기평가</strong> 최초평가를 한 다음 해부터 매년 1회 이상 실시한다.</p>
      <p><strong>수시평가</strong> 기존 평가에서 파악하지 못한 유해·위험요인이 생길 우려가 있거나 중대산업사고 또는 산업재해가 발생한 경우, 관련 작업을 시작하기 전까지 실시한다. 새 작업, 설비·원재료·작업 방법의 변경, 아차사고와 근로자 제보를 그 계기로 본다.</p>
      <p><strong>상시평가</strong> 최초평가 후 다음을 이행하는 방법으로 평가할 수 있으며, 이를 이행하면 정기평가를 실시한 것으로 본다. 가. 매월 1회 이상 해당 작업에 실제 종사하는 근로자가 참여하는 위험성평가 나. 매주 관리감독자 등이 가목의 결과를 논의·공유하고 이행 상황 점검 다. 매 작업일 작업 전 안전점검회의(TBM)로 위험요인과 대책 공유</p>
      <h2>4. 근로자와 근로자대표의 참여</h2>
      <p>유해·위험요인 파악, 위험성 결정, 개선대책 수립, 이행 후 확인의 각 단계에 해당 작업에 실제 종사하는 근로자를 참여시킨다. 근로자는 사업장 순회 점검 방법으로 참여시키고, 특별한 사정이 있으면 설문조사, 면담 등으로 참여시킨다.</p>
      <p>근로자대표가 요구하면 위험성평가에 참여시키며, 참여 일정·범위·방법을 근로자대표와 협의한다. 근로자는 현장에 게시한 QR 코드로 언제든 위험을 제보할 수 있고, 제보자의 이름은 받지 않는다.</p>
      <h2>5. 근로자에 대한 공유</h2>
      <p>평가를 실시하기 전에 평가 일정을 알리고, 평가를 마친 뒤 파악한 유해·위험요인, 위험성 결정 결과, 개선대책 수립 내용과 이행 결과를 알린다. 알리는 방법은 작업 전 안전점검회의, 사업장 게시, 카카오톡 등 전자적 방법으로 하며, 외국인 근로자에게는 모국어로 함께 알린다. 새로 채용하거나 작업 내용이 바뀐 근로자에게는 그 작업을 시작하기 전에 해당 평가 결과를 알린다.</p>
      <h2>6. 결과의 기록과 보존</h2>
      <p>평가 결과에는 실시 시기와 담당자, 참여한 근로자와 근로자대표, 5의 공유 사항을 기록한다. 기록은 전자문서로 보존하며, 개선대책 수립을 마친 다음 날부터 3년 이상 보존한다. AI 도구가 제안한 내용을 그대로 쓰거나 고친 내역도 함께 기록한다.</p>
      <div class="rule-sign"><span>확정</span><span>{{ r.boss }} (서명)</span><span>&nbsp;&nbsp;&nbsp;&nbsp;년 &nbsp;&nbsp;&nbsp;월 &nbsp;&nbsp;&nbsp;일</span></div>
      <p class="rule-note">이 초안은 위험성평가 도우미가 사업장 정보로 만들었으며, 사업주가 확인한 뒤 확정한다. 법령은 바뀔 수 있으니 확정 전 원문을 확인한다.</p>
    </article>
  </main>
</template>

<style scoped>
.rule-doc { padding: 8px 20px 32px; font-size: 14px; line-height: 1.75; color: #191F28; }
.rule-doc h1 { font-size: 22px; margin: 4px 0 12px; }
.rule-doc h2 { font-size: 16px; margin: 20px 0 6px; }
.rule-doc p { margin: 0 0 8px; }
.rule-sub { font-size: 13px; color: var(--text-3); }
.rule-table { width: 100%; border-collapse: collapse; margin: 8px 0; font-size: 13px; }
.rule-table th, .rule-table td { border: 1px solid var(--line); padding: 6px 8px; text-align: left; vertical-align: top; }
.rule-table th { background: var(--fill); font-weight: 500; white-space: nowrap; }
.rule-sign { display: flex; justify-content: space-between; gap: 12px; margin-top: 28px; padding-top: 12px; border-top: 1px solid var(--line); }
.rule-note { margin-top: 16px !important; font-size: 12px; color: var(--text-3); }
@media print { .rule-doc { padding: 0; font-size: 11pt; } @page { size: A4; margin: 18mm; } }
</style>
