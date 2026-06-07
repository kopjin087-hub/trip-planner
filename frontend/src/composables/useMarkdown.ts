import { computed, type ComputedRef } from 'vue'
import MarkdownIt from 'markdown-it'

/**
 * 初始化 markdown-it 实例
 * 配置：禁用HTML标签（安全）、启用链接识别、启用排版优化
 */
const md = new MarkdownIt({
  html: false,
  linkify: true,
  typographer: true,
  breaks: true,
})

/**
 * 覆写默认链接渲染规则：
 * - 所有链接在新标签页打开
 * - 添加 rel="noopener noreferrer" 防止安全风险
 * - 添加 CSS 类以便样式化
 */
const defaultLinkRender =
  md.renderer.rules.link_open ||
  function (tokens, idx, options, _env, self) {
    return self.renderToken(tokens, idx, options)
  }

md.renderer.rules.link_open = function (tokens, idx, options, env, self) {
  tokens[idx].attrSet('target', '_blank')
  tokens[idx].attrSet('rel', 'noopener noreferrer')
  tokens[idx].attrSet('class', 'prose-link')
  return defaultLinkRender(tokens, idx, options, env, self)
}

/**
 * 将 Markdown 文本渲染为 HTML
 */
export function renderMarkdown(text: string): string {
  if (!text) return ''
  return md.render(text)
}

/**
 * 响应式 Markdown 渲染组合式函数
 * 返回一个 computed ref，自动将 markdown 文本转为 HTML
 *
 * @param text - 返回 markdown 字符串的 getter 函数或 ref
 * @returns ComputedRef<string> — 渲染后的 HTML 字符串
 */
export function useMarkdown(
  text: () => string
): ComputedRef<string> {
  return computed(() => renderMarkdown(text()))
}
