<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import BaseModal from './BaseModal.vue'
import { getAttractionDetail, type AttractionDetail } from '@/services/api'

const props = defineProps<{ open: boolean; name: string; city: string }>()
const emit = defineEmits<{ close: [] }>()

const loading = ref(false)
const error = ref('')
const detail = ref<AttractionDetail | null>(null)
const currentImage = ref(0)

const images = computed(() => detail.value?.images || [])
const hasPrev = computed(() => currentImage.value > 0)
const hasNext = computed(() => currentImage.value < images.value.length - 1)

function prevImage() { if (hasPrev.value) currentImage.value-- }
function nextImage() { if (hasNext.value) currentImage.value++ }

// 手势滑动
let touchStartX = 0
function onTouchStart(e: TouchEvent) { touchStartX = e.touches[0].clientX }
function onTouchEnd(e: TouchEvent) {
  const diff = touchStartX - e.changedTouches[0].clientX
  if (Math.abs(diff) > 50) diff > 0 ? nextImage() : prevImage()
}

async function load() {
  if (!props.name) return
  loading.value = true
  error.value = ''
  detail.value = null
  currentImage.value = 0
  try {
    const res = await getAttractionDetail(props.name, props.city)
    if (res.success) {
      detail.value = res.data
    } else {
      error.value = '暂无该景点详情'
    }
  } catch (e: any) {
    error.value = e.message || '加载失败'
  } finally {
    loading.value = false
  }
}

watch(() => [props.open, props.name], ([o, n]) => {
  if (o && n) load()
})
</script>

<template>
  <BaseModal :open="open" :title="name" size="xl" @close="emit('close')">
    <!-- 加载骨架屏 -->
    <div v-if="loading" class="space-y-4 animate-pulse">
      <div class="aspect-[16/9] rounded-xl bg-surface-700/50" />
      <div class="grid grid-cols-2 gap-3">
        <div v-for="i in 4" :key="i" class="h-12 rounded-lg bg-surface-700/30" />
      </div>
      <div class="space-y-2">
        <div v-for="i in 3" :key="i" class="h-4 rounded bg-surface-700/30" :class="`w-${i}/4`" />
      </div>
    </div>

    <!-- 错误 -->
    <div v-else-if="error" class="flex flex-col items-center py-12 text-slate-400 gap-2">
      <svg class="w-10 h-10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" />
      </svg>
      <p>{{ error }}</p>
    </div>

    <!-- 详情内容 -->
    <div v-else-if="detail" class="space-y-5">
      <!-- 图片轮播 -->
      <div
        v-if="images.length > 0"
        class="relative rounded-xl overflow-hidden bg-surface-900 aspect-[16/9] group"
        @touchstart="onTouchStart"
        @touchend="onTouchEnd"
      >
        <img
          :src="images[currentImage]"
          :alt="name"
          class="w-full h-full object-cover transition-all duration-500"
          loading="lazy"
        />
        <!-- 导航按钮 -->
        <button
          v-if="hasPrev"
          class="absolute left-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full
                 bg-black/50 text-white opacity-0 group-hover:opacity-100
                 transition-opacity flex items-center justify-center"
          @click="prevImage"
        >‹</button>
        <button
          v-if="hasNext"
          class="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full
                 bg-black/50 text-white opacity-0 group-hover:opacity-100
                 transition-opacity flex items-center justify-center"
          @click="nextImage"
        >›</button>
        <!-- 指示点 -->
        <div class="absolute bottom-3 left-1/2 -translate-x-1/2 flex gap-1.5">
          <span
            v-for="(_, i) in images"
            :key="i"
            class="w-2 h-2 rounded-full transition-all duration-300"
            :class="i === currentImage ? 'bg-white scale-110' : 'bg-white/40'"
          />
        </div>
        <!-- 计数器 -->
        <span class="absolute top-3 right-3 px-2 py-1 rounded-lg bg-black/50 text-white text-xs">
          {{ currentImage + 1 }} / {{ images.length }}
        </span>
      </div>

      <!-- 基本信息网格 -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
        <div v-if="detail.rating" class="p-3 rounded-xl bg-surface-700/40 text-center">
          <div class="text-xl font-bold text-amber-400">{{ detail.rating }}</div>
          <div class="text-[10px] text-slate-400 mt-0.5">评分</div>
        </div>
        <div v-if="detail.open_time" class="p-3 rounded-xl bg-surface-700/40 text-center">
          <div class="text-xs font-medium text-white">{{ detail.open_time }}</div>
          <div class="text-[10px] text-slate-400 mt-0.5">开放时间</div>
        </div>
        <div v-if="detail.ticket_price" class="p-3 rounded-xl bg-surface-700/40 text-center">
          <div class="text-sm font-bold text-emerald-400">{{ detail.ticket_price }}</div>
          <div class="text-[10px] text-slate-400 mt-0.5">门票</div>
        </div>
        <div v-if="detail.address" class="p-3 rounded-xl bg-surface-700/40 text-center">
          <div class="text-xs text-white truncate" :title="detail.address">{{ detail.address }}</div>
          <div class="text-[10px] text-slate-400 mt-0.5">地址</div>
        </div>
      </div>

      <!-- 交通 & 电话 -->
      <div v-if="detail.transportation || detail.phone" class="flex flex-wrap gap-3 text-xs text-slate-400">
        <span v-if="detail.transportation" class="flex items-center gap-1">
          🚇 {{ detail.transportation }}
        </span>
        <span v-if="detail.phone" class="flex items-center gap-1">
          📞 {{ detail.phone }}
        </span>
      </div>

      <!-- 游客评价 -->
      <div v-if="detail.reviews.length > 0">
        <h3 class="text-sm font-semibold text-white mb-2 flex items-center gap-2">
          💬 游客评价
        </h3>
        <div class="space-y-2">
          <div
            v-for="(r, i) in detail.reviews"
            :key="i"
            class="p-3 rounded-xl bg-surface-700/30 border border-surface-600/20"
          >
            <a :href="r.source" target="_blank" class="text-xs font-medium text-primary-400 hover:underline">
              {{ r.title }}
            </a>
            <p class="text-xs text-slate-400 mt-1 line-clamp-3">{{ r.content }}</p>
          </div>
        </div>
      </div>

      <!-- 实用贴士 -->
      <div v-if="detail.tips.length > 0">
        <h3 class="text-sm font-semibold text-white mb-2 flex items-center gap-2">
          💡 实用贴士
        </h3>
        <ul class="space-y-1.5">
          <li
            v-for="(tip, i) in detail.tips"
            :key="i"
            class="flex items-start gap-2 text-xs text-slate-300"
          >
            <span class="text-accent-400 mt-0.5 shrink-0">✦</span>
            <span>{{ tip }}</span>
          </li>
        </ul>
      </div>
    </div>

    <template #footer>
      <button
        class="w-full py-2.5 rounded-xl text-sm font-medium
               bg-surface-700 hover:bg-surface-600 text-slate-300
               transition-colors"
        @click="emit('close')"
      >
        关闭
      </button>
    </template>
  </BaseModal>
</template>
