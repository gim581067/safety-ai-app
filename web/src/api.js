// 서버(api/index.py)를 부르는 함수 모음
const CLIENT_KEY = 'ra.client'

function clientId() {
  let id = localStorage.getItem(CLIENT_KEY)
  if (!id) {
    id = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random()).replace(/-/g, '')
    localStorage.setItem(CLIENT_KEY, id)
  }
  return id
}

export class ApiError extends Error {}

async function request(method, path, body, { token, raw } = {}) {
  const headers = { 'X-Client-Id': clientId() }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers['X-Site-Token'] = token
  let res
  try {
    res = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
  } catch {
    throw new ApiError('인터넷 연결을 확인해 주세요.')
  }
  if (!res.ok) {
    let message = '잠시 문제가 생겼어요. 다시 눌러 주세요.'
    try {
      const data = await res.json()
      message = data.message || (typeof data.detail === 'string' ? data.detail : message)
    } catch { /* 글이 아닌 응답 */ }
    throw new ApiError(message)
  }
  return raw ? res.blob() : res.json()
}

export const api = {
  get: (path, opts) => request('GET', path, undefined, opts),
  post: (path, body, opts) => request('POST', path, body, opts),
  put: (path, body, opts) => request('PUT', path, body, opts),
  file: (path, body) => request('POST', path, body, { raw: true }),
}

export function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}
