import type { TripPlanResponse, ModifyTripResponse, SSEChatEvent } from '@/types'

const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

/**
 * 从错误响应中提取用户可读的错误消息
 * 支持后端统一错误格式: {"success": false, "error": {"code": "...", "message": "..."}}
 * 以及 FastAPI 默认格式: {"detail": "..."}
 */
async function extractErrorMessage(res: Response): Promise<string> {
  try {
    const body = await res.json()
    // 统一错误格式: error.message
    if (body.error?.message) return body.error.message
    // 统一错误格式: error.code + message
    if (body.error?.code) return `[${body.error.code}] ${body.message || ''}`
    // FastAPI 默认格式
    if (body.detail) return body.detail
    return `HTTP ${res.status}`
  } catch {
    return `HTTP ${res.status}`
  }
}

/**
 * SSE 流式生成旅行计划 — 用 fetch + ReadableStream 消费事件流
 */
export function streamTripPlan(
  request: Record<string, any>,
  onEvent: (event: SSEChatEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const controller = new AbortController()
    const timeout = setTimeout(() => {
      controller.abort()
      reject(new Error('请求超时，请检查后端服务是否运行'))
    }, 120000) // 2分钟超时

    const abortSignal = signal || controller.signal

    fetch(`${BASE}/api/trip/plan/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
      signal: abortSignal,
    })
      .then(async (response) => {
        clearTimeout(timeout)
        if (!response.ok) {
          const msg = await extractErrorMessage(response)
          throw new Error(msg)
        }

        const reader = response.body!.getReader()
        const decoder = new TextDecoder()
        let buffer = ''

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })

          // 按 \n\n 分割完整的 SSE 消息
          const parts = buffer.split('\n\n')
          buffer = parts.pop() || ''

          for (const part of parts) {
            const trimmed = part.trim()
            if (!trimmed || !trimmed.startsWith('data: ')) continue

            const raw = trimmed.slice(6) // 去掉 "data: " 前缀
            try {
              const parsed = JSON.parse(raw)
              const eventType = parsed.type
              if (!eventType) continue
              // result 类型的 data 字段是嵌套的行程数据，展开
              const payload = eventType === 'result' ? (parsed.data || parsed) : parsed
              onEvent({ type: eventType as SSEChatEvent['type'], data: payload })
            } catch {
              // 忽略无法解析的行（如心跳 ping 文本）
            }
          }
        }

        onEvent({ type: 'done', data: {} })
        resolve()
      })
      .catch((err) => {
        clearTimeout(timeout)
        if (err.name !== 'AbortError') reject(err)
      })
  })
}

/**
 * 修改已有行程
 */
export async function modifyTrip(
  threadId: string,
  modifyRequest: string,
  userId?: string,
): Promise<ModifyTripResponse> {
  const body: Record<string, any> = { thread_id: threadId, modify_request: modifyRequest }
  if (userId) body.user_id = userId
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 120000)

  try {
    const res = await fetch(`${BASE}/api/trip/modify`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: controller.signal,
    })
    clearTimeout(timeout)
    if (!res.ok) {
      const msg = await extractErrorMessage(res)
      throw new Error(msg)
    }
    return res.json()
  } catch (err: any) {
    clearTimeout(timeout)
    if (err.name === 'AbortError') throw new Error('修改请求超时')
    throw err
  }
}

/**
 * 非流式生成（用于简单场景）
 */
export async function generatePlan(request: Record<string, any>): Promise<TripPlanResponse> {
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 120000)

  try {
    const res = await fetch(`${BASE}/api/trip/plan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
      signal: controller.signal,
    })
    clearTimeout(timeout)
    if (!res.ok) {
      const msg = await extractErrorMessage(res)
      throw new Error(msg)
    }
    return res.json()
  } catch (err: any) {
    clearTimeout(timeout)
    if (err.name === 'AbortError') throw new Error('规划请求超时')
    throw err
  }
}

/**
 * 健康检查
 */
export async function healthCheck(): Promise<any> {
  const res = await fetch(`${BASE}/api/trip/health`)
  return res.json()
}

// ============ 历史行程 API ============

export interface HistoryItem {
  id: string
  thread_id: string
  city: string
  start_date: string
  end_date: string
  days: number
  trip_plan: any
  created_at: string
  updated_at: string
}

/**
 * 保存行程到历史记录
 */
export async function saveHistory(threadId: string, tripPlan: any): Promise<void> {
  await fetch(`${BASE}/api/history`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ thread_id: threadId, trip_plan: tripPlan }),
  })
}

/**
 * 获取所有历史行程
 */
export async function getHistory(): Promise<HistoryItem[]> {
  const res = await fetch(`${BASE}/api/history`)
  if (!res.ok) return []
  const data = await res.json()
  return data.data || []
}

/**
 * 删除历史行程
 */
export async function deleteHistory(tripId: string): Promise<boolean> {
  const res = await fetch(`${BASE}/api/history/${tripId}`, { method: 'DELETE' })
  return res.ok
}

// ============ 景点详情 API ============

export interface AttractionDetail {
  name: string
  city: string
  open_time: string
  ticket_price: string
  address: string
  transportation: string
  phone: string
  rating: string
  description: string
  images: string[]
  reviews: { title: string; content: string; source: string }[]
  tips: string[]
}

export interface AttractionDetailResponse {
  success: boolean
  data: AttractionDetail
}

export async function getAttractionDetail(name: string, city: string): Promise<AttractionDetailResponse> {
  const params = new URLSearchParams({ name, city })
  const res = await fetch(`${BASE}/api/attraction/detail?${params}`)
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || '加载失败')
  }
  return res.json()
}
