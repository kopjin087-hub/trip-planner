<script setup lang="ts">
import { computed } from 'vue'
import type { ChatMessage } from '@/types'
import TripPlanCard from './TripPlanCard.vue'
import TripPlanSkeleton from './TripPlanSkeleton.vue'
import StreamingText from './StreamingText.vue'
import { renderMarkdown } from '@/composables/useMarkdown'

const props = defineProps<{ message: ChatMessage }>()

const renderedContent = computed(() => {
  if (!props.message.content) return ''
  return props.message.isStreaming ? '' : renderMarkdown(props.message.content)
})

/**
 * 将时间戳格式化为相对时间
 */
function formatTime(ts: number): string {
  const now = Date.now()
  const diff = now - ts
  const mins = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)

  if (mins < 1) return '刚刚'
  if (mins < 60) return `${mins}分钟前`
  if (hours < 24) return `${hours}小时前`
  if (days < 7) return `${days}天前`

  const d = new Date(ts)
  const hh = d.getHours().toString().padStart(2, '0')
  const mm = d.getMinutes().toString().padStart(2, '0')
  return `${d.getMonth() + 1}/${d.getDate()} ${hh}:${mm}`
}
</script>

<template>
  <Transition name="fade-up" appear>
    <div
      class="flex gap-3 px-4 py-2.5"
      :class="message.role === 'user' ? 'justify-end' : 'justify-start'"
    >
      <!-- AI 头像 -->
      <div
        v-if="message.role === 'assistant'"
        class="w-8 h-8 sm:w-9 sm:h-9 rounded-full bg-gradient-brand flex items-center justify-center shrink-0 mt-1 shadow-lg shadow-primary-500/20"
      >
        <svg class="w-4 h-4 sm:w-5 sm:h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="5" width="18" height="14" rx="3" />
          <line x1="8" y1="12" x2="16" y2="12" />
          <line x1="8" y1="9" x2="12" y2="9" />
          <circle cx="16" cy="16" r="2" fill="currentColor" />
        </svg>
      </div>

      <!-- 消息内容列（气泡 + 时间戳 + 卡片） -->
      <div
        class="flex flex-col gap-1.5"
        :class="message.role === 'user'
          ? 'max-w-[85%] sm:max-w-[75%] items-end'
          : 'max-w-[92%] sm:max-w-[80%]'"
      >
        <!-- 消息气泡 -->
        <div
          class="rounded-2xl px-4 py-3 w-full"
          :class="message.role === 'user'
            ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white rounded-br-md shadow-lg shadow-blue-500/20'
            : 'bg-surface-700 text-slate-200 rounded-bl-md border-l-[3px] border-l-primary-400 shadow-md shadow-black/20'"
        >
          <!-- 加载状态：流式 + 有状态但无内容 -->
          <div
            v-if="message.isStreaming && message.status && !message.content"
            class="flex items-center gap-2 text-sm"
            :class="message.role === 'user' ? 'text-white/70' : 'text-slate-400'"
          >
            <span class="inline-flex gap-1.5 items-center">
              <span class="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" style="animation-delay: 0ms" />
              <span class="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" style="animation-delay: 200ms" />
              <span class="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" style="animation-delay: 400ms" />
            </span>
            {{ message.status }}
          </div>

          <!-- 文本内容（流式） -->
          <div v-if="message.isStreaming && message.content" class="text-sm leading-relaxed">
            <StreamingText :text="message.content" />
          </div>

          <!-- 文本内容（静态，Markdown 渲染） -->
          <div
            v-if="!message.isStreaming && message.content"
            class="text-sm leading-relaxed"
            :class="message.role === 'user' ? 'prose-chat-user' : 'prose-chat'"
            v-html="renderedContent"
          />

          <!-- 状态完成徽章 -->
          <div
            v-if="!message.isStreaming && message.status && message.tripPlan"
            class="flex items-center gap-1.5 mt-2 text-xs"
          >
            <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/20 text-[11px]">
              <svg class="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                <polyline points="20 6 9 17 4 12" />
              </svg>
              行程已生成
            </span>
          </div>
        </div>

        <!-- 时间戳 -->
        <span
          class="text-[10px] text-slate-500 px-1"
          :class="message.role === 'user' ? 'text-right' : 'text-left'"
        >
          {{ formatTime(message.timestamp) }}
        </span>

        <!-- 骨架屏：流式中，无内容，无行程数据（表示正在规划中） -->
        <TripPlanSkeleton
          v-if="message.isStreaming && message.status && !message.tripPlan && !message.content && message.role === 'assistant'"
        />

        <!-- 行程卡片（AI 消息完成后的结果） -->
        <TripPlanCard
          v-if="message.tripPlan && message.role === 'assistant'"
          :plan="message.tripPlan"
        />
      </div>

      <!-- 用户头像 -->
      <div
        v-if="message.role === 'user'"
        class="w-8 h-8 sm:w-9 sm:h-9 rounded-full bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center shrink-0 mt-1 shadow-lg shadow-emerald-500/20"
      >
        <svg class="w-4 h-4 sm:w-5 sm:h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
          <circle cx="12" cy="7" r="4" />
        </svg>
      </div>
    </div>
  </Transition>
</template>
