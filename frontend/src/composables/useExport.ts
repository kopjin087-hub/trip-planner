/**
 * 导出功能组合式函数
 * 支持将行程卡片导出为图片（PNG）和 PDF
 * 使用原生浏览器 API，无额外依赖
 */

/**
 * 将 DOM 元素导出为 PNG 图片并触发下载
 *
 * @param element - 要导出的 DOM 元素
 * @param filename - 下载文件名（不含扩展名）
 */
export async function exportAsImage(
  element: HTMLElement,
  filename: string = 'trip-plan'
): Promise<void> {
  try {
    // 克隆元素以便修改（隐藏不希望导出的部分）
    const clone = element.cloneNode(true) as HTMLElement
    const container = document.createElement('div')
    container.style.position = 'absolute'
    container.style.left = '-9999px'
    container.style.top = '0'
    container.style.width = element.offsetWidth + 'px'
    container.style.backgroundColor = '#0a0a1a'
    container.style.color = '#e2e8f0'
    container.style.padding = '16px'
    container.style.fontFamily = "'Inter', system-ui, sans-serif"
    container.appendChild(clone)
    document.body.appendChild(container)

    // 使用 html-to-image 方法：将 DOM 序列化为 SVG foreignObject
    const serializer = new XMLSerializer()
    const svgString = `
      <svg xmlns="http://www.w3.org/2000/svg" width="${container.offsetWidth}" height="${container.offsetHeight}">
        <foreignObject width="100%" height="100%">
          <div xmlns="http://www.w3.org/1999/xhtml" style="font-family: 'Inter', system-ui, sans-serif;">
            ${container.innerHTML}
          </div>
        </foreignObject>
      </svg>
    `

    const blob = new Blob([svgString], { type: 'image/svg+xml;charset=utf-8' })
    const url = URL.createObjectURL(blob)

    const canvas = document.createElement('canvas')
    const scale = 2 // 2x 分辨率
    canvas.width = container.offsetWidth * scale
    canvas.height = container.offsetHeight * scale

    const ctx = canvas.getContext('2d')
    if (!ctx) throw new Error('无法创建 canvas context')

    ctx.scale(scale, scale)

    const img = new Image()
    await new Promise<void>((resolve, reject) => {
      img.onload = () => {
        ctx.drawImage(img, 0, 0)
        URL.revokeObjectURL(url)
        document.body.removeChild(container)
        resolve()
      }
      img.onerror = () => {
        URL.revokeObjectURL(url)
        document.body.removeChild(container)
        reject(new Error('图片加载失败'))
      }
      img.src = url
    })

    // 触发下载
    canvas.toBlob((blob) => {
      if (!blob) return
      const downloadUrl = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = downloadUrl
      a.download = `${filename}.png`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(downloadUrl)
    }, 'image/png')
  } catch (error) {
    console.error('导出图片失败:', error)
    throw error
  }
}

/**
 * 导出为 PDF（通过浏览器打印功能）
 * 用户可在打印对话框中选择"另存为 PDF"
 */
export function exportAsPDF(): void {
  window.print()
}

/**
 * 触发行程分享（使用 Web Share API 或降级为复制链接）
 */
export async function shareTrip(title: string, text: string): Promise<void> {
  if (navigator.share) {
    try {
      await navigator.share({ title, text })
    } catch {
      // 用户取消分享
    }
  } else {
    // 降级：复制到剪贴板
    try {
      await navigator.clipboard.writeText(text)
      alert('行程信息已复制到剪贴板')
    } catch {
      alert('分享功能暂不可用')
    }
  }
}

/**
 * 生成格式化的行程文本
 */
export function formatTripText(plan: any): string {
  const lines: string[] = []
  lines.push(`🌟 ${plan.city} ${plan.days?.length || 0}天旅行计划`)
  lines.push(`📅 ${plan.start_date} → ${plan.end_date}`)
  lines.push('')
  plan.days?.forEach((day: any, i: number) => {
    lines.push(`━━━ 第${i + 1}天: ${day.date} ━━━`)
    if (day.hotel) lines.push(`🏨 ${day.hotel.name} (${day.hotel.price_range}/晚)`)
    day.attractions?.forEach((a: any) => {
      lines.push(`  📍 ${a.name} ${a.ticket_price ? `¥${a.ticket_price}` : ''} (${a.visit_duration}分钟)`)
    })
    day.meals?.forEach((m: any) => {
      const mealMap: Record<string, string> = { breakfast: '🥐', lunch: '🍱', dinner: '🍽️', snack: '🍰' }
      lines.push(`  ${mealMap[m.type] || ''} ${m.name} ${m.estimated_cost ? `¥${m.estimated_cost}` : ''}`)
    })
    lines.push('')
  })
  if (plan.budget) {
    lines.push(`💰 预估总费用: ¥${plan.budget.total?.toLocaleString()}`)
  }
  if (plan.overall_suggestions) {
    lines.push(`💡 ${plan.overall_suggestions}`)
  }
  return lines.join('\n')
}

/**
 * 复制行程文本到剪贴板
 */
export async function copyTripText(plan: any): Promise<void> {
  const text = formatTripText(plan)
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    // 降级：使用 textarea
    const ta = document.createElement('textarea')
    ta.value = text
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
  }
}

/**
 * 生成分享链接（base64编码行程数据）
 */
export function generateShareLink(plan: any): string {
  const json = JSON.stringify({ city: plan.city, days: plan.days?.length, date: plan.start_date } as any)
  const hash = btoa(unescape(encodeURIComponent(json)))
  const url = new URL(window.location.href)
  url.searchParams.set('share', hash)
  return url.toString()
}
