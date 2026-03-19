/**
 * 微信公众号兼容的 Markdown 渲染器（marked v14）
 * 策略：用 Marked 实例生成标准 HTML，再后处理注入内联 style（微信不支持外部 CSS）
 */
import { Marked } from 'marked'

// ─── 主题配置 ────────────────────────────────────────────────────────────────

const THEMES = {
  wechat: {
    name: '微信默认',
    h: (d) => `font-size:${['22px','20px','18px','16px','15px','14px'][d-1]||'15px'};font-weight:bold;margin:1.2em 0 0.6em;color:#1a1a1a;${d<=2?'border-bottom:2px solid #e4e7ed;padding-bottom:6px;':''}`,
    p:  'font-size:15px;line-height:1.75;color:#333;margin:0 0 1em;',
    strong: 'font-weight:bold;',
    em: 'font-style:italic;',
    ul: 'padding-left:1.5em;margin:0 0 1em;',
    ol: 'padding-left:1.5em;margin:0 0 1em;',
    li: 'font-size:15px;line-height:1.75;color:#333;margin-bottom:4px;',
    blockquote: 'border-left:4px solid #dcdfe6;background:#f5f7fa;margin:1em 0;padding:8px 12px;color:#606266;',
    pre: 'background:#282c34;color:#abb2bf;padding:12px 16px;border-radius:4px;overflow-x:auto;font-size:13px;line-height:1.6;margin:0 0 1em;',
    codespan: 'background:#f0f2f5;padding:2px 5px;border-radius:3px;font-size:13px;color:#e6a817;',
    table: 'border-collapse:collapse;width:100%;margin:0 0 1em;font-size:14px;',
    th: 'border:1px solid #dcdfe6;padding:8px 12px;background:#f5f7fa;font-weight:bold;',
    td: 'border:1px solid #dcdfe6;padding:8px 12px;',
    img: 'width:100%;display:block;margin:8px auto;border-radius:4px;',
    a: 'color:#576b95;text-decoration:none;',
    hr: 'border:none;border-top:1px solid #e4e7ed;margin:1.5em 0;',
  },
  juejin: {
    name: '掘金',
    h: (d) => `font-size:${['24px','20px','18px','16px','15px','14px'][d-1]||'15px'};font-weight:bold;margin:1.2em 0 0.6em;color:#1d2129;${d===1?'border-bottom:2px solid #1e80ff;padding-bottom:6px;':d===2?'border-left:4px solid #1e80ff;padding-left:8px;':''}`,
    p:  'font-size:15px;line-height:1.75;color:#252933;margin:0 0 1em;',
    strong: 'font-weight:bold;color:#1e80ff;',
    em: 'font-style:italic;color:#8a919f;',
    ul: 'padding-left:1.5em;margin:0 0 1em;',
    ol: 'padding-left:1.5em;margin:0 0 1em;',
    li: 'font-size:15px;line-height:1.75;color:#252933;margin-bottom:4px;',
    blockquote: 'border-left:4px solid #1e80ff;background:#f2f8ff;margin:1em 0;padding:8px 12px;color:#8a919f;',
    pre: 'background:#1e1e1e;color:#d4d4d4;padding:12px 16px;border-radius:6px;overflow-x:auto;font-size:13px;line-height:1.6;margin:0 0 1em;',
    codespan: 'background:#f2f3f5;padding:2px 5px;border-radius:3px;font-size:13px;color:#e92754;',
    table: 'border-collapse:collapse;width:100%;margin:0 0 1em;font-size:14px;',
    th: 'border:1px solid #dcdfe6;padding:8px 12px;background:#1e80ff;color:#fff;font-weight:bold;',
    td: 'border:1px solid #dcdfe6;padding:8px 12px;',
    img: 'width:100%;display:block;margin:8px auto;border-radius:6px;',
    a: 'color:#1e80ff;text-decoration:none;',
    hr: 'border:none;border-top:2px solid #1e80ff;margin:1.5em 0;',
  },
  vue: {
    name: 'Vue 风格',
    h: (d) => `font-size:${['22px','20px','18px','16px','15px','14px'][d-1]||'15px'};font-weight:bold;margin:1.2em 0 0.6em;color:#2c3e50;${d<=2?'border-bottom:2px solid #42b883;padding-bottom:6px;':''}`,
    p:  'font-size:15px;line-height:1.75;color:#2c3e50;margin:0 0 1em;',
    strong: 'font-weight:bold;color:#42b883;',
    em: 'font-style:italic;',
    ul: 'padding-left:1.5em;margin:0 0 1em;',
    ol: 'padding-left:1.5em;margin:0 0 1em;',
    li: 'font-size:15px;line-height:1.75;color:#2c3e50;margin-bottom:4px;',
    blockquote: 'border-left:4px solid #42b883;background:#f3fdf7;margin:1em 0;padding:8px 12px;color:#546e7a;',
    pre: 'background:#2c3e50;color:#cce5ff;padding:12px 16px;border-radius:4px;overflow-x:auto;font-size:13px;line-height:1.6;margin:0 0 1em;',
    codespan: 'background:#f6f6f6;padding:2px 5px;border-radius:3px;font-size:13px;color:#e96900;',
    table: 'border-collapse:collapse;width:100%;margin:0 0 1em;font-size:14px;',
    th: 'border:1px solid #b2dfdb;padding:8px 12px;background:#42b883;color:#fff;font-weight:bold;',
    td: 'border:1px solid #b2dfdb;padding:8px 12px;',
    img: 'width:100%;display:block;margin:8px auto;border-radius:4px;',
    a: 'color:#42b883;text-decoration:none;',
    hr: 'border:none;border-top:1px solid #42b883;margin:1.5em 0;',
  },
  minimal: {
    name: '简约黑',
    h: (d) => `font-size:${['26px','22px','19px','17px','16px','14px'][d-1]||'15px'};font-weight:900;margin:1.5em 0 0.5em;color:#000;`,
    p:  'font-size:16px;line-height:2.0;color:#333;margin:0 0 1.2em;',
    strong: 'font-weight:900;color:#e74c3c;',
    em: 'font-style:italic;color:#555;',
    ul: 'padding-left:1.5em;margin:0 0 1em;',
    ol: 'padding-left:1.5em;margin:0 0 1em;',
    li: 'font-size:16px;line-height:2.0;color:#333;margin-bottom:4px;',
    blockquote: 'border-left:3px solid #000;margin:1em 0;padding:8px 12px;color:#666;background:#fafafa;',
    pre: 'background:#f4f4f4;color:#333;padding:12px 16px;border-radius:4px;overflow-x:auto;font-size:13px;line-height:1.6;margin:0 0 1em;',
    codespan: 'background:#f4f4f4;padding:2px 5px;border-radius:3px;font-size:13px;color:#666;',
    table: 'border-collapse:collapse;width:100%;margin:0 0 1em;font-size:15px;',
    th: 'border:2px solid #000;padding:8px 12px;background:#000;color:#fff;font-weight:bold;',
    td: 'border:1px solid #ccc;padding:8px 12px;',
    img: 'width:100%;display:block;margin:8px auto;',
    a: 'color:#333;text-decoration:underline;',
    hr: 'border:none;border-top:2px solid #000;margin:1.5em 0;',
  },
}

export const THEME_OPTIONS = Object.entries(THEMES).map(([value, t]) => ({ value, label: t.name }))

// ─── 样式注入（后处理 HTML 字符串）─────────────────────────────────────────────

function injectStyles(html, s) {
  return html
    // headings h1-h6 (handle optional attributes, e.g. id= from some marked versions)
    .replace(/<h([1-6])(\s[^>]*)?>/g, (_, d) => `<h${d} style="${s.h(Number(d))}">`)
    // paragraph
    .replace(/<p>/g, `<p style="${s.p}">`)
    // strong / em
    .replace(/<strong>/g, `<strong style="${s.strong}">`)
    .replace(/<em>/g, `<em style="${s.em}">`)
    // lists
    .replace(/<ul>/g, `<ul style="${s.ul}">`)
    .replace(/<ol>/g, `<ol style="${s.ol}">`)
    .replace(/<li>/g, `<li style="${s.li}">`)
    // blockquote
    .replace(/<blockquote>/g, `<blockquote style="${s.blockquote}">`)
    // code block (pre > code) — process as unit to avoid double-styling
    .replace(/<pre><code[^>]*>([\s\S]*?)<\/code><\/pre>/g,
      (_, content) => `<pre style="${s.pre}"><code>${content}</code></pre>`)
    // inline code (remaining <code> tags are inline)
    .replace(/<code>/g, `<code style="${s.codespan}">`)
    // table wrapper — wrap in scrollable div, then style inner elements
    .replace(/<table>/g,
      `<div style="overflow-x:auto;margin:0 0 1em;"><table style="${s.table}">`)
    .replace(/<\/table>/g, '</table></div>')
    .replace(/<th(?:\s+style="text-align:([^"]*)")?>/g,
      (_, align) => `<th style="${s.th}${align ? `text-align:${align};` : ''}">`)
    .replace(/<td(?:\s+style="text-align:([^"]*)")?>/g,
      (_, align) => `<td style="${s.td}${align ? `text-align:${align};` : ''}">`)
    // image
    .replace(/<img /g, `<img style="${s.img}" `)
    // link
    .replace(/<a href=/g, `<a style="${s.a}" href=`)
    // hr (void element, handle both <hr> and <hr />)
    .replace(/<hr\s*\/?>/g, `<hr style="${s.hr}">`)
}

// ─── Marked 实例（无自定义 renderer，依赖后处理）─────────────────────────────

const _markedInstance = new Marked({ breaks: true, gfm: true })

// ─── 导出 API ─────────────────────────────────────────────────────────────────

/**
 * 将含 {{IMG_N}} 占位符的 Markdown 渲染为带内联样式的 HTML
 * @param {string} markdown
 * @param {object} imageMapping  { IMG_1: '/uploads/...', ... }
 * @param {string} theme  'wechat' | 'juejin' | 'vue' | 'minimal'
 */
export function renderWechatMarkdown(markdown, imageMapping = {}, theme = 'wechat') {
  // 1. 替换图片占位符
  const md = markdown.replace(/\{\{(IMG_\d+)\}\}/g, (_, key) => {
    const url = imageMapping[key]
    return url ? `![${key}](${url})` : `> ⚠️ 图片 ${key} 未找到`
  })
  // 2. 解析 Markdown → HTML
  const rawHtml = _markedInstance.parse(md)
  // 3. 注入内联样式
  const styles = THEMES[theme] || THEMES.wechat
  return injectStyles(rawHtml, styles)
}

/**
 * 简单 Markdown 解析（不注入微信样式），用于规整工作台的识别内容展示
 */
export function parseMarkdown(text) {
  return _markedInstance.parse(text || '')
}
