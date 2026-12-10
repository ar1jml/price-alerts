<template>
  <VChart
    class="price-line-chart"
    :option="option"
    :init-options="initOptions"
    :autoresize="true"
    role="img"
    :aria-label="ariaLabel"
  />
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { graphic, use } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { AriaComponent, GridComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import VChart from 'vue-echarts'

use([LineChart, AriaComponent, GridComponent, TooltipComponent, SVGRenderer])

defineOptions({ name: 'PriceLineChart' })

const props = defineProps({
  points: {
    type: Array,
    required: true,
  },
  currency: {
    type: String,
    required: true,
  },
  ariaLabel: {
    type: String,
    required: true,
  },
})

const isDark = ref(document.documentElement.dataset.theme === 'dark')
const initOptions = { renderer: 'svg' }
let themeObserver

const option = computed(() => {
  const textColor = isDark.value ? '#9ca3af' : '#6b7280'
  const borderColor = isDark.value ? '#2c2d30' : '#e5e7eb'
  const valueColor = isDark.value ? '#f3f4f6' : '#111827'
  const accentColor = '#34c38f'

  return {
    animationDuration: 200,
    textStyle: {
      fontFamily: "system-ui, 'Segoe UI', sans-serif",
      color: valueColor,
    },
    aria: {
      enabled: true,
      description: props.ariaLabel,
    },
    grid: {
      top: 16,
      right: 20,
      bottom: 34,
      left: 20,
      containLabel: true,
    },
    tooltip: {
      trigger: 'axis',
      confine: true,
      backgroundColor: isDark.value ? '#1f2937' : '#ffffff',
      borderColor,
      borderRadius: 8,
      padding: [10, 14],
      textStyle: { color: valueColor },
      extraCssText: 'box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);',
      axisPointer: {
        type: 'line',
        lineStyle: { color: isDark.value ? '#4b4d52' : '#cbd5e1', width: 1 },
      },
      valueFormatter: value => `${props.currency} ${Number(value).toFixed(2)}`,
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: props.points.map(point => point.label),
      axisTick: { show: false },
      axisLine: { lineStyle: { color: borderColor } },
      axisLabel: { color: textColor, hideOverlap: true },
    },
    yAxis: {
      type: 'value',
      scale: true,
      splitNumber: 4,
      axisTick: { show: false },
      axisLine: { show: false },
      axisLabel: {
        color: textColor,
        formatter: value => `${props.currency} ${Number(value).toFixed(2)}`,
      },
      splitLine: { lineStyle: { color: borderColor } },
    },
    series: [{
      type: 'line',
      name: 'Price',
      data: props.points.map(point => point.value),
      smooth: true,
      showSymbol: false,
      symbolSize: 7,
      lineStyle: { color: accentColor, width: 3 },
      itemStyle: { color: accentColor },
      emphasis: {
        scale: 1.4,
        itemStyle: {
          color: isDark.value ? '#1f2937' : '#ffffff',
          borderColor: accentColor,
          borderWidth: 3,
        },
      },
      areaStyle: {
        color: new graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(52, 195, 143, 0.32)' },
          { offset: 1, color: 'rgba(52, 195, 143, 0.02)' },
        ]),
      },
    }],
  }
})

onMounted(() => {
  themeObserver = new MutationObserver(() => {
    isDark.value = document.documentElement.dataset.theme === 'dark'
  })
  themeObserver.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['data-theme'],
  })
})

onBeforeUnmount(() => themeObserver?.disconnect())
</script>

<style scoped>
.price-line-chart {
  width: 100%;
  height: 100%;
  min-height: 260px;
}
</style>
