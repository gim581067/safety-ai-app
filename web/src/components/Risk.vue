<script setup>
import { computed } from 'vue'
import { level } from '../hazard.js'
const props = defineProps({ value: String, nodot: Boolean })
const l = computed(() => level(props.value))
</script>
<template><span class="risk" :class="[l.cls, { nodot }]">{{ l.label }}</span></template>
