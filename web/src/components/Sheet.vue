<script setup>
defineProps({ title: String })
const emit = defineEmits(['close'])
</script>
<template>
  <Teleport to="body">
    <div class="scrim" @click.self="emit('close')">
      <div class="sheet" role="dialog" aria-modal="true" :aria-label="title">
        <div class="grab"></div>
        <h2 v-if="title">{{ title }}</h2>
        <slot />
      </div>
    </div>
  </Teleport>
</template>
