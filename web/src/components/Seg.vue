<script setup>
defineProps({ options: Array, modelValue: [String, Number], label: String })
const emit = defineEmits(['update:modelValue'])
</script>
<template>
  <div class="seg" role="radiogroup" :aria-label="label">
    <button v-for="o in options" :key="o.value ?? o" type="button" role="radio" :aria-checked="(o.value ?? o) === modelValue"
      :class="{ on: (o.value ?? o) === modelValue }" @click="emit('update:modelValue', o.value ?? o)">{{ o.label ?? o }}</button>
  </div>
</template>
