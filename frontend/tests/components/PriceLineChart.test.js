import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

vi.mock('vue-echarts', () => ({
  default: {
    name: 'VChart',
    props: ['option', 'initOptions', 'autoresize'],
    template: '<div class="echarts-stub"></div>',
  },
}))

import VChart from 'vue-echarts'
import PriceLineChart from '../../src/components/PriceLineChart.vue'

describe('PriceLineChart', () => {
  it('configures an accessible, responsive ECharts price series', () => {
    const wrapper = mount(PriceLineChart, {
      props: {
        points: [
          { label: 'Jan 1', value: 80 },
          { label: 'Jan 2', value: 65 },
        ],
        currency: 'USD',
        ariaLabel: 'USD price trend',
      },
    })
    const chart = wrapper.findComponent(VChart)
    const option = chart.props('option')

    expect(chart.props('initOptions')).toEqual({ renderer: 'svg' })
    expect(chart.props('autoresize')).toBe(true)
    expect(option.aria.description).toBe('USD price trend')
    expect(option.textStyle.fontFamily).toContain('system-ui')
    expect(option.xAxis.data).toEqual(['Jan 1', 'Jan 2'])
    expect(option.series[0].data).toEqual([80, 65])
    expect(option.series[0].smooth).toBe(true)
    expect(option.series[0].showSymbol).toBe(false)
    expect(option.series[0].name).toBe('Price')
    expect(option.series[0].lineStyle.color).toBe('#34c38f')
    expect(option.series[0].areaStyle.color.colorStops[0].color).toBe('rgba(52, 195, 143, 0.32)')
    expect(option.tooltip.axisPointer.type).toBe('line')
    expect(option.tooltip.valueFormatter(12.5)).toBe('USD 12.50')
  })
})
