<script setup>
import { useRouter } from 'vue-router'
const props = defineProps({ title: String, back: { type: [Boolean, String], default: true }, step: Object, left: Boolean })
const router = useRouter()
function goBack() {
  if (typeof props.back === 'string') router.push(props.back)
  else if (window.history.state?.back) router.back()
  else router.push('/')
}
</script>
<template>
  <header class="top">
    <button v-if="back" class="icon-btn" type="button" aria-label="뒤로" @click="goBack"><span class="ms">arrow_back_ios_new</span></button>
    <div class="title" :class="{ left: left || !back }"><slot name="title">{{ title }}</slot></div>
    <slot name="right" />
  </header>
  <div v-if="step" class="stepbar">
    <div class="row"><span class="kind">{{ step.kind }}</span><span class="num">{{ step.n }}/{{ step.total || 4 }}</span></div>
    <div class="line"><span :style="{ width: (step.n / (step.total || 4)) * 100 + '%' }"></span></div>
  </div>
</template>
