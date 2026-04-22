<template>
  <div class="markdown-renderer" v-html="renderedContent"></div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { marked } from 'marked'

const props = defineProps<{
  content: string
}>()

const renderedContent = computed(() => {
  if (!props.content) return ''
  
  marked.setOptions({
    breaks: true,
    gfm: true
  })
  
  return marked.parse(props.content) as string
})
</script>

<style scoped>
.markdown-renderer {
  line-height: 1.8;
  color: var(--color-text-1);
}

.markdown-renderer :deep(h1) {
  font-size: 24px;
  font-weight: 600;
  margin: 20px 0 16px 0;
  padding-bottom: 12px;
  border-bottom: 2px solid var(--color-border-2);
}

.markdown-renderer :deep(h2) {
  font-size: 20px;
  font-weight: 600;
  margin: 18px 0 14px 0;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--color-border-2);
}

.markdown-renderer :deep(h3) {
  font-size: 18px;
  font-weight: 600;
  margin: 16px 0 12px 0;
}

.markdown-renderer :deep(h4) {
  font-size: 16px;
  font-weight: 600;
  margin: 14px 0 10px 0;
}

.markdown-renderer :deep(p) {
  margin: 12px 0;
  line-height: 1.8;
}

.markdown-renderer :deep(ul),
.markdown-renderer :deep(ol) {
  margin: 12px 0;
  padding-left: 24px;
}

.markdown-renderer :deep(li) {
  margin: 8px 0;
  line-height: 1.6;
}

.markdown-renderer :deep(code) {
  background-color: var(--color-fill-2);
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 14px;
  color: rgb(var(--primary-6));
}

.markdown-renderer :deep(pre) {
  background-color: var(--color-fill-2);
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 16px 0;
}

.markdown-renderer :deep(pre code) {
  background-color: transparent;
  padding: 0;
  color: var(--color-text-1);
}

.markdown-renderer :deep(blockquote) {
  border-left: 4px solid rgb(var(--primary-6));
  padding-left: 16px;
  margin: 16px 0;
  color: var(--color-text-2);
  background-color: var(--color-fill-1);
  padding: 12px 16px;
  border-radius: 4px;
}

.markdown-renderer :deep(strong) {
  font-weight: 600;
  color: var(--color-text-1);
}

.markdown-renderer :deep(em) {
  font-style: italic;
}

.markdown-renderer :deep(a) {
  color: rgb(var(--primary-6));
  text-decoration: none;
}

.markdown-renderer :deep(a:hover) {
  text-decoration: underline;
}

.markdown-renderer :deep(hr) {
  border: none;
  border-top: 1px solid var(--color-border-2);
  margin: 24px 0;
}

.markdown-renderer :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 16px 0;
}

.markdown-renderer :deep(th),
.markdown-renderer :deep(td) {
  border: 1px solid var(--color-border-2);
  padding: 12px;
  text-align: left;
}

.markdown-renderer :deep(th) {
  background-color: var(--color-fill-1);
  font-weight: 600;
}

.markdown-renderer :deep(tr:hover) {
  background-color: var(--color-fill-1);
}
</style>
