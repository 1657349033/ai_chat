<template>
  <div ref="chartRef" class="tool-chart" :class="{ visible: chartReady }"></div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: {
    type: Object,
    default: () => ({})
  }
})

const chartRef = ref(null)
const chartReady = ref(false)
let chart = null
let currentTheme = null
let resizeObserver = null

const disposeChart = () => {
  if (chart) {
    chart.dispose()
    chart = null
  }
}

const injectAnimation = (opt) => {
  if (!opt || typeof opt !== 'object') return opt
  return {
    ...opt,
    animation: true,
    animationDuration: 800,
    animationEasing: 'cubicOut',
    animationDelay: (idx) => idx * 80,
  }
}

const renderChart = async () => {
  await nextTick()
  if (!chartRef.value || !props.option) return

  const theme = props.option.theme || null
  const echartsOption = props.option.option ?? props.option

  if (chart && theme !== currentTheme) {
    disposeChart()
  }

  if (!chart) {
    chart = echarts.init(chartRef.value, theme)
    currentTheme = theme
  }

  chart.setOption(injectAnimation(echartsOption), true)

  setTimeout(() => {
    chart?.resize()
    chartReady.value = true
  }, 50)
}

const handleResize = () => chart?.resize()

watch(() => props.option, renderChart, { deep: true })

onMounted(async () => {
  await renderChart()
  resizeObserver = new ResizeObserver(() => chart?.resize())
  if (chartRef.value) resizeObserver.observe(chartRef.value)
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  window.removeEventListener('resize', handleResize)
  disposeChart()
})
</script>

<style scoped>
.tool-chart {
  width: 100%;
  height: 100%;
  display: block;
  opacity: 0;
  transform: translateY(12px);
  transition: opacity 0.5s ease, transform 0.5s ease;
}

.tool-chart.visible {
  opacity: 1;
  transform: translateY(0);
}
</style>