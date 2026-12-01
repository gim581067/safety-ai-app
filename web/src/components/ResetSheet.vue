<script setup>
// 처음부터 다시: 하던 평가만 지우기 / 이 기기의 기록 모두 지우기
import { ref } from 'vue'
import Sheet from './Sheet.vue'
import { state, resetAssessment, wipeAll, toast } from '../state.js'
const emit = defineEmits(['close'])
const all = ref(false)
function go() {
  if (all.value) {
    wipeAll()
    toast('이 기기의 기록을 모두 지웠어요')
  } else {
    resetAssessment({ kind: state.records.length ? '수시' : '최초', keepSite: false })
    toast('하던 평가를 지웠어요. 처음부터 시작해요')
  }
  emit('close')
}
</script>
<template>
  <Sheet title="처음부터 다시 할까요?" @close="emit('close')">
    <p>하던 평가(사업장 정보, 청취, 체크리스트, 점검, 판정)를 지우고 첫 화면으로 돌아가요. 되돌릴 수 없어요.</p>
    <button type="button" class="check" :class="{ on: all }" @click="all = !all">
      <span class="box"><span class="ms">check</span></span>
      <span class="t" style="font-size: 15px">마친 평가 기록·조치·TBM까지 이 기기에서 모두 지우기</span>
    </button>
    <div class="btns" style="padding-top: 12px">
      <button class="btn line sm" type="button" @click="emit('close')">취소</button>
      <button class="btn danger sm" type="button" @click="go">{{ all ? '모두 지우기' : '평가 지우기' }}</button>
    </div>
  </Sheet>
</template>
