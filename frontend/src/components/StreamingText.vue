<script setup lang="ts">
import { computed } from 'vue'
import { renderMarkdown } from '@/composables/useMarkdown'

const props = defineProps<{ text: string }>()

const renderedHtml = computed(() => renderMarkdown(props.text))
</script>

<template>
  <div class="streaming-content">
    <div class="prose-chat" v-html="renderedHtml" />
    <span class="streaming-cursor" />
  </div>
</template>

<style scoped>
.streaming-content {
  display: inline;
}

.streaming-cursor {
  display: inline-block;
  width: 0.5em;
  height: 1.1em;
  background: #60a5fa;
  margin-left: 1px;
  vertical-align: text-bottom;
  animation: blink 1s step-end infinite;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}

/* 确保 prose-chat 内的内容行内流式渲染 */
.streaming-content :deep(.prose-chat) {
  display: inline;
}

.streaming-content :deep(.prose-chat p) {
  display: inline;
  margin: 0;
}

.streaming-content :deep(.prose-chat > *) {
  display: inline;
}
</style>
