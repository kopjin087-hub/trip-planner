import { ref, computed, watch, nextTick } from 'vue'
import { useSSE } from './useSSE'
import { useUserId } from './useUserId'
import { generatePlan, modifyTrip, saveHistory } from '@/services/api'
import type { HistoryItem } from '@/services/api'
import type { ChatMessage, TripPlan } from '@/types'
import { cacheTrip } from './useOfflineCache'

const STORED_THREAD_KEY = 'trip_planner_thread_id'

function extractParams(text: string): Record<string, any> {
  const cityMatch = text.match(/北京|上海|广州|深圳|杭州|成都|重庆|西安|南京|武汉|长沙|厦门|青岛|大理|丽江|三亚|拉萨/)
  const daysMatch = text.match(/(\d+)\s*天/)
  const prefMap: Record<string, string> = {
    历史: '历史文化', 文化: '历史文化', 博物馆: '历史文化',
    自然: '自然风光', 风景: '自然风光', 山水: '自然风光',
    美食: '美食', 吃: '美食', 小吃: '美食',
    购物: '购物', 买: '购物',
    休闲: '休闲', 放松: '休闲', 度假: '休闲',
  }
  const prefs: string[] = []
  for (const [kw, pref] of Object.entries(prefMap)) {
    if (text.includes(kw) && !prefs.includes(pref)) prefs.push(pref)
  }
  const today = new Date()
  const start = new Date(today.getTime() + 86400000)
  const df = (d: Date) => d.toISOString().slice(0, 10)
  const days = daysMatch ? parseInt(daysMatch[1]) : 2
  const end = new Date(start.getTime() + (days - 1) * 86400000)
  return {
    city: cityMatch ? cityMatch[0] : '北京',
    start_date: df(start),
    end_date: df(end),
    travel_days: days,
    transportation: '公共交通',
    accommodation: '经济型酒店',
    preferences: prefs.length > 0 ? prefs : ['历史文化'],
    free_text_input: text,
  }
}

const SSE_TIMEOUT = 5000 // SSE 连接超时 5 秒

