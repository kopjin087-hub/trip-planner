<script setup lang="ts">
import { ref, nextTick, computed } from 'vue'

const props = defineProps<{ disabled?: boolean }>()
const emit = defineEmits<{ send: [text: string] }>()

const text = ref('')
const textarea = ref<HTMLTextAreaElement>()
const isFocused = ref(false)

const hasText = computed(() => text.value.trim().length > 0)

function handleSend() {
  const val = text.value.trim()
  if (!val || props.disabled) return
  emit('send', val)
  text.value = ''
  nextTick(() => textarea.value?.focus())
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}

function autoResize() {
  const el = textarea.value
  if (el) {
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 160) + 'px'
  }
}
</script>

<template>
  <div class="chat-input-area border-t border-surface-700/50 bg-surface-900/80 backdrop-blur-md px-3 sm:px-4 py-3 sm:py-4">
    <div class="max-w-3xl mx-auto flex items-end gap-2.5 sm:gap-3">
      <!-- 输入框容器 -->
      <div
        class="flex-1 relative rounded-2xl transition-all duration-300"
        :class="[
          isFocused
            ? 'ring-2 ring-primary-500/40 shadow-lg shadow-primary-500/10'
            : 'ring-1 ring-surface-600/50',
          hasText ? 'shadow-md shadow-primary-500/5' : '',
        ]"
      >
        <textarea
          ref="textarea"
          v-model="text"
          rows="1"
          :disabled="disabled"
          :placeholder="disabled ? 'AI 正在规划您的行程...' : '描述您的旅行计划，例如：北京3天历史文化游...'"
          class="w-full resize-none rounded-2xl bg-surface-800/60 px-4 py-3 text-sm text-white placeholder-slate-500
                 disabled:opacity-50 disabled:cursor-not-allowed
                 transition-all duration-200
                 focus:outline-none"
          style="min-height: 48px; max-height: 160px;"
          @input="autoResize"
          @focus="isFocused = true"
          @blur="isFocused = false"
          @keydown="handleKeydown"
        />
      </div>

      <!-- 发送按钮 -->
      <button
        :disabled="disabled || !hasText"
        class="shrink-0 w-11 h-11 sm:w-12 sm:h-12 rounded-2xl flex items-center justify-center
               transition-all duration-300 ease-out
               focus-visible:ring-2 focus-visible:ring-primary-400 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-900"
        :class="[
          hasText && !disabled
            ? 'bg-gradient-brand text-white shadow-lg shadow-primary-500/30 hover:shadow-primary-500/40 hover:scale-105 active:scale-95'
            : 'bg-surface-700 text-slate-500 cursor-not-allowed',
          !hasText && !disabled ? 'animate-pulse-glow' : '',
        ]"
        :aria-label="'发送消息'"
        @click="handleSend"
      >
        <!-- 纸飞机 SVG 图标 -->
        <svg class="w-5 h-5 transition-transform duration-300" :class="{ 'rotate-45 -translate-y-px translate-x-px': hasText }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <line x1="22" y1="2" x2="11" y2="13" />
          <polygon points="22 2 15 22 11 13 2 9 22 2" />
        </svg>
      </button>
    </div>

    <!-- 底部提示 -->
    <p class="text-center text-[10px] sm:text-xs text-slate-600 mt-2 select-none">
      <kbd class="px-1 py-0.5 rounded bg-surface-700 text-slate-400 text-[10px]">Enter</kbd>
      发送 ·
      <kbd class="px-1 py-0.5 rounded bg-surface-700 text-slate-400 text-[10px]">Shift</kbd> +
      <kbd class="px-1 py-0.5 rounded bg-surface-700 text-slate-400 text-[10px]">Enter</kbd>
      换行 · 支持多轮对话修改
    </p>
  </div>
</template>
