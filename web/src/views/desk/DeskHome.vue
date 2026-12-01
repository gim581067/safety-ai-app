<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import Risk from '../../components/Risk.vue'
import { state, ui, stage, pullShared, toast } from '../../state.js'
import { loadExample } from '../../flow.js'
import { dueText, isOverdue, todayISO, dayLabel, timeAgo, hazard } from '../../hazard.js'
import SixSteps from '../../components/SixSteps.vue'
import ResetSheet from '../../components/ResetSheet.vue'
import { HOME, TOTAL } from '../../steps.js'

const router = useRouter()
const busy = ref(false)
const askReset = ref(false)
onMounted(() => { pullShared().catch(() => {}) })

const started = computed(() => !!(state.site || state.checklist || state.riskOriginal))
const firstTime = computed(() => !started.value && !state.records.length)
const todo = computed(() => state.actions.filter((a) => a.status !== 'done').sort((a, b) => (a.due || '9').localeCompare(b.due || '9')))
const done = computed(() => state.actions.filter((a) => a.status === 'done').sort((a, b) => (b.doneAt || '').localeCompare(a.doneAt || '')))
const overdue = computed(() => todo.value.filter((a) => isOverdue(a.due)).length)
const fresh = computed(() => ui.reports.filter((r) => r.status === '새것').slice().reverse())
const tbm = computed(() => state.tbm[todayISO()])
const last = computed(() => state.records[0])
const headline = computed(() => {
  if (firstTime.value) return HOME.title
  if (overdue.value) return `기한이 지난 조치가 ${overdue.value}개 있어요`
  if (todo.value.length) return `고칠 것 ${todo.value.length}개가 남았어요`
  if (started.value) return `${state.assess.kind}평가를 하고 있어요`
  return '지금은 할 일을 다 했어요'
})
const tasks = computed(() => (state.site?.주요작업 || []).join(', '))
async function example() {
  busy.value = true
  try { await loadExample(); toast('가상의 제조업 사업장 예시를 넣었어요'); router.push('/assess/result') }
  catch (e) { toast(e.message) } finally { busy.value = false }
}
</script>

