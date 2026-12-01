<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { state, adoptSite, toast } from '../state.js'

const route = useRoute()
const router = useRouter()
const error = ref('')
const ask = ref(false)
async function go() {
  try {
    await adoptSite(String(route.params.code).toUpperCase(), String(route.params.token))
    toast('현장 기록을 가져왔어요')
    router.replace('/')
  } catch (e) { error.value = e.message }
}
onMounted(() => {
  if (state.siteCode && state.siteCode !== String(route.params.code).toUpperCase() && state.records.length) ask.value = true
  else go()
})
</script>

<template>
  <main class="page">
    <div class="empty" style="padding-top: 96px">
      <template v-if="error"><span class="ms">error</span>{{ error }}<br><router-link to="/" class="link">홈으로</router-link></template>
      <template v-else-if="ask">이 기기에 다른 현장 기록이 있어요.<br>가져오면 이 기기의 현장 기록이 바뀌어요.
        <div style="display: flex; gap: 8px; justify-content: center; margin-top: 16px"><router-link to="/" class="btn line sm" style="width: auto">취소</router-link><button type="button" class="btn sm" style="width: auto" @click="ask = false; go()">가져오기</button></div>
      </template>
      <template v-else><span class="spin" style="margin: 0 auto 12px"></span>현장 기록을 가져오는 중</template>
    </div>
  </main>
</template>
