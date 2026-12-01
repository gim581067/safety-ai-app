<script setup>
import { onMounted } from 'vue'
import { ui, loadMeta } from './state.js'
onMounted(() => loadMeta().catch(() => {}))
</script>
<template>
  <div class="shell">
    <router-view />
  </div>
  <div v-if="ui.toast" class="toast" role="status">{{ ui.toast }}</div>
</template>