export function useChat() {
  const messages = ref<ChatMessage[]>([])
  // threadId 持久化到 localStorage，防止页面刷新丢失
  const threadId = ref<string | null>(localStorage.getItem(STORED_THREAD_KEY))
  const isLoading = ref(false)
  const userId = useUserId()
  const { isStreaming, streamText, streamStatus, streamError, streamResult, start: startSSE, stop: stopSSE, reset: resetSSE } = useSSE()

  const hasConversation = computed(() => messages.value.length > 0)

  /** 持久化 threadId 到 localStorage */
  function persistThreadId(val: string | null) {
    if (val) localStorage.setItem(STORED_THREAD_KEY, val)
    else localStorage.removeItem(STORED_THREAD_KEY)
  }

  function addMessage(role: ChatMessage['role'], content: string, extra?: Partial<ChatMessage>): number {
    const msg: ChatMessage = { id: crypto.randomUUID(), role, content, timestamp: Date.now(), ...extra }
    const idx = messages.value.length
    messages.value.push(msg)
    return idx
  }

  function updateMessage(idx: number, updates: Partial<ChatMessage>) {
    const old = messages.value[idx] as ChatMessage
    messages.value.splice(idx, 1, { ...old, ...updates })
  }

  /** SSE 流式生成（成功返回 true，失败返回 false） */
  function startStreamPlan(params: Record<string, any>, idx: number): Promise<boolean> {
    return new Promise((resolve) => {
      let resolved = false
      const timeout = setTimeout(() => {
        if (!resolved) {
          resolved = true
          stopSSE()
          resolve(false)
        }
      }, SSE_TIMEOUT)

      // 实时更新打字机文本
      const stopWatch = watch(
        [streamStatus, streamText],
        () => {
          if (streamStatus.value) updateMessage(idx, { status: streamStatus.value })
          if (streamText.value) updateMessage(idx, { content: streamText.value })
        },
        { immediate: true }
      )

      // 监听流结束
      const stopDoneWatch = watch(isStreaming, (v) => {
        if (v) return
        clearTimeout(timeout)
        stopWatch()
        stopDoneWatch()
        if (resolved) return
        resolved = true

        if (streamResult.value) {
          const plan = streamResult.value as TripPlan & { thread_id?: string }
          updateMessage(idx, {
            isStreaming: false,
            tripPlan: plan,
            content: streamText.value || `已为你规划好${plan.city}${plan.days.length}天行程：`,
            status: '规划完成',
          })
          if (plan.thread_id) {
            threadId.value = plan.thread_id
            persistThreadId(plan.thread_id)
            // 异步保存到历史记录
            saveHistory(plan.thread_id, plan).catch(() => {})
            cacheTrip({ id: plan.thread_id, trip_plan: plan, city: plan.city, created_at: new Date().toISOString() }).catch(() => {})
          }
          resolve(true)
        } else if (streamError.value) {
          resolve(false)
        } else {
          resolve(false)
        }
      })

      startSSE(params)
    })
  }

  /** 同步降级 */
  async function fallbackPlan(params: Record<string, any>, idx: number) {
    updateMessage(idx, { status: 'SSE连接失败，使用同步模式...' })
    try {
      const res = await generatePlan(params)
      if (res.success && res.data) {
        const plan = res.data as TripPlan
        updateMessage(idx, {
          isStreaming: false,
          tripPlan: plan,
          content: `已为你规划好${plan.city}${plan.days.length}天行程：`,
          status: '规划完成',
        })
        if (res.thread_id) {
          threadId.value = res.thread_id
          persistThreadId(res.thread_id)
          saveHistory(res.thread_id, plan).catch(() => {})
          cacheTrip({ id: res.thread_id, trip_plan: plan, city: plan.city, created_at: new Date().toISOString() }).catch(() => {})
        }
      } else {
        updateMessage(idx, { isStreaming: false, content: res.message || '规划失败', status: '规划失败' })
      }
    } catch (e: any) {
      updateMessage(idx, { isStreaming: false, content: `规划失败：${e.message || '网络错误'}`, status: '出错' })
    }
  }

  async function sendMessage(text: string) {
    if (!text.trim() || isLoading.value) return
    addMessage('user', text)
    isLoading.value = true

    if (threadId.value) {
      const idx = addMessage('assistant', '', { isStreaming: true, status: '正在修改行程...' })
      try {
        const res = await modifyTrip(threadId.value, text, userId)
        if (res.success && res.data) {
          updateMessage(idx, {
            isStreaming: false,
            tripPlan: res.data as TripPlan,
            content: `已修改（第${res.conversation_round}轮）`,
            status: '修改完成',
          })
          // 剩余轮数警告
          if (res.remaining_rounds <= 2 && res.remaining_rounds > 0) {
            addMessage('system', `💡 你还可以修改 ${res.remaining_rounds} 次。达到上限后需要重新生成行程计划。`)
          } else if (res.remaining_rounds === 0) {
            addMessage('system', '⚠️ 已达到最大修改次数上限。如需继续修改，请点击"新行程"重新生成计划。')
          }
        } else {
          updateMessage(idx, { isStreaming: false, content: res.message || '修改失败', status: '修改失败' })
        }
      } catch (e: any) {
        updateMessage(idx, { isStreaming: false, content: `修改失败：${e.message}`, status: '出错' })
      } finally {
        isLoading.value = false
      }
    } else {
      const params = { ...extractParams(text), user_id: userId }
      const idx = addMessage('assistant', '', { isStreaming: true, status: '正在连接...' })

      // SSE 优先
      const sseOk = await startStreamPlan(params, idx)
      if (!sseOk) {
        // 同步降级
        resetSSE()
        await fallbackPlan(params, idx)
      }
      isLoading.value = false
      await nextTick()
    }
  }

  function reset() {
    stopSSE()
    resetSSE()
    messages.value = []
    threadId.value = null
    persistThreadId(null)
    isLoading.value = false
  }

  function loadHistoryTrip(item: HistoryItem) {
    // 先重置当前对话
    stopSSE()
    resetSSE()
    messages.value = []
    isLoading.value = false
    // 恢复 threadId
    threadId.value = item.thread_id
    persistThreadId(item.thread_id)
    // 直接显示行程卡片
    addMessage('assistant', `已加载 ${item.city} ${item.days}天历史行程`, {
      isStreaming: false,
      tripPlan: item.trip_plan as TripPlan,
      status: '历史行程（可继续修改）',
    })
  }

  return { messages, threadId, isLoading, hasConversation, sendMessage, reset, loadHistoryTrip }
}
