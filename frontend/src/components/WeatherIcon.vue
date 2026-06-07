<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    weather: string
    size?: 'sm' | 'md' | 'lg'
    night?: boolean
  }>(),
  { size: 'md', night: false }
)

const sizeMap: Record<string, string> = {
  sm: 'w-6 h-6',
  md: 'w-8 h-8',
  lg: 'w-12 h-12',
}

/**
 * 将中文字符天气映射为图标类型
 */
function getWeatherType(w: string): string {
  if (w.includes('晴')) return 'sunny'
  if (w.includes('多云')) return 'cloudy-sun'
  if (w.includes('阴')) return 'cloudy'
  if (w.includes('小雨') || w.includes('阵雨') || w.includes('雷阵雨')) return 'light-rain'
  if (w.includes('中雨') || w.includes('大雨') || w.includes('暴雨')) return 'heavy-rain'
  if (w.includes('雪')) return 'snow'
  if (w.includes('雾') || w.includes('霾')) return 'fog'
  if (w.includes('风')) return 'wind'
  return 'generic'
}

const weatherType = computed(() => getWeatherType(props.weather))
</script>

<template>
  <span :class="['inline-flex items-center justify-center', sizeMap[size]]">
    <!-- 晴 -->
    <svg v-if="weatherType === 'sunny'" viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <circle cx="12" cy="12" r="5" fill="#fbbf24" class="sun-core" />
      <g stroke="#fbbf24" stroke-width="2" stroke-linecap="round" class="sun-rays">
        <line x1="12" y1="1" x2="12" y2="3" />
        <line x1="12" y1="21" x2="12" y2="23" />
        <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
        <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
        <line x1="1" y1="12" x2="3" y2="12" />
        <line x1="21" y1="12" x2="23" y2="12" />
        <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
        <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
      </g>
    </svg>

    <!-- 多云 / 云+太阳 -->
    <svg v-else-if="weatherType === 'cloudy-sun'" viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <circle cx="8" cy="8" r="4" fill="#fbbf24" class="sun-rays" />
      <g stroke="#fbbf24" stroke-width="1.5" stroke-linecap="round" class="sun-rays">
        <line x1="8" y1="1" x2="8" y2="2.5" />
        <line x1="8" y1="13.5" x2="8" y2="15" />
        <line x1="1" y1="8" x2="2.5" y2="8" />
        <line x1="13.5" y1="8" x2="15" y2="8" />
      </g>
      <path d="M7 16c-3.5 0-5.5-2-4-5 2-4 8-3 8 0 1.5-2 5.5-2 6.5 1-1 3.5-5 4-8 4h-2.5z" fill="#94a3b8" />
    </svg>

    <!-- 阴 -->
    <svg v-else-if="weatherType === 'cloudy'" viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <path d="M6 17c-3 0-5-2-4-4.5 1.5-3.5 8-2.5 8 0 1-2 5-2.5 6 0.5-.5 3-5 4-8 4h-2z" fill="#94a3b8" />
      <path d="M9 14c-2 0-3.5-1.5-2.5-3.5 1-2.5 5-2 5 0 1-1.5 3.5-1.5 4 0.5-.5 2-4 3-6.5 3z" fill="#64748b" />
    </svg>

    <!-- 小雨 -->
    <svg v-else-if="weatherType === 'light-rain'" viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <path d="M7 12c-3.5 0-5.5-2-4-5 2-4 8-3 8 0 1.5-2 5.5-2 6.5 1-1 3.5-5 4-8 4h-2.5z" fill="#94a3b8" />
      <g stroke="#60a5fa" stroke-width="1.5" stroke-linecap="round" class="rain-drops">
        <line x1="8" y1="16" x2="7" y2="19" />
        <line x1="12" y1="15" x2="11" y2="18" />
        <line x1="16" y1="16" x2="15" y2="19" />
      </g>
    </svg>

    <!-- 大雨 -->
    <svg v-else-if="weatherType === 'heavy-rain'" viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <path d="M7 10c-3.5 0-5.5-2-4-5 2-4 8-3 8 0 1.5-2 5.5-2 6.5 1-1 3.5-5 4-8 4h-2.5z" fill="#64748b" />
      <g stroke="#3b82f6" stroke-width="1.5" stroke-linecap="round" class="rain-drops-heavy">
        <line x1="6" y1="14" x2="5" y2="18" />
        <line x1="9" y1="13" x2="8" y2="17" />
        <line x1="12" y1="14" x2="11" y2="18" />
        <line x1="15" y1="13" x2="14" y2="17" />
        <line x1="18" y1="14" x2="17" y2="18" />
      </g>
    </svg>

    <!-- 雪 -->
    <svg v-else-if="weatherType === 'snow'" viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <path d="M7 10c-3.5 0-5.5-2-4-5 2-4 8-3 8 0 1.5-2 5.5-2 6.5 1-1 3.5-5 4-8 4h-2.5z" fill="#94a3b8" />
      <g fill="#e2e8f0" class="snowflakes">
        <circle cx="8" cy="17" r="1" />
        <circle cx="12" cy="16" r="1" />
        <circle cx="16" cy="17" r="1" />
        <circle cx="10" cy="20" r="1" />
        <circle cx="14" cy="20" r="1" />
      </g>
    </svg>

    <!-- 雾 / 霾 -->
    <svg v-else-if="weatherType === 'fog'" viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <g stroke="#94a3b8" stroke-width="2" stroke-linecap="round" class="fog-lines">
        <line x1="4" y1="9" x2="20" y2="9" />
        <line x1="6" y1="13" x2="18" y2="13" />
        <line x1="4" y1="17" x2="20" y2="17" />
      </g>
    </svg>

    <!-- 风 -->
    <svg v-else-if="weatherType === 'wind'" viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <g stroke="#94a3b8" stroke-width="2" stroke-linecap="round" class="wind-lines">
        <path d="M10 8c2.5-1.5 5.5 0 4 3" />
        <path d="M4 12h12c3 0 3-4 0-4" />
        <path d="M6 16h10c2 0 2-3 0-3" />
      </g>
    </svg>

    <!-- 通用 / 未知天气 -->
    <svg v-else viewBox="0 0 24 24" fill="none" class="w-full h-full">
      <circle cx="12" cy="12" r="5" fill="none" stroke="#94a3b8" stroke-width="1.5" />
      <line x1="12" y1="5" x2="12" y2="3" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" />
      <line x1="12" y1="19" x2="12" y2="21" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" />
      <line x1="5" y1="12" x2="3" y2="12" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" />
      <line x1="19" y1="12" x2="21" y2="12" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" />
    </svg>
  </span>
</template>

<style scoped>
/* 太阳光线旋转动画 */
.sun-rays {
  animation: spin-slow 12s linear infinite;
  transform-origin: center;
}

.sun-core {
  animation: pulse-sun 3s ease-in-out infinite;
}

@keyframes spin-slow {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@keyframes pulse-sun {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.85; }
}

/* 雨滴下落 */
.rain-drops line,
.rain-drops-heavy line {
  animation: rain-fall 1s ease-in infinite;
  animation-delay: var(--rain-delay, 0ms);
}

.rain-drops line:nth-child(2),
.rain-drops-heavy line:nth-child(2) {
  animation-delay: 0.3s;
}

.rain-drops line:nth-child(3),
.rain-drops-heavy line:nth-child(3) {
  animation-delay: 0.6s;
}

.rain-drops-heavy line:nth-child(4) {
  animation-delay: 0.15s;
}

.rain-drops-heavy line:nth-child(5) {
  animation-delay: 0.45s;
}

@keyframes rain-fall {
  0% { opacity: 0; transform: translateY(-2px); }
  50% { opacity: 1; }
  100% { opacity: 0; transform: translateY(4px); }
}

/* 雪花飘落 */
.snowflakes circle {
  animation: snow-fall 2s linear infinite;
}

.snowflakes circle:nth-child(2) { animation-delay: 0.5s; }
.snowflakes circle:nth-child(3) { animation-delay: 1s; }
.snowflakes circle:nth-child(4) { animation-delay: 0.3s; }
.snowflakes circle:nth-child(5) { animation-delay: 0.8s; }

@keyframes snow-fall {
  0% { opacity: 1; transform: translateY(-4px); }
  100% { opacity: 0; transform: translateY(6px); }
}

/* 雾气浮动 */
.fog-lines line {
  animation: fog-drift 3s ease-in-out infinite;
}

.fog-lines line:nth-child(2) { animation-delay: 0.5s; }
.fog-lines line:nth-child(3) { animation-delay: 1s; }

@keyframes fog-drift {
  0%, 100% { opacity: 0.5; }
  50% { opacity: 0.8; }
}

/* 风线动画 */
.wind-lines path {
  animation: wind-blow 2s ease-in-out infinite;
}

.wind-lines path:nth-child(2) { animation-delay: 0.4s; }
.wind-lines path:nth-child(3) { animation-delay: 0.8s; }

@keyframes wind-blow {
  0%, 100% { opacity: 0.6; stroke-dashoffset: 0; }
  50% { opacity: 1; stroke-dashoffset: -10; }
}
</style>
