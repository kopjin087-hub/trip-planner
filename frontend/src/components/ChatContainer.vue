<script setup lang="ts">
import { ref, nextTick, watch, computed } from 'vue'
import { useChat } from '@/composables/useChat'
import { useOfflineCache } from '@/composables/useOfflineCache'
import ChatMessage from './ChatMessage.vue'
import ChatInput from './ChatInput.vue'
import WelcomeScreen from './WelcomeScreen.vue'
import HistorySidebar from './HistorySidebar.vue'
import type { HistoryItem } from '@/services/api'

const { messages, isLoading, hasConversation, sendMessage, reset, loadHistoryTrip } = useChat()
const chatArea = ref<HTMLDivElement>()
const sidebarOpen = ref(false)
const { isOnline } = useOfflineCache()

function handleHistorySelect(item: HistoryItem) {
  loadHistoryTrip(item)
  sidebarOpen.value = false
}

// 使用 @vueuse/core 的 useScroll 检测滚动位置
const chatScroll = computed(() => {
  if (!chatArea.value) return { isNearBottom: true }
  const el = chatArea.value
  const threshold = 200
  return {
    isNearBottom: el.scrollHeight - el.scrollTop - el.clientHeight < threshold,
  }
})

// 是否显示"滚动到底部"按钮
const showScrollButton = computed(() => {
  if (!chatArea.value || !hasConversation.value) return false
  return !chatScroll.value.isNearBottom
})

function handleSend(text: string) {
  sendMessage(text)
  nextTick(() => scrollToBottom())
}

function scrollToBottom() {
  nextTick(() => {
    if (chatArea.value) {
      chatArea.value.scrollTo({
        top: chatArea.value.scrollHeight,
        behavior: 'smooth',
      })
    }
  })
}

// 监听消息变化：仅当用户在底部附近时自动滚动
watch(
  () => messages.value.length,
  () => {
    nextTick(() => {
      if (chatArea.value) {
        const el = chatArea.value
        const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 200
        if (nearBottom) scrollToBottom()
      }
    })
  }
)

watch(
  () => messages.value[messages.value.length - 1]?.content,
  () => {
    nextTick(() => {
      if (chatArea.value) {
        const el = chatArea.value
        const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 200
        if (nearBottom) scrollToBottom()
      }
    })
  }
)
</script>

<template>
  <!-- 历史记录侧边栏 -->
  <HistorySidebar :open="sidebarOpen" @select="handleHistorySelect" />

  <!-- 离线提示条 -->
  <Transition name="fade-up">
    <div
      v-if="!isOnline"
      class="fixed top-0 left-0 right-0 z-50 px-4 py-2 bg-amber-500/90 backdrop-blur-sm text-black text-xs text-center font-medium"
    >
      📡 当前离线 — 可查看已缓存的行程，数据更新需联网
    </div>
  </Transition>

  <div class="flex flex-col h-dvh">
    <!-- 顶栏 -->
    <header class="no-print shrink-0 flex items-center justify-between px-4 sm:px-5 py-3 border-b border-surface-700/50 bg-surface-900/80 backdrop-blur-md">
      <div class="flex items-center gap-2 sm:gap-3">
        <!-- 历史记录切换按钮 -->
        <button
          class="p-1.5 sm:p-2 rounded-xl text-slate-400 hover:text-white hover:bg-surface-600/50
                 transition-all duration-200 focus-visible:ring-2 focus-visible:ring-primary-400"
          :class="{ 'text-primary-400 bg-surface-600/30': sidebarOpen }"
          :title="sidebarOpen ? '关闭历史记录' : '打开历史记录'"
          aria-label="历史记录"
          @click="sidebarOpen = !sidebarOpen"
        >
          <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <line x1="3" y1="6" x2="21" y2="6" /><line x1="3" y1="12" x2="15" y2="12" /><line x1="3" y1="18" x2="21" y2="18" />
          </svg>
        </button>
        <div class="w-8 h-8 sm:w-9 sm:h-9 rounded-xl bg-gradient-brand flex items-center justify-center shadow-lg shadow-primary-500/20">
          <svg class="w-4 h-4 sm:w-5 sm:h-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.2-1 .7L2.6 10.5c-.2.5.2.9.7 1l4.3.9 1.5 4.9c.1.5.6.7 1 .5l3.8-2.1 2.1 3.8c.2.4.7.6 1.1.4l1.6-.8c.5-.2.6-.8.4-1.2l-2.1-3.8Z" />
          </svg>
        </div>
        <div>
          <h1 class="text-base sm:text-lg font-bold text-white leading-tight">AI 旅行助手</h1>
          <p class="text-[10px] sm:text-xs text-slate-500 leading-tight hidden sm:block">智能规划，轻松出行</p>
        </div>
      </div>
      <div class="flex items-center gap-2">
        <button
          v-if="hasConversation"
          class="px-3 py-1.5 text-xs rounded-lg border border-surface-600 text-slate-400
                 hover:text-white hover:border-surface-500 hover:bg-surface-700/50
                 transition-all duration-200 focus-visible:ring-2 focus-visible:ring-primary-400"
          aria-label="开始新行程"
          @click="reset"
        >
          <span class="hidden sm:inline">+ 新行程</span>
          <span class="sm:hidden">+ 新</span>
        </button>
      </div>
    </header>

    <!-- 聊天区域 -->
    <main ref="chatArea" class="flex-1 overflow-y-auto scroll-smooth relative">
      <!-- 空态 -->
      <WelcomeScreen v-if="!hasConversation && !isLoading" @send="handleSend" />

      <!-- 消息列表（TransitionGroup 动画） -->
      <TransitionGroup
        v-if="hasConversation"
        name="message-list"
        tag="div"
        class="max-w-3xl mx-auto py-4 sm:py-6"
      >
        <ChatMessage
          v-for="msg in messages"
          :key="msg.id"
          :message="msg"
        />
      </TransitionGroup>

      <!-- 滚动到底部按钮 -->
      <Transition name="fade-up">
        <button
          v-if="showScrollButton"
          class="scroll-to-bottom-btn absolute bottom-4 right-4 sm:right-6 w-11 h-11 rounded-full
                 bg-surface-700/90 backdrop-blur-md border border-surface-600/50
                 text-slate-300 hover:text-white hover:bg-surface-600
                 shadow-lg shadow-black/30 hover:shadow-xl hover:shadow-black/40
                 transition-all duration-300 flex items-center justify-center
                 focus-visible:ring-2 focus-visible:ring-primary-400 z-10"
          aria-label="滚动到底部"
          @click="scrollToBottom"
        >
          <svg class="w-5 h-5 animate-float" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </button>
      </Transition>
    </main>

    <!-- 输入区 -->
    <ChatInput :disabled="isLoading" @send="handleSend" />
  </div>
</template>
