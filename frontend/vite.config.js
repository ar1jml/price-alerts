import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],

  test: {
    environment: 'jsdom',
  },

  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/vue-echarts')) {
            return 'chart-wrapper'
          }
          if (id.includes('node_modules/zrender')) {
            return 'chart-renderer-core'
          }
          if (id.includes('node_modules/echarts/core')) {
            return 'echarts-core'
          }
          if (id.includes('node_modules/echarts/charts')) {
            return 'echarts-charts'
          }
          if (id.includes('node_modules/echarts/components')) {
            return 'echarts-components'
          }
          if (id.includes('node_modules/echarts/renderers')) {
            return 'echarts-renderers'
          }
          if (id.includes('node_modules/echarts')) {
            return 'echarts-vendor'
          }
          if (id.includes('node_modules/@fortawesome')) {
            return 'icons'
          }
          if (id.includes('node_modules/vue')) {
            return 'vue'
          }
        },
      },
    },
  },
})