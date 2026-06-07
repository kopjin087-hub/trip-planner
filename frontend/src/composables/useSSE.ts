import { ref, onUnmounted } from 'vue'
import { fetchEventSource } from '@microsoft/fetch-event-source'
import type { SSEChatEvent } from '@/types'

const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export function useSSE() {
  const isStreaming = ref(false)
  const streamText = ref('')
  const streamStatus = ref('')
  const streamError = ref('')
  const streamResult = ref<any>(null)
  let abortCtrl: AbortController | null = null

  function start(request: Record<string, any>) {
    stop()
    isStreaming.value = true
    streamText.value = ''
    streamStatus.value = '正在连接...'
    streamError.value = ''
    streamResult.value = null
    abortCtrl = new AbortController()

    fetchEventSource(`${BASE}/api/trip/plan/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
      signal: abortCtrl.signal,
      openWhenHidden: true,

      onopen(response) {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`)
        }
      },

      onmessage(event) {
        if (!event.data) return
        try {
          const data = JSON.parse(event.data)
          // result 类型展开嵌套的 data 字段
          const payload = data.type === 'result' ? (data.data || data) : data
          const evt: SSEChatEvent = { type: data.type || 'chunk', data: payload }

          switch (evt.type) {
            case 'status':
              if (evt.data?.status === 'started') {
                const node = evt.data?.node
                const labels: Record<string, string> = {
                  start: '开始规划...',
                  attraction: '正在搜索景点...',
                  weather: '正在查询天气...',
                  hotel: '正在搜索酒店...',
                  planner: '正在生成行程...',
                }
                streamStatus.value = labels[node] || `${node} 开始`
              }
              break

            case 'chunk':
              streamText.value += evt.data?.content || ''
              break

            case 'result':
              streamResult.value = payload
              streamStatus.value = '行程已生成'
              break

            case 'error':
              streamError.value = evt.data?.message || '未知错误'
              break

            case 'done':
              isStreaming.value = false
              break
          }
        } catch {
          // ping 包或无法解析的数据，忽略
        }
      },

      onerror(err) {
        streamError.value = err.message || 'SSE连接失败'
        isStreaming.value = false
        throw err // 停止重连
      },
    })
  }

  function stop() {
    if (abortCtrl) {
      abortCtrl.abort()
      abortCtrl = null
    }
    isStreaming.value = false
  }

  function reset() {
    stop()
    streamText.value = ''
    streamStatus.value = ''
    streamError.value = ''
    streamResult.value = null
  }

  onUnmounted(stop)

  return { isStreaming, streamText, streamStatus, streamError, streamResult, start, stop, reset }
}
