<script setup lang="ts">
import { watch, onMounted, onUnmounted } from 'vue'

const props = withDefaults(
  defineProps<{
    open: boolean
    title?: string
    size?: 'sm' | 'md' | 'lg' | 'xl'
  }>(),
  { title: '', size: 'lg' }
)

const emit = defineEmits<{ close: [] }>()

const sizeClasses: Record<string, string> = {
  sm: 'max-w-sm',
  md: 'max-w-lg',
  lg: 'max-w-3xl',
  xl: 'max-w-5xl',
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.open) emit('close')
}

watch(() => props.open, (val) => {
  document.body.style.overflow = val ? 'hidden' : ''
})

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div
        v-if="open"
        class="fixed inset-0 z-50 flex items-center justify-center p-4"
        @click.self="emit('close')"
      >
        <!-- 背景模糊遮罩 -->
        <div class="absolute inset-0 bg-black/60 backdrop-blur-sm" />

        <!-- 模态框 -->
        <div
          :class="[sizeClasses[size], 'relative w-full']"
          class="bg-surface-800/95 backdrop-blur-xl border border-surface-600/50
                 rounded-2xl shadow-2xl shadow-black/50 max-h-[90vh] flex flex-col"
        >
          <!-- 头部 -->
          <div
            v-if="title || $slots.header"
            class="shrink-0 flex items-center justify-between px-5 py-4 border-b border-surface-600/30"
          >
            <slot name="header">
              <h2 class="text-lg font-semibold text-white">{{ title }}</h2>
            </slot>
            <button
              class="p-1.5 rounded-xl text-slate-400 hover:text-white hover:bg-surface-600/50
                     transition-colors ml-3"
              @click="emit('close')"
              aria-label="关闭"
            >
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>

          <!-- 内容 -->
          <div class="flex-1 overflow-y-auto px-5 py-4">
            <slot />
          </div>

          <!-- 底部 -->
          <div v-if="$slots.footer" class="shrink-0 px-5 py-3 border-t border-surface-600/30">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.modal-enter-active {
  transition: opacity 0.25s ease;
}
.modal-enter-active > :last-child {
  transition: transform 0.3s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.3s ease;
}
.modal-leave-active {
  transition: opacity 0.2s ease;
}
.modal-leave-active > :last-child {
  transition: transform 0.2s ease-in, opacity 0.2s ease;
}
.modal-enter-from {
  opacity: 0;
}
.modal-enter-from > :last-child {
  transform: scale(0.95) translateY(10px);
  opacity: 0;
}
.modal-leave-to {
  opacity: 0;
}
.modal-leave-to > :last-child {
  transform: scale(0.95) translateY(10px);
  opacity: 0;
}
</style>
