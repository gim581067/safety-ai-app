<script setup>
import { computed, onMounted, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import DeskSide from './components/DeskSide.vue'
import { ui, loadMeta } from './state.js'
import { isDesk } from './desk.js'

const route = useRoute()
onMounted(() => loadMeta().catch(() => {}))
// 근로자 QR 화면과 기기 연결 화면은 컴퓨터에서도 휴대폰 배치
const desk = computed(() => isDesk.value && !route.path.startsWith('/w/') && !route.path.startsWith('/join'))
const wide = computed(() => !!route.meta.wide)
watchEffect(() => {
  document.body.classList.toggle('desk', desk.value)
  document.body.classList.toggle('desk-wide', desk.value && wide.value)
})
</script>
<template>
  <div v-if="desk" class="dshell">
    <DeskSide />
    <div class="dmain"><router-view /></div>
  </div>
  <div v-else class="shell">
    <router-view />
  </div>
  <div v-if="ui.toast" class="toast" role="status">{{ ui.toast }}</div>
</template>
