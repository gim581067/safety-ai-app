<script setup>
defineProps({ label: { type: String, default: 'AI 제안' } })
</script>
<template><span class="ai"><span class="ms" aria-hidden="true">auto_awesome</span>{{ label }}</span></template>
