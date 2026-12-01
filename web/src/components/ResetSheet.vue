<script setup>
// 처음부터 다시: 모두 지우기(기본) / 하던 평가만 지우기
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import Sheet from './Sheet.vue'
import { state, resetAssessment, wipeAll, toast } from '../state.js'
const emit = defineEmits(['close'])
const router = useRouter()
const inProgress = computed(() => !!(state.site || state.checklist || state.riskOriginal))
const kept = computed(() => [
  state.records.length && `평가 기록 ${state.records.length}개`,
  state.actions.length && `조치 ${state.actions.length}개`,
  Object.keys(state.tbm).length && `TBM 일지 ${Object.keys(state.tbm).length}개`,
].filter(Boolean).join(', '))
function all() {
  wipeAll()
  toast('이 기기의 기록을 모두 지웠어요. 처음 상태예요')
  emit('close')
  router.push('/')
}
function onlyAssessment() {
  resetAssessment({ kind: state.records.length ? '수시' : '최초', keepSite: false })
  toast('하던 평가만 지웠어요')
  emit('close')
  router.push('/')
}
</script>
<template>
  <Sheet title="처음부터 다시 할까요?" @close="emit('close')">
    <p>평가를 마치면 그 결과로 평가 기록, 조치 목록, TBM 일지가 만들어져요. 그래서 둘 중에 골라 주세요. 지운 것은 되돌릴 수 없어요.</p>
    <div style="display: flex; flex-direction: column; gap: 8px; padding: 4px 20px 0">
      <button type="button" class="btn danger sm" style="height: auto; min-height: 56px; flex-direction: column; gap: 2px; padding: 10px 16px" @click="all">
        <span style="font-weight: 700">모두 지우기 (처음 상태로)</span>
        <span style="font-size: 12px; font-weight: 400; color: var(--text-3)">하던 평가{{ kept ? `와 ${kept}` : '' }}, 사진까지 이 기기에서 전부</span>
      </button>
      <button v-if="inProgress" type="button" class="btn line sm" style="height: auto; min-height: 56px; flex-direction: column; gap: 2px; padding: 10px 16px" @click="onlyAssessment">
        <span>하던 평가만 지우기</span>
        <span style="font-size: 12px; color: var(--text-3)">{{ kept ? `${kept}은 남겨요` : '사업장 정보·청취·체크리스트·점검·판정을 지워요' }}</span>
      </button>
      <button type="button" class="btn text" style="width: 100%" @click="emit('close')">취소</button>
    </div>
    <p class="cap" style="margin-top: 12px">현장 코드로 서버에 올린 근로자 제보·TBM은 지워지지 않아요. 이 기기만 처음 상태가 돼요.</p>
  </Sheet>
</template>
