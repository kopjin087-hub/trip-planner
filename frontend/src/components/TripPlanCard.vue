<script setup lang="ts">
import { ref, computed } from 'vue'
import type { TripPlan, Attraction } from '@/types'
import DayPlanCard from './DayPlanCard.vue'
import TripMap from './TripMap.vue'
import BudgetPieChart from './BudgetPieChart.vue'
import WeatherIcon from './WeatherIcon.vue'
import AttractionDetailModal from './AttractionDetailModal.vue'
import HotelDetailModal from './HotelDetailModal.vue'
import { exportAsImage, exportAsPDF, copyTripText } from '@/composables/useExport'

const props = defineProps<{ plan: TripPlan }>()

const activeTab = ref<'days' | 'weather' | 'map'>('days')
const cardRef = ref<HTMLDivElement>()
const detailOpen = ref(false)
const detailName = ref('')
const detailCity = ref('')
const hotelOpen = ref(false)
const hotelName = ref('')
const hotelCity = ref('')

function handleShowDetail(name: string, city: string) {
  detailName.value = name; detailCity.value = city || props.plan.city; detailOpen.value = true
}
function handleShowHotel(name: string, city: string) {
  hotelName.value = name; hotelCity.value = city || props.plan.city; hotelOpen.value = true
}
async function handleCopyText() {
  await copyTripText(props.plan)
}

const allAttractions = computed<Attraction[]>(() =>
  props.plan.days.flatMap(d => d.attractions)
)

const dayGroups = computed(() =>
  props.plan.days.map(d => ({ day_index: d.day_index, attractions: d.attractions }))
)

/**
 * 判断是否有天气数据
 */
const hasWeather = computed(() => props.plan.weather_info.length > 0)

/**
 * Tab 定义
 */
const tabs = computed(() => {
  const list: { key: 'days' | 'weather' | 'map'; label: string }[] = [
    { key: 'days', label: '每日行程' },
    { key: 'map', label: '景点地图' },
  ]
  if (hasWeather.value) {
    list.splice(1, 0, { key: 'weather', label: '天气预报' })
  }
  return list
})

/**
 * 导出为图片
 */
async function handleExportImage() {
  if (!cardRef.value) return
  try {
    await exportAsImage(cardRef.value, `${props.plan.city}-行程计划`)
  } catch (e) {
    console.error('导出图片失败:', e)
  }
}

/**
 * 导出为 PDF
 */
function handleExportPDF() {
  exportAsPDF()
}
</script>

