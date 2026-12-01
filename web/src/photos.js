// 사진: 휴대폰 사진을 줄여서(긴 변 1280px JPEG) 브라우저 안(IndexedDB)에 보관한다.
// 사진 속 촬영 위치(GPS) 같은 정보는 다시 그리면서 빠진다. 서버에는 AI 평가·보고서를 만들 때만 보낸다.

const DB = 'ra-photos'
const STORE = 'photos'

function open() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB, 1)
    req.onupgradeneeded = () => req.result.createObjectStore(STORE)
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

async function tx(mode, fn) {
  const db = await open()
  return new Promise((resolve, reject) => {
    const t = db.transaction(STORE, mode)
    const result = fn(t.objectStore(STORE))
    t.oncomplete = () => { db.close(); resolve(result?.result ?? result) }
    t.onerror = () => reject(t.error)
  })
}

export const photoStore = {
  put: (id, data) => tx('readwrite', (s) => s.put(data, id)),
  get: async (id) => {
    const db = await open()
    return new Promise((resolve) => {
      const req = db.transaction(STORE).objectStore(STORE).get(id)
      req.onsuccess = () => { db.close(); resolve(req.result || null) }
      req.onerror = () => resolve(null)
    })
  },
  del: (id) => tx('readwrite', (s) => s.delete(id)),
}

export function newId() {
  return Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4)
}

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => { URL.revokeObjectURL(url); resolve(img) }
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('사진을 읽지 못했어요')) }
    img.src = url
  })
}

/** 파일 → data URL(JPEG). maxSide 긴 변, quality 품질 */
export async function shrink(fileOrDataUrl, maxSide = 1280, quality = 0.85) {
  let img
  if (typeof fileOrDataUrl === 'string') {
    img = await new Promise((resolve, reject) => {
      const i = new Image()
      i.onload = () => resolve(i)
      i.onerror = reject
      i.src = fileOrDataUrl
    })
  } else {
    img = await loadImage(fileOrDataUrl)
  }
  const scale = Math.min(1, maxSide / Math.max(img.naturalWidth, img.naturalHeight))
  const w = Math.round(img.naturalWidth * scale)
  const h = Math.round(img.naturalHeight * scale)
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, w, h)
  ctx.drawImage(img, 0, 0, w, h)
  return canvas.toDataURL('image/jpeg', quality)
}

/** 여러 사람이 보는 작은 사진 (서버 저장용, 약 100KB 이하) */
export function small(dataUrl) {
  return shrink(dataUrl, 720, 0.72)
}
