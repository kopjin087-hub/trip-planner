<script setup lang="ts">
defineEmits<{ send: [text: string] }>()

const suggestions = [
  { text: '北京3天历史文化游', icon: '🏛️' },
  { text: '上海2天美食探店', icon: '🍜' },
  { text: '成都3天休闲度假', icon: '🌿' },
  { text: '西安2天古迹探秘', icon: '🗿' },
]
</script>

<template>
  <div class="flex-1 flex flex-col items-center justify-center px-4 py-12 relative overflow-hidden">
    <!-- 装饰性渐变球体背景 -->
    <div class="absolute inset-0 overflow-hidden pointer-events-none select-none">
      <div class="absolute -top-32 -left-32 w-80 h-80 bg-primary-500/10 rounded-full blur-3xl" />
      <div class="absolute -bottom-24 -right-24 w-72 h-72 bg-accent-500/10 rounded-full blur-3xl" />
      <div class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-primary-400/5 rounded-full blur-3xl" />
    </div>

    <!-- Logo 区域 -->
    <div class="mb-8 text-center relative z-10">
      <!-- Logo 图标 -->
      <div class="inline-flex items-center justify-center w-20 h-20 sm:w-24 sm:h-24 rounded-3xl bg-gradient-brand shadow-2xl shadow-primary-500/25 mb-6 animate-float">
        <svg class="w-10 h-10 sm:w-12 sm:h-12 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20" />
          <path d="M2 12h20" />
        </svg>
      </div>

      <h1 class="text-2xl sm:text-3xl lg:text-4xl font-bold text-white mb-3 tracking-tight">
        AI 旅行助手
      </h1>
      <p class="text-slate-400 text-sm sm:text-base lg:text-lg max-w-md mx-auto leading-relaxed">
        告诉我你想去哪里，我来帮你规划完美行程 ✨
      </p>
    </div>

    <!-- 快捷建议按钮 -->
    <div class="relative z-10 grid grid-cols-2 gap-2.5 sm:gap-3 max-w-lg w-full px-2">
      <button
        v-for="(s, i) in suggestions"
        :key="s.text"
        class="flex items-center gap-2 sm:gap-2.5 px-3 sm:px-4 py-2.5 sm:py-3 rounded-xl
               border border-surface-600/50 bg-surface-800/40 backdrop-blur-sm
               text-slate-300 text-xs sm:text-sm font-medium
               hover:bg-surface-700/60 hover:border-surface-500 hover:text-white
               hover:shadow-lg hover:shadow-primary-500/5
               active:scale-[0.98]
               transition-all duration-300 ease-out
               min-h-[44px]
               focus-visible:ring-2 focus-visible:ring-primary-400 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-900
               opacity-0 animate-fade-in-up"
        :style="{ animationDelay: `${150 + i * 100}ms` }"
        @click="$emit('send', s.text)"
      >
        <span class="text-lg sm:text-xl shrink-0">{{ s.icon }}</span>
        <span class="text-left leading-snug">{{ s.text }}</span>
      </button>
    </div>

    <!-- 底部提示 -->
    <p class="relative z-10 mt-8 text-xs text-slate-600 text-center">
      支持多轮对话，随时调整您的行程
    </p>
  </div>
</template>
