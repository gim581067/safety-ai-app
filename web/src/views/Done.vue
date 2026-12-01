<script setup>
import { computed } from 'vue'
import Cta from '../components/Cta.vue'
import Haz from '../components/Haz.vue'
import Risk from '../components/Risk.vue'
import { state } from '../state.js'
import { dayLabel, dueText } from '../hazard.js'

const record = computed(() => state.records[0])
const actions = computed(() => state.actions.filter((a) => a.recordId === record.value?.id))
const owners = computed(() => new Set(actions.value.map((a) => a.owner).filter(Boolean)).size)
const highs = computed(() => (record.value?.rows || []).filter((r) => r.판정 === '상').length)
const did = computed(() => [
  { icon: 'inventory_2', t: '기록 저장', s: `${record.value.keepUntil.slice(0, 4)}년 ${dayLabel(record.value.keepUntil, false)}까지 보관 (대책 수립 다음 날부터 3년)` },
  { icon: 'campaign', t: '근로자 결과 알림', s: '보낼 알림 목록에 넣었어요' },
  { icon: 'assignment_ind', t: '담당 조치 알림', s: actions.value.length ? `조치 ${actions.value.length}개 · 담당 ${owners.value}명` : '고칠 것이 없어요' },
  { icon: 'groups', t: '다음 TBM', s: highs.value ? `높음 ${highs.value}개가 자동으로 들어가요` : '오늘 작업의 위험이 자동으로 들어가요' },
])
</script>

<template>
  <main class="page has-cta">
    <div v-if="!record" class="empty" style="padding-top: 96px">마친 평가가 없어요.<br><router-link to="/" class="link">홈으로</router-link></div>
    <template v-else>
      <section class="head" style="padding-top: 56px">
        <span class="ms fill" style="font-size: 48px; color: var(--blue)">check_circle</span>
        <h1 style="margin-top: 12px">{{ record.kind }}평가를 마쳤어요</h1>
        <p>{{ dayLabel(record.date) }} · 위험요인 {{ record.rows.length }}개</p>
      </section>
      <div class="sec-head"><h2>앱이 한 일</h2></div>
      <div v-for="x in did" :key="x.t" class="row plain" style="min-height: 56px">
        <span class="ms lead-icon">{{ x.icon }}</span>
        <span class="main"><span class="t" style="font-size: 15px">{{ x.t }}</span><span class="s">{{ x.s }}</span></span>
        <span class="ms" style="color: var(--done); font-size: 20px">check</span>
      </div>
      <p class="pad cap" style="margin: 4px 0 0">카톡 자동 발송은 아직 없어요. 알림 목록에서 문구를 복사해 보내 주세요.</p>
      <template v-if="actions.length">
        <div class="band"></div>
        <div class="sec-head"><h2>이제 고칠 차례예요</h2><span class="cap num">{{ actions.length }}개</span></div>
        <router-link v-for="a in actions.slice(0, 5)" :key="a.id" :to="`/actions/${a.id}`" class="row">
          <Haz :type="a.type" />
          <span class="main"><span class="t" style="font-size: 15px">{{ a.measure }}</span><span class="s">{{ a.owner || '담당 미정' }} · {{ dueText(a.due) || '기한 미정' }}</span></span>
          <Risk :value="a.risk" />
        </router-link>
      </template>
    </template>
    <Cta v-if="record">
      <router-link :to="actions.length ? '/actions' : '/'" class="btn">{{ actions.length ? '조치 보러 가기' : '홈으로' }}</router-link>
      <router-link to="/notify" class="btn text" style="width: 100%">보낼 알림 보기</router-link>
    </Cta>
  </main>
</template>
