<script setup>
import { useRouter } from 'vue-router'
import { isDesk } from '../desk.js'
const props = defineProps({ title: String, back: { type: [Boolean, String], default: true }, step: Object, left: Boolean })
const router = useRouter()
const STEPS = ['작업', '현장 점검', '판정', '보고서']
function goBack() {
  if (typeof props.back === 'string') router.push(props.back)
  else if (window.history.state?.back) router.back()
  else router.push('/')
}
</script>
<template>
  <header class="top">
    <button v-if="back" class="icon-btn" type="button" aria-label="뒤로" @click="goBack"><span class="ms">arrow_back_ios_new</span></button>
    <div class="title" :class="{ left: left || !back }"><slot name="title">{{ isDesk && step ? `평가 › ${step.kind}` : title }}</slot></div>
    <ol v-if="isDesk && step" class="dsteps" aria-label="진행 단계">
      <template v-for="(s, i) in STEPS" :key="s">
        <li v-if="i" class="sep" aria-hidden="true"></li>
        <li :class="{ done: i + 1 < step.n, cur: i + 1 === step.n }" :aria-current="i + 1 === step.n ? 'step' : undefined">
          <span v-if="i + 1 < step.n" class="ms" aria-hidden="true">check</span>{{ i + 1 >= step.n ? `${i + 1} ` : '' }}{{ s }}
        </li>
      </template>
    </ol>
    <slot name="right" />
  </header>
  <div v-if="step" class="stepbar">
    <div class="row"><span class="kind">{{ step.kind }}</span><span class="num">{{ step.n }}/{{ step.total || 4 }}</span></div>
    <div class="line"><span :style="{ width: (step.n / (step.total || 4)) * 100 + '%' }"></span></div>
  </div>
</template>
