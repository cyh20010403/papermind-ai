<template>
  <div class="markdown-body" v-html="renderedHTML" />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { marked } from 'marked'
import { markedHighlight } from 'marked-highlight'
import hljs from 'highlight.js'

const props = defineProps<{
  content: string
}>()

/** 配置 marked (带代码高亮) */
marked.use(
  markedHighlight({
    langPrefix: 'hljs language-',
    highlight(code: string, lang: string): string {
      if (lang && hljs.getLanguage(lang)) {
        try {
          return hljs.highlight(code, { language: lang }).value
        } catch { /* fall through */ }
      }
      try {
        return hljs.highlightAuto(code).value
      } catch {
        return code
      }
    },
  }),
  { gfm: true, breaks: true }
)

/** 渲染 Markdown (替换 [citation:N] 为高亮样式) */
const renderedHTML = computed(() => {
  if (!props.content) return ''

  // 预处理: 将 [citation:N] 替换为带标记的 HTML
  const withCitations = props.content.replace(
    /\[citation:(\d+)\]/g,
    '<span class="citation">[$1]</span>'
  )

  return marked.parse(withCitations) as string
})
</script>
