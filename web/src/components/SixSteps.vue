<script setup>
// 원래 앱 홈의 "이렇게 진행돼요" 6단계 (글은 그대로, 모양만 새로)
import { STEPS } from '../steps.js'
defineProps({ current: { type: Number, default: 0 }, grid: Boolean })
</script>
<template>
  <ol class="six" :class="{ grid }" aria-label="이렇게 진행돼요">
    <li v-for="s in STEPS" :key="s.n" :class="{ done: current && s.n < current, cur: s.n === current }">
      <router-link :to="s.to" class="six-item">
        <span class="no num" aria-hidden="true"><span v-if="current && s.n < current" class="ms">check</span><template v-else>{{ s.n }}</template></span>
        <span class="txt"><span class="nm">{{ s.n }}. {{ s.name }}</span><span class="ds">{{ s.desc }}</span></span>
      </router-link>
    </li>
  </ol>
</template>
<style scoped>
.six { list-style: none; margin: 0; padding: 0; }
.six-item { display: flex; gap: 14px; padding: 14px 20px; text-decoration: none; color: var(--text); position: relative; }
.six li + li .six-item::before { content: ''; position: absolute; left: 33px; top: -14px; height: 28px; width: 2px; background: var(--line); }
.no { flex: none; width: 28px; height: 28px; border-radius: 50%; background: var(--fill); color: var(--text-2); font-size: 14px; font-weight: 700; display: flex; align-items: center; justify-content: center; position: relative; z-index: 1; }
.no .ms { font-size: 18px; font-weight: 700; }
.txt { flex: 1; min-width: 0; }
.nm { display: block; font-size: 16px; font-weight: 700; line-height: 1.4; }
.ds { display: block; font-size: 14px; color: var(--text-3); line-height: 1.55; margin-top: 2px; }
.done .no { background: var(--blue-soft); color: var(--blue); }
.done .nm { color: var(--text-2); }
.cur .no { background: var(--blue); color: #fff; }
.cur .nm { color: var(--blue); }
.six-item:active { background: #FAFBFC; }
/* 컴퓨터: 3칸 × 2줄 */
.six.grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0; }
.six.grid li { border-top: 1px solid #F2F4F6; }
.six.grid li:nth-child(-n+3) { border-top: 0; }
.six.grid li:not(:nth-child(3n)) { border-right: 1px solid #F2F4F6; }
.six.grid .six-item { padding: 18px 24px 20px; height: 100%; box-sizing: border-box; }
.six.grid li + li .six-item::before { display: none; }
.six.grid .six-item:hover { background: #FAFBFC; }
</style>
