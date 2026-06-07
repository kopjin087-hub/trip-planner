<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import type { Budget } from '@/types'

const props = defineProps<{ budget: Budget }>()

const animated = ref(false)

onMounted(() => {
  // 延迟触发动画，确保 SVG 已挂载
  requestAnimationFrame(() => {
    animated.value = true
  })
})

interface Slice {
  label: string
  value: number
  color: string
  icon: string
}

const slices = computed<Slice[]>(() => [
  { label: '景点', value: props.budget.total_attractions, color: '#3b82f6', icon: '🎫' },
  { label: '酒店', value: props.budget.total_hotels, color: '#8b5cf6', icon: '🏨' },
  { label: '餐饮', value: props.budget.total_meals, color: '#f59e0b', icon: '🍽️' },
  { label: '交通', value: props.budget.total_transportation, color: '#10b981', icon: '🚗' },
])

const circumference = 2 * Math.PI * 40 // r=40

const segmentData = computed(() => {
  let accumulated = 0
  return slices.value.map(s => {
    const fraction = props.budget.total > 0 ? s.value / props.budget.total : 0
    const length = fraction * circumference
    const offset = circumference - (accumulated + length)
    accumulated += length
    return {
      ...s,
      fraction,
      dashArray: `${length} ${circumference - length}`,
      dashOffset: animated.value ? offset : circumference,
    }
  })
})
</script>

<template>
  <div class="flex flex-col sm:flex-row items-center gap-4 sm:gap-5">
    <!-- SVG 环形图 -->
    <div class="relative shrink-0">
      <svg
        width="140"
        height="140"
        viewBox="0 0 100 100"
        class="drop-shadow-lg"
      >
        <!-- 背景圆环 -->
        <circle
          cx="50" cy="50" r="40"
          fill="none"
          stroke="#1e293b"
          stroke-width="10"
        />
        <!-- 各段弧 -->
        <circle
          v-for="(seg, i) in segmentData"
          :key="seg.label"
          cx="50" cy="50" r="40"
          fill="none"
          :stroke="seg.color"
          stroke-width="10"
          stroke-linecap="butt"
          :stroke-dasharray="seg.dashArray"
          :stroke-dashoffset="seg.dashOffset"
          :style="{
            transform: 'rotate(-90deg)',
            transformOrigin: '50% 50%',
            transition: `stroke-dashoffset 1s cubic-bezier(0.16, 1, 0.3, 1) ${i * 0.15}s`,
          }"
        />
        <!-- 中心文字 -->
        <text
          x="50" y="46"
          text-anchor="middle"
          fill="#f1f5f9"
          font-size="9"
          font-weight="600"
        >
          总费用
        </text>
        <text
          x="50" y="58"
          text-anchor="middle"
          fill="#fbbf24"
          font-size="11"
          font-weight="700"
        >
          ¥{{ budget.total.toLocaleString() }}
        </text>
      </svg>
    </div>

    <!-- 图例 -->
    <div class="flex flex-row sm:flex-col flex-wrap justify-center gap-x-4 gap-y-1.5 sm:gap-y-2">
      <div
        v-for="seg in segmentData"
        :key="seg.label"
        class="flex items-center gap-2 text-xs"
      >
        <span
          class="w-2.5 h-2.5 rounded-full shrink-0"
          :style="{ backgroundColor: seg.color }"
        />
        <span class="text-slate-400 min-w-[28px]">{{ seg.label }}</span>
        <span class="text-slate-200 font-medium tabular-nums">
          ¥{{ seg.value.toLocaleString() }}
        </span>
        <span class="text-slate-500 tabular-nums">
          ({{ (seg.fraction * 100).toFixed(0) }}%)
        </span>
      </div>
    </div>
  </div>
</template>
