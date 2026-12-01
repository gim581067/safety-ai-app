<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { isDesk } from '../desk.js'
import { STEPS, TOTAL } from '../steps.js'
// step: { kind: '최초평가', n: 1~6 } → 원래 앱의 6단계 표시
const props = defineProps({ title: String, back: { type: [Boolean, String], default: true }, step: Object, left: Boolean })
const router = useRouter()
const cur = computed(() => (props.step ? STEPS[props.step.n - 1] : null))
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
    <slot name="right" />
  </header>
  <template v-if="step">
    <!-- 휴대폰: 지금 단계 이름 + n/6 + 진행선 -->
    <div class="stepbar">
      <div class="row"><span><span class="kind">{{ step.kind }}</span> · {{ cur.n }} {{ cur.name }}</span><span class="num">{{ cur.n }}/{{ TOTAL }}</span></div>
      <div class="line"><span :style="{ width: (cur.n / TOTAL) * 100 + '%' }"></span></div>
    </div>
    <!-- 컴퓨터: 6단계 전체 -->
    <ol class="dsteps6" aria-label="진행 단계">
      <li v-for="s in STEPS" :key="s.n" :class="{ done: s.n < cur.n, cur: s.n === cur.n }" :aria-current="s.n === cur.n ? 'step' : undefined">
        <router-link :to="s.to"><span class="no">{{ s.n < cur.n ? '' : s.n }}<span v-if="s.n < cur.n" class="ms" aria-hidden="true">check</span></span>{{ s.name }}</router-link>
      </li>
    </ol>
  </template>
</template>
