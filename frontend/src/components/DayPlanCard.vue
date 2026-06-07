<script setup lang="ts">
import { ref } from 'vue'
import type { DayPlan } from '@/types'

defineProps<{ day: DayPlan; index: number }>()
const emit = defineEmits<{
  showDetail: [name: string, city: string]
  showHotel: [name: string, city: string]
}>()

const collapsed = ref(false)

const mealTypeLabels: Record<string, string> = {
  breakfast: '早餐',
  lunch: '午餐',
  dinner: '晚餐',
  snack: '小食',
}

const mealTypeIcons: Record<string, string> = {
  breakfast: '☕',
  lunch: '🍱',
  dinner: '🍽️',
  snack: '🍰',
}
</script>

<template>
  <div
    class="border border-surface-600/30 rounded-xl overflow-hidden
           shadow-lg shadow-black/20
           hover:shadow-xl hover:shadow-black/30 hover:border-surface-500/30
           transition-all duration-300"
  >
    <!-- 折叠标题栏 -->
    <button
      class="w-full flex items-center justify-between px-3 sm:px-4 py-3
             bg-surface-700/50 hover:bg-surface-700/80
             transition-colors duration-200 min-h-[44px]
             focus-visible:ring-2 focus-visible:ring-primary-400 focus-visible:ring-inset"
      :aria-expanded="!collapsed"
      :aria-label="`第${index + 1}天 ${day.date}`"
      @click="collapsed = !collapsed"
    >
      <div class="flex items-center gap-3 min-w-0">
        <!-- 天数编号徽章 -->
        <span class="w-7 h-7 sm:w-8 sm:h-8 rounded-full bg-gradient-brand text-white text-xs font-bold
                     flex items-center justify-center shrink-0 shadow-md shadow-primary-500/20">
          {{ index + 1 }}
        </span>
        <div class="text-left min-w-0">
          <div class="text-sm font-semibold text-white truncate">{{ day.date }}</div>
          <div class="text-xs text-slate-400 truncate">{{ day.description }}</div>
        </div>
      </div>
      <div class="flex items-center gap-2 sm:gap-3 text-xs text-slate-400 shrink-0 ml-3">
        <span class="hidden sm:inline text-slate-500">{{ day.transportation }}</span>
        <svg
          class="w-4 h-4 transition-transform duration-300 ease-out"
          :class="{ 'rotate-180': !collapsed }"
          viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
        >
          <polyline points="6 9 12 15 18 9" />
        </svg>
      </div>
    </button>

    <!-- 展开内容（手风琴动画） -->
    <Transition name="collapse">
      <div v-if="!collapsed" class="px-3 sm:px-4 py-3 space-y-3 bg-surface-800/30">
        <!-- 酒店 -->
        <div
          v-if="day.hotel"
          class="flex items-start gap-3 p-3 bg-surface-700/40 rounded-xl border border-surface-600/20
                 hover:bg-surface-700/60 hover:border-accent-500/30 hover:shadow-lg hover:shadow-accent-500/5
                 cursor-pointer transition-all duration-200 active:scale-[0.98]"
          @click="emit('showHotel', day.hotel!.name, '')"
        >
          <span class="text-lg shrink-0 mt-0.5">🏨</span>
          <div class="flex-1 min-w-0">
            <div class="text-sm font-medium text-white">{{ day.hotel.name }}</div>
            <div class="flex flex-wrap gap-x-3 gap-y-0.5 mt-0.5 text-xs text-slate-400">
              <span>{{ day.hotel.type }}</span>
              <span class="text-slate-600 hidden sm:inline">·</span>
              <span>{{ day.hotel.price_range }}/晚</span>
              <span class="text-slate-600 hidden sm:inline">·</span>
              <span class="text-amber-400">
                <!-- 星标渲染 -->
                <template v-for="i in 5" :key="i">
                  <template v-if="i <= +day.hotel.rating">★</template>
                  <template v-else>☆</template>
                </template>
                {{ day.hotel.rating }}
              </span>
            </div>
            <div class="text-xs text-slate-500 mt-0.5 truncate">{{ day.hotel.address }}</div>
          </div>
        </div>

        <!-- 景点 -->
        <div class="space-y-2">
          <div
            v-for="(attr, i) in day.attractions"
            :key="i"
            class="flex items-start gap-3 p-3 bg-surface-700/40 rounded-xl border border-surface-600/20
                   hover:bg-surface-700/60 hover:border-primary-500/30 hover:shadow-lg hover:shadow-primary-500/5
                   cursor-pointer transition-all duration-200 active:scale-[0.98]"
            @click="emit('showDetail', attr.name, '')"
          >
            <!-- 景点编号标记 -->
            <span
              class="w-6 h-6 rounded-full bg-primary-500/20 text-primary-400 text-[10px] font-bold
                       flex items-center justify-center shrink-0 mt-0.5 border border-primary-500/20"
            >
              {{ index + 1 }}.{{ i + 1 }}
            </span>
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="text-sm font-medium text-white">{{ attr.name }}</span>
                <span v-if="attr.ticket_price" class="text-xs text-amber-400 font-medium">
                  ¥{{ attr.ticket_price }}
                </span>
              </div>
              <div class="text-xs text-slate-400 mt-0.5 line-clamp-2">{{ attr.description }}</div>
              <div class="flex flex-wrap gap-x-3 gap-y-0.5 mt-1.5">
                <span class="inline-flex items-center gap-1 text-[11px] text-slate-500">
                  <svg class="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" />
                  </svg>
                  {{ attr.visit_duration }}分钟
                </span>
                <span
                  v-if="attr.category"
                  class="inline-flex items-center px-1.5 py-0.5 rounded-md
                         bg-accent-500/10 text-accent-400 text-[10px] font-medium
                         border border-accent-500/15"
                >
                  {{ attr.category }}
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- 餐饮 -->
        <div v-if="day.meals.length > 0" class="space-y-1.5 pt-1">
          <div class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
            🍴 餐饮安排
          </div>
          <div
            v-for="meal in day.meals"
            :key="meal.type"
            class="flex items-center gap-2.5 py-1.5 px-2 rounded-lg text-xs
                   hover:bg-surface-700/30 transition-colors duration-150"
          >
            <span class="text-sm shrink-0">{{ mealTypeIcons[meal.type] || '🍴' }}</span>
            <span class="text-slate-400 w-10 shrink-0 text-right text-[11px]">
              {{ mealTypeLabels[meal.type] || meal.type }}
            </span>
            <span class="text-slate-200 flex-1 truncate">{{ meal.name }}</span>
            <span v-if="meal.estimated_cost" class="text-amber-400/80 font-medium shrink-0">
              ¥{{ meal.estimated_cost }}
            </span>
          </div>
        </div>
      </div>
    </Transition>
  </div>
</template>
