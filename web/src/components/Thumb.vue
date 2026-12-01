<script setup>
import { ref, watchEffect } from 'vue'
import { photoStore } from '../photos.js'
import { api } from '../api.js'
const props = defineProps({ id: String, code: String, remote: Boolean })
const src = ref('')
watchEffect(async () => {
  src.value = ''
  if (!props.id) return
  if (props.remote && props.code) {
    try { src.value = (await api.get(`/api/photos/${props.code}/${props.id}`)).data } catch { src.value = '' }
  } else {
    src.value = (await photoStore.get(props.id)) || ''
  }
})
</script>
<template>
  <img v-if="src" :src="src" alt="" loading="lazy">
  <span v-else class="ms" aria-hidden="true" style="font-size:28px;color:#B0B8C1">image</span>
</template>
