import { createRouter, createWebHistory } from 'vue-router'
import { state, stage } from './state.js'

const v = (name) => () => import(`./views/${name}.vue`)

export const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: (to, from, saved) => saved || { top: 0 },
  routes: [
    { path: '/', component: v('Home'), meta: { wide: true } },
    // 평가 (기존 1~6단계)
    { path: '/assess', redirect: () => stage.value.to },
    { path: '/assess/site', component: v('Work') },
    { path: '/assess/interview', component: v('Interview') },
    { path: '/assess/law', component: v('Laws') },
    { path: '/laws', component: v('Laws') },
    { path: '/assess/checklist', component: v('Checklist') },
    { path: '/assess/check', component: v('Check') },
    { path: '/assess/risk', component: v('Risk') },
    { path: '/assess/result', component: v('Result'), meta: { wide: true } },
    { path: '/assess/result/:no', component: v('Detail') },
    { path: '/assess/report', component: v('Report') },
    { path: '/assess/done', component: v('Done') },
    // 보고서 다음
    { path: '/actions', component: v('Actions'), meta: { wide: true } },
    { path: '/actions/:id', component: v('Fix') },
    { path: '/notify', component: v('Notify') },
    { path: '/tbm', component: v('Tbm') },
    { path: '/inbox', component: v('Inbox') },
    { path: '/records', component: v('Records'), meta: { wide: true } },
    { path: '/records/:id', component: v('Record') },
    { path: '/reassess', component: v('Reassess') },
    { path: '/regular', component: v('Regular') },
    { path: '/rule', component: v('Rule') },
    { path: '/share', component: v('Share') },
    { path: '/print/qr', component: v('PrintQR') },
    // 근로자 (QR, 로그인 없음)
    { path: '/w/:code', component: v('WorkerView') },
    { path: '/w/:code/report', component: v('WorkerReport') },
    // 다른 기기에서 관리 주소로 열기
    { path: '/join/:code/:token', component: v('Join') },
    { path: '/:rest(.*)*', redirect: '/' },
  ],
})
