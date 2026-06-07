<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { getHistory, deleteHistory, type HistoryItem } from '@/services/api'

const emit = defineEmits<{ select: [item: HistoryItem] }>()
const props = defineProps<{ open: boolean }>()

const items = ref<HistoryItem[]>([])
const loading = ref(false)
const deleting = ref<string | null>(null)

async function load() {
  loading.value = true
  try {
    items.value = await getHistory()
  } finally {
    loading.value = false
  }
}

async function handleDelete(id: string) {
  if (!confirm('确定要删除这条历史记录吗？')) return
  deleting.value = id
  try {
    await deleteHistory(id)
    items.value = items.value.filter(i => i.id !== id)
  } finally {
    deleting.value = null
  }
}

function handleSelect(item: HistoryItem) {
  emit('select', item)
}

function formatDate(iso: string): string {
  if (!iso) return ''
  const d = new Date(iso)
  const mm = (d.getMonth() + 1).toString().padStart(2, '0')
  const dd = d.getDate().toString().padStart(2, '0')
  const hh = d.getHours().toString().padStart(2, '0')
  const min = d.getMinutes().toString().padStart(2, '0')
  return `${mm}/${dd} ${hh}:${min}`
}

watch(() => props.open, (val) => {
  if (val) load()
})

onMounted(load)
</script>

<template>
  <!-- 遮罩层（移动端） -->
  <Transition name="fade">
    <div
      v-if="open"
      class="fixed inset-0 bg-black/50 z-30 lg:hidden"
      @click="$emit('select', null!) /* 关闭 */"
    />
  </Transition>

  <!-- 侧边栏 -->
  <Transition name="slide">
    <aside
      v-if="open"
      class="fixed left-0 top-0 h-dvh w-80 max-w-[85vw] z-40
             bg-surface-800/95 backdrop-blur-xl border-r border-surface-600/50
             flex flex-col shadow-2xl shadow-black/50"
    >
      <!-- 头部 -->
      <div class="shrink-0 flex items-center justify-between px-4 py-3 border-b border-surface-600/50">
        <h2 class="text-sm font-semibold text-white flex items-center gap-2">
          <svg class="w-4 h-4 text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" />
          </svg>
          历史行程
        </h2>
        <button
          class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-surface-600/50 transition-colors"
          @click="load"
          :disabled="loading"
          title="刷新"
        >
          <svg class="w-4 h-4" :class="{ 'animate-spin': loading }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="23 4 23 10 17 10" /><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
          </svg>
        </button>
      </div>

      <!-- 列表 -->
      <div class="flex-1 overflow-y-auto">
        <!-- 加载中 -->
        <div v-if="loading" class="flex flex-col gap-3 p-4">
          <div v-for="i in 5" :key="i" class="flex gap-3 animate-pulse">
            <div class="flex-1 space-y-2">
              <div class="h-4 bg-surface-600/50 rounded w-2/3" />
              <div class="h-3 bg-surface-600/30 rounded w-1/2" />
            </div>
          </div>
        </div>

        <!-- 空状态 -->
        <div v-else-if="items.length === 0" class="flex flex-col items-center justify-center py-12 px-4 text-center">
          <svg class="w-10 h-10 text-slate-600 mb-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          <p class="text-sm text-slate-500">暂无历史行程</p>
          <p class="text-xs text-slate-600 mt-1">生成新行程后会自动保存</p>
        </div>

        <!-- 行程卡片 -->
        <div v-else class="p-3 space-y-2">
          <div
            v-for="item in items"
            :key="item.id"
            class="group flex items-start gap-3 p-3 rounded-xl cursor-pointer
                   bg-surface-700/40 hover:bg-surface-700/80
                   border border-surface-600/30 hover:border-surface-500/40
                   transition-all duration-200"
            @click="handleSelect(item)"
          >
            <!-- 城市图标 -->
            <div class="w-9 h-9 rounded-lg bg-gradient-brand flex items-center justify-center shrink-0 shadow-md">
              <svg class="w-4 h-4 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
                <circle cx="12" cy="10" r="3" />
              </svg>
            </div>

            <!-- 信息 -->
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2">
                <span class="text-sm font-medium text-white truncate">{{ item.city }}</span>
                <span class="text-[10px] text-slate-500">{{ item.days }}天</span>
              </div>
              <div class="text-[10px] text-slate-400 mt-0.5">
                {{ item.start_date }} → {{ item.end_date }}
              </div>
              <div class="text-[10px] text-slate-600 mt-0.5">
                {{ formatDate(item.created_at) }}
              </div>
            </div>

            <!-- 删除按钮 -->
            <button
              class="shrink-0 p-1.5 rounded-lg text-slate-600 hover:text-red-400 hover:bg-red-500/10
                     opacity-0 group-hover:opacity-100 transition-all duration-200"
              :disabled="deleting === item.id"
              @click.stop="handleDelete(item.id)"
              title="删除"
            >
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="3 6 5 6 21 6" /><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
              </svg>
            </button>
          </div>
        </div>
      </div>

      <!-- 底部 -->
      <div class="shrink-0 px-4 py-2.5 border-t border-surface-600/50 text-center">
        <span class="text-[10px] text-slate-600">共 {{ items.length }} 条历史行程</span>
      </div>
    </aside>
  </Transition>
</template>

<style scoped>
/* 侧边栏滑入滑出动画 */
.slide-enter-active {
  transition: transform 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}
.slide-leave-active {
  transition: transform 0.25s ease-in;
}
.slide-enter-from,
.slide-leave-to {
  transform: translateX(-100%);
}

/* 遮罩淡入淡出 */
.fade-enter-active {
  transition: opacity 0.3s ease;
}
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
