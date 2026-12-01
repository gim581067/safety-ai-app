import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 화면은 web/ 폴더, 서버(API)는 api/index.py (내 컴퓨터에서는 8000번에서 따로 실행)
export default defineConfig({
  root: 'web',
  plugins: [vue()],
  build: { outDir: '../dist', emptyOutDir: true },
  server: { port: 5173, proxy: { '/api': 'http://127.0.0.1:8000' } },
})