<template>
  <div
    ref="cardRef"
    class="mt-3 rounded-2xl overflow-hidden border border-surface-600/50
           bg-surface-800/40 backdrop-blur-sm
           shadow-2xl shadow-black/30
           transition-all duration-300
           hover:shadow-black/40 hover:border-surface-500/50"
  >
    <!-- 头部：城市信息 + 预算 + 导出按钮 -->
    <div class="px-4 sm:px-5 py-4 bg-gradient-to-r from-primary-600/15 via-accent-600/12 to-primary-600/10 border-b border-surface-600/50">
      <div class="flex items-start justify-between gap-3">
        <div class="flex-1 min-w-0">
          <div class="flex items-center gap-2 mb-1">
            <svg class="w-4 h-4 text-primary-400 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
              <circle cx="12" cy="10" r="3" />
            </svg>
            <h3 class="text-lg sm:text-xl font-bold text-white truncate">{{ plan.city }}</h3>
          </div>
          <div class="flex items-center gap-1.5 text-xs sm:text-sm text-slate-400">
            <svg class="w-3.5 h-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
              <line x1="16" y1="2" x2="16" y2="6" /><line x1="8" y1="2" x2="8" y2="6" />
              <line x1="3" y1="10" x2="21" y2="10" />
            </svg>
            <span>{{ plan.start_date }} → {{ plan.end_date }}</span>
            <span class="text-slate-600">·</span>
            <span>{{ plan.days.length }}天行程</span>
          </div>
        </div>

        <!-- 预算总览 -->
        <div v-if="plan.budget" class="text-right shrink-0">
          <div class="text-xl sm:text-2xl font-bold text-amber-400 tracking-tight">
            ¥{{ plan.budget.total.toLocaleString() }}
          </div>
          <div class="text-[10px] sm:text-xs text-slate-500">预估总费用</div>
        </div>
      </div>

      <!-- 建议 + 导出按钮 -->
      <div class="flex items-end justify-between gap-3 mt-2.5">
        <p class="text-xs sm:text-sm text-slate-300/80 line-clamp-2 flex-1 min-w-0">
          {{ plan.overall_suggestions }}
        </p>
        <div class="flex items-center gap-1.5 shrink-0 no-print">
          <button
            class="flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs text-slate-400
                   hover:text-white hover:bg-surface-600/50 border border-transparent hover:border-surface-500/50
                   transition-all duration-200 focus-visible:ring-2 focus-visible:ring-primary-400"
            title="分享行程图片"
            aria-label="分享行程图片"
            @click="handleExportImage"
          >
            <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="18" cy="5" r="3" /><circle cx="6" cy="12" r="3" /><circle cx="18" cy="19" r="3" />
              <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
              <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
            </svg>
            <span class="hidden sm:inline">分享</span>
          </button>
          <button
            class="flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs text-slate-400
                   hover:text-white hover:bg-surface-600/50 border border-transparent hover:border-surface-500/50
                   transition-all duration-200 focus-visible:ring-2 focus-visible:ring-primary-400"
            title="导出 PDF"
            aria-label="导出 PDF"
            @click="handleExportPDF"
          >
            <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="7 10 12 15 17 10" />
              <line x1="12" y1="15" x2="12" y2="3" />
            </svg>
            <span class="hidden sm:inline">导出</span>
          </button>
          <button
            class="flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs text-slate-400
                   hover:text-white hover:bg-surface-600/50 border border-transparent hover:border-surface-500/50
                   transition-all duration-200 focus-visible:ring-2 focus-visible:ring-primary-400"
            title="复制行程文本"
            aria-label="复制行程文本"
            @click="handleCopyText"
          >
            <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            <span class="hidden sm:inline">复制</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Tab 切换 -->
    <div class="flex border-b border-surface-600/50 bg-surface-800/60">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        class="flex-1 py-2.5 sm:py-3 text-xs sm:text-sm font-medium transition-all duration-200 relative"
        :class="activeTab === tab.key
          ? 'text-primary-400 bg-surface-800/80'
          : 'text-slate-400 hover:text-slate-300 hover:bg-surface-700/30'"
        @click="activeTab = tab.key"
      >
        {{ tab.label }}
        <span
          v-if="activeTab === tab.key"
          class="absolute bottom-0 left-1/4 right-1/4 h-0.5 bg-gradient-to-r from-primary-400 to-accent-400 rounded-full transition-all duration-300"
        />
      </button>
    </div>

    <!-- 每日行程 -->
    <div v-if="activeTab === 'days'" class="p-3 sm:p-4 space-y-3">
      <DayPlanCard
        v-for="(day, i) in plan.days"
        :key="i"
        :day="day"
        :index="i"
        @show-detail="handleShowDetail"
        @show-hotel="handleShowHotel"
      />
    </div>

    <!-- 天气 -->
    <div v-if="activeTab === 'weather'" class="p-3 sm:p-4 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2.5 sm:gap-3">
      <div
        v-for="w in plan.weather_info"
        :key="w.date"
        class="p-3 bg-surface-700/40 rounded-xl text-center border border-surface-600/30
               hover:bg-surface-700/60 hover:border-surface-500/40
               transition-all duration-200"
      >
        <div class="text-[10px] sm:text-xs text-slate-400 mb-1.5">{{ w.date.slice(5) }}</div>
        <div class="flex justify-center my-1.5">
          <WeatherIcon :weather="w.day_weather" size="lg" />
        </div>
        <div class="flex items-baseline justify-center gap-1">
          <span class="text-lg sm:text-xl font-bold text-white">{{ w.day_temp }}°</span>
          <span class="text-xs text-slate-500">/ {{ w.night_temp }}°</span>
        </div>
        <div class="text-[10px] sm:text-xs text-slate-500 mt-1">
          {{ w.wind_direction }}{{ w.wind_power }}
        </div>
      </div>

      <!-- 无天气数据 -->
      <div v-if="plan.weather_info.length === 0" class="col-span-full flex flex-col items-center py-8 text-slate-500">
        <svg class="w-10 h-10 mb-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M8 18c-3 0-5-2.5-3.5-6s5.5-4.5 7.5-1.5c1-2 5-2.5 6 0.5s-4 5.5-8 5.5H8z" />
        </svg>
        <span class="text-sm">暂无天气数据</span>
      </div>
    </div>

    <!-- 地图 -->
    <div v-if="activeTab === 'map'" class="p-3 sm:p-4">
      <TripMap :attractions="allAttractions" :days="dayGroups" />
    </div>

    <!-- 预算详情 + 饼图 -->
    <div v-if="plan.budget" class="px-4 sm:px-5 py-4 border-t border-surface-600/50 bg-surface-800/60">
      <div class="flex flex-col sm:flex-row gap-4 items-center">
        <h4 class="text-xs font-semibold text-slate-400 uppercase tracking-wider self-start sm:self-center shrink-0">
          费用明细
        </h4>
        <BudgetPieChart :budget="plan.budget" />
      </div>
    </div>
  </div>

  <!-- 景点详情弹窗 -->
  <AttractionDetailModal
    :open="detailOpen"
    :name="detailName"
    :city="detailCity"
    @close="detailOpen = false"
  />
  <HotelDetailModal
    :open="hotelOpen"
    :name="hotelName"
    :city="hotelCity"
    @close="hotelOpen = false"
  />
</template>
