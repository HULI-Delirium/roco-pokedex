import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import portraits from './public/portraits/manifest.json'

export default defineConfig({
  plugins: [vue()],
  // 启动和构建时读取头像清单，避免每个页面先等清单请求。
  define: { __PORTRAIT_SLUGS__: JSON.stringify(portraits.slugs) },
  // Windows 上 .js 可能被识别为 text/plain，使用模块扩展名供静态服务正确识别。
  build: {
    rollupOptions: {
      output: {
        entryFileNames: 'assets/[name]-[hash].mjs',
        chunkFileNames: 'assets/[name]-[hash].mjs',
      },
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      '/health': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
})
