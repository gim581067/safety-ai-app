// 넓은 화면(컴퓨터)인지: 1024px 이상이면 컴퓨터용 배치를 쓴다. 근로자 QR 화면은 늘 휴대폰 배치.
import { ref } from 'vue'

const query = typeof window !== 'undefined' ? window.matchMedia('(min-width: 1024px)') : null
export const isDesk = ref(!!query?.matches)
query?.addEventListener('change', (e) => { isDesk.value = e.matches })
