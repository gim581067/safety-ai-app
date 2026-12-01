<script setup>
import { computed } from 'vue'
import { hazard } from '../hazard.js'
const props = defineProps({ type: String })
const h = computed(() => hazard(props.type))
</script>
<template>
  <span class="haz" :title="type"><span class="ms" aria-hidden="true">{{ h[0] }}</span><span class="l">{{ h[1] }}</span></span>
</template>