<template>
  <main class="page">
    <header class="dpage-head">
      <div>
        <div class="date">{{ dayLabel(todayISO()) }}</div>
        <h1>{{ headline }}</h1>
      </div>
      <div class="acts">
        <router-link to="/tbm" class="dbtn">TBM 일지 쓰기</router-link>
        <router-link :to="firstTime ? '/assess/site' : '/reassess'" class="dbtn primary"><span class="ms">add</span>{{ firstTime ? '평가 시작' : '새 평가' }}</router-link>
      </div>
    </header>

    <div class="dgrid">
      <div class="dcol-main">
        <section v-if="firstTime" class="dcard pad-in">
          <div style="font-size: 18px; font-weight: 700; line-height: 1.5">{{ HOME.sub }}</div>
          <p style="margin: 6px 0 0; font-size: 15px; line-height: 1.7; color: var(--text-2)">{{ HOME.body }}</p>
          <div style="display: flex; gap: 8px; margin-top: 16px">
            <router-link to="/assess/site" class="dbtn primary">시작하기</router-link>
            <button type="button" class="dbtn" :disabled="busy" @click="example">{{ busy ? '불러오는 중' : '예시로 둘러보기' }}</button>
          </div>
          </section>
        <section v-if="firstTime || started" class="dcard" aria-label="이렇게 진행돼요">
          <div class="dcard-head"><h2>이렇게 진행돼요</h2><span v-if="started" class="cap num">{{ stage.step }}/{{ TOTAL }}</span></div>
          <SixSteps grid :current="started ? stage.step : 0" />
        </section>
        <section v-if="firstTime" class="dcard pad-in" aria-label="알아두세요">
          <h2 style="margin: 0 0 8px; font-size: 17px">알아두세요</h2>
          <ul style="margin: 0; padding-left: 20px; font-size: 15px; color: var(--text-2); line-height: 1.8">
            <li v-for="(n, k) in HOME.notes" :key="k"><template v-if="n.length === 3">{{ n[0] }}<strong style="color: var(--text)">{{ n[1] }}</strong>{{ n[2] }}</template><template v-else>{{ n[0] }}</template></li>
          </ul>
          <p class="cap" style="margin: 12px 0 0">{{ HOME.source }}</p>
        </section>

        <section v-if="started" class="dcard pad-in" aria-label="진행 중인 평가" style="display: flex; flex-wrap: wrap; align-items: center; gap: 20px">
          <div style="flex: 1 1 260px; min-width: 0">
            <div style="font-size: 13px; font-weight: 700; color: var(--blue)">{{ state.assess.kind }}평가 하는 중{{ state.riskExample ? ' · 예시' : '' }}</div>
            <div style="font-size: 18px; font-weight: 700; margin-top: 4px">{{ tasks || '작업을 아직 고르지 않았어요' }}</div>
            <div class="cap" style="margin-top: 4px">{{ ui.savedAt ? `${timeAgo(ui.savedAt)} 저장 · ${stage.name}` : stage.name }}</div>
          </div>
          <div class="num" style="font-size: 14px; color: var(--text-2)">{{ stage.step }}/{{ TOTAL }} 단계{{ stage.total ? ` · 점검 ${stage.done}/${stage.total}` : '' }}</div>
          <span style="display: flex; gap: 8px"><button type="button" class="dbtn" @click="askReset = true">처음부터 다시</button><router-link :to="stage.to" class="dbtn soft">이어서 하기</router-link></span>
        </section>

        <section class="dcard" aria-label="해야 할 조치">
          <div class="dcard-head">
            <div><h2>해야 할 조치 <span class="num">{{ todo.length }}</span></h2><div class="sub">{{ last ? `${dayLabel(last.date, false)} ${last.kind}평가에서 정한 개선` : '평가를 마치면 높음·중간 위험의 대책이 여기에 쌓여요' }}</div></div>
            <router-link to="/actions">전체 보기</router-link>
          </div>
          <div v-if="todo.length" class="dtable-wrap">
            <table class="dtable">
              <thead><tr><th scope="col">조치</th><th scope="col">위험성</th><th scope="col">담당</th><th scope="col">기한</th><th scope="col" class="r"><span class="sr">할 일</span></th></tr></thead>
              <tbody>
                <tr v-for="a in todo.slice(0, 6)" :key="a.id" class="clk" @click="router.push(`/actions/${a.id}`)">
                  <td><span style="font-weight: 500">{{ a.measure || a.content }}</span><span class="sub">{{ hazard(a.type)[1] }}</span></td>
                  <td><Risk :value="a.risk" /></td>
                  <td class="nowrap" style="color: var(--text-2)">{{ a.owner || '미정' }}</td>
                  <td class="nowrap" :style="isOverdue(a.due) ? 'color: var(--high); font-weight: 500' : ''">{{ dueText(a.due) || '미정' }}</td>
                  <td class="r"><router-link :to="`/actions/${a.id}`" class="dbtn sm" @click.stop>완료 사진 올리기</router-link></td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="empty">해야 할 조치가 없어요.</div>
          <div v-if="done.length" class="dcard-foot">완료 {{ done.length }} · {{ done[0].measure }} ({{ dayLabel(done[0].doneAt, false) }}, 사진 확인)</div>
        </section>
      </div>

      <div v-if="!firstTime" class="dcol-side">
        <section class="dcard" aria-label="근로자 제보">
          <div class="dcard-head"><h2>새 근로자 제보 <span class="num">{{ fresh.length }}</span></h2><router-link to="/print/qr">QR 인쇄</router-link></div>
          <router-link v-for="r in fresh.slice(0, 3)" :key="r.id" to="/inbox" class="row">
            <span class="main"><span class="t" style="font-size: 15px">{{ r.textKo || r.text || `${r.type} 위험` }}</span><span class="s">{{ r.type }}{{ r.nearMiss ? ' · 다칠 뻔함' : '' }} · {{ timeAgo(r.at) }}</span></span>
          </router-link>
          <div v-if="!fresh.length" class="empty" style="padding: 8px 24px 20px; text-align: left">{{ state.siteCode ? '새 제보가 없어요.' : '현장 코드를 만들면 근로자가 QR로 제보할 수 있어요.' }}</div>
        </section>
        <section class="dcard" aria-label="오늘 TBM">
          <div class="dcard-head"><h2>오늘 TBM</h2><router-link to="/tbm">{{ tbm ? '보기' : '쓰기' }}</router-link></div>
          <p class="pad cap" style="margin: 0 0 18px; padding: 0 24px; font-size: 14px">{{ tbm ? `위험 ${tbm.items.length}가지 공유 · 참석 ${ui.attendance.filter((a) => a.date === todayISO()).length}명` : '아직 안 썼어요' }}</p>
        </section>
        <section class="dcard" aria-label="보고서·기록">
          <div class="dcard-head"><h2>보고서·기록</h2><router-link to="/records">전체</router-link></div>
          <p class="cap" style="margin: 0 0 18px; padding: 0 24px; font-size: 14px">{{ last ? `최근 ${dayLabel(last.date, false)} ${last.kind}평가 · ${last.keepUntil.slice(0, 4)}년 ${dayLabel(last.keepUntil, false)}까지 보관` : '마친 평가가 없어요' }}</p>
        </section>
      </div>
    </div>
    <ResetSheet v-if="askReset" @close="askReset = false" />
  </main>
</template>
