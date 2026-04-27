<template>
 <div class="widget-container">
  <!-- HTML 类型：用 iframe 沙箱隔离 -->
  <iframe
    v-if="isHtml"
    :srcdoc="htmlContent"
    class="widget-iframe"
    sandbox="allow-scripts"
  />
  <!-- 图表类型 -->
  <ToolChart
    v-else-if="isChart"
    :option="chartOption"
  />
</div>
</template>

<script setup>
import { computed } from 'vue'
import ToolChart from './ToolChart.vue'

const props = defineProps({
  widget: {
    type: Object,
    required: true
  }
})

const isHtml = computed(() =>
  ['widget-html', 'widget-echarts-html',"widget-chart","chart"].includes(props.widget?.type)
)

const isChart = computed(() =>
  ['widget-chart', 'widget-echarts', 'widget-echarts-chart', 'widget-echarts-json'].includes(props.widget?.type)
)

// html 可能在 widget.data.html 或 widget.html
const htmlContent = computed(() => {
  const d = props.widget?.data
  if (!d) return ''
  // data 本身就是字符串（widget-html）
  if (typeof d === 'string') return d
  // data 是对象，html 在里面（widget-echarts-html）
  if (d.html) return d.html
  return props.widget?.html || ''
})

// echarts-json 的配置在 data.chart 里，其他图表类型直接用 data
const chartOption = computed(() => {
  const d = props.widget?.data
  if (!d) return {}
  if (d.chart) {
    return { theme: d.theme || null, option: d.chart }
  }
  return d
})
</script>

<style scoped>
.widget-container {
  width: 100%;
  aspect-ratio: 12 / 2;
  min-height: 50vh;  
  max-height: 100vh;
  border-radius: 8px;
  overflow: hidden;
}

.widget-iframe {
  width: 100%;
  height: 100%;
  border: none;
}
</style>