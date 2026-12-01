<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import Risk from '../../components/Risk.vue'
import Seg from '../../components/Seg.vue'
import Thumb from '../../components/Thumb.vue'
import { state } from '../../state.js'
import { dueText, isOverdue, todayISO, dayLabel, hazard } from '../../hazard.js'

const router = useRouter()
const tab = ref('todo')
const owner = ref('')
const last = computed(() => state.records[0])
const owners = computed(() => [...new Set(state.actions.map((a) => a.owner).filter(Boolean))])
const mine = (a) => !owner.value || a.owner === owner.value
const todo = computed(() => state.actions.filter((a) => a.status !== 'done' && mine(a)))
const done = computed(() => state.actions.filter((a) => a.status === 'done' && mine(a)).sort((a, b) => (b.doneAt || '').localeCompare(a.doneAt || '')))
const groups = computed(() => {
  const t = todayISO()
  const week = todayISO(7)
  const by = (f) => todo.value.filter(f).sort((a, b) => (a.due || '9').localeCompare(b.due || '9'))
  return [
    { label: '기한 지남', rows: by((a) => a.due && a.due < t), warn: true },
    { label: '오늘', rows: by((a) => a.due === t) },
    { label: '이번 주', rows: by((a) => a.due > t && a.due <= week) },
    { label: '나중에', rows: by((a) => !a.due || a.due > week) },
  ].filter((g) => g.rows.length)
})
</script>

<template>
  <main class="page">
    <header class="dpage-head">
      <div>
        <h1>조치</h1>
        <div class="date" style="margin-top: 4px">{{ last ? `${dayLabel(last.date, false)} ${last.kind}평가에서 정한 개선 ${state.actions.filter((a) => a.recordId === last.id).length}개` : '평가를 마치면 높음·중간 위험의 대책이 여기에 쌓여요' }}</div>
      </div>
      <div class="acts"><router-link to="/notify" class="dbtn"><span class="ms">notifications</span>알림 설정</router-link></div>
    </header>

    <div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px">
      <div style="width: 320px"><Seg v-model="tab" :options="[{ value: 'todo', label: `해야 할 일 ${todo.length}` }, { value: 'done', label: `고친 것 ${done.length}` }]" label="조치 보기" /></div>
      <div v-if="owners.length" class="chips" role="group" aria-label="담당">
        <button type="button" :class="{ on: !owner }" @click="owner = ''">전체</button>
        <button v-for="o in owners" :key="o" type="button" :class="{ on: owner === o }" @click="owner = o">{{ o }}</button>
      </div>
    </div>

    <section class="dcard">
      <div v-if="tab === 'todo'" class="dtable-wrap">
        <table v-if="todo.length" class="dtable" style="min-width: 720px">
          <thead><tr><th scope="col">조치</th><th scope="col">위험성</th><th scope="col">담당</th><th scope="col">기한</th><th scope="col">고치기 전까지</th><th scope="col" class="r"><span class="sr">할 일</span></th></tr></thead>
          <tbody>
            <template v-for="g in groups" :key="g.label">
              <tr class="grp"><td colspan="6" :style="g.warn ? 'color: var(--high)' : ''">{{ g.label }} <span class="num">{{ g.rows.length }}</span></td></tr>
              <tr v-for="a in g.rows" :key="a.id" class="clk" @click="router.push(`/actions/${a.id}`)">
                <td><div class="haz-cell"><span class="ms" aria-hidden="true">{{ hazard(a.type)[0] }}</span><span><span style="font-weight: 500">{{ a.measure || a.content }}</span><span class="sub">{{ a.type }} · {{ a.content }}</span></span></div></td>
                <td><Risk :value="a.risk" /></td>
                <td style="color: var(--text-2)">{{ a.owner || '미정' }}</td>
                <td class="nowrap" :style="isOverdue(a.due) ? 'color: var(--high); font-weight: 500' : ''">{{ a.due ? `${dayLabel(a.due, false)} · ${dueText(a.due)}` : '미정' }}</td>
                <td style="color: var(--text-2); max-width: 200px">{{ a.interim || '-' }}</td>
                <td class="r"><router-link :to="`/actions/${a.id}`" class="dbtn sm" :class="{ primary: isOverdue(a.due) }" @click.stop>완료 사진 올리기</router-link></td>
              </tr>
            </template>
          </tbody>
        </table>
        <div v-else class="empty">해야 할 조치가 없어요.</div>
      </div>
      <div v-else class="dtable-wrap">
        <table v-if="done.length" class="dtable" style="min-width: 720px">
          <thead><tr><th scope="col">조치</th><th scope="col">고치기 전 · 고친 뒤</th><th scope="col">위험성</th><th scope="col">담당</th><th scope="col">고친 날</th></tr></thead>
          <tbody>
            <tr v-for="a in done" :key="a.id" class="clk" @click="router.push(`/actions/${a.id}`)">
              <td><div class="haz-cell"><span class="ms" aria-hidden="true">{{ hazard(a.type)[0] }}</span><span><span style="font-weight: 500">{{ a.measure }}</span><span class="sub">{{ a.type }}</span></span></div></td>
              <td><span style="display: flex; gap: 4px"><span class="photo" style="width: 48px; height: 48px; border-radius: 8px"><Thumb :id="a.beforePhotoId" /></span><span class="photo" style="width: 48px; height: 48px; border-radius: 8px"><Thumb :id="a.afterPhotoId" /></span></span></td>
              <td class="nowrap"><Risk :value="a.risk" nodot /> → <Risk :value="a.riskAfter || '하'" nodot /></td>
              <td style="color: var(--text-2)">{{ a.owner || '-' }}</td>
              <td class="nowrap">{{ dayLabel(a.doneAt, false) }}</td>
            </tr>
          </tbody>
        </table>
        <div v-else class="empty">아직 고친 것이 없어요. 고친 뒤 사진을 올리면 여기에 남아요.</div>
      </div>
    </section>
  </main>
</template>
