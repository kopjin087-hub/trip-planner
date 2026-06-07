<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import BaseModal from './BaseModal.vue'

const props = defineProps<{ open: boolean; name: string; city: string }>()
const emit = defineEmits<{ close: [] }>()

const loading = ref(false)
const error = ref('')
const detail = ref<any>(null)
const currentImage = ref(0)

const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

async function load() {
  if (!props.name) return
  loading.value = true; error.value = ''; detail.value = null; currentImage.value = 0
  try {
    const params = new URLSearchParams({ name: props.name, city: props.city })
    const res = await fetch(`${BASE}/api/hotel/detail?${params}`)
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || '加载失败')
    const data = await res.json()
    if (data.success) detail.value = data.data
    else error.value = '暂无该酒店详情'
  } catch (e: any) { error.value = e.message || '加载失败' }
  finally { loading.value = false }
}

const images = computed(() => detail.value?.images || [])

function openMap() {
  const addr = detail.value?.address || props.city + props.name
  window.open(`https://uri.amap.com/search?keyword=${encodeURIComponent(addr)}`, '_blank')
}

watch(() => [props.open, props.name], ([o]) => { if (o) load() })
</script>

<template>
  <BaseModal :open="open" :title="name" size="xl" @close="emit('close')">
    <div v-if="loading" class="space-y-4 animate-pulse">
      <div class="aspect-[16/9] rounded-xl bg-surface-700/50" />
      <div class="grid grid-cols-3 gap-2">
        <div v-for="i in 3" :key="i" class="h-16 rounded-lg bg-surface-700/30" />
      </div>
    </div>

    <div v-else-if="error" class="flex flex-col items-center py-12 text-slate-400 gap-2">
      <svg class="w-10 h-10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
      <p>{{ error }}</p>
    </div>

    <div v-else-if="detail" class="space-y-4">
      <!-- 图片轮播 -->
      <div v-if="images.length > 0" class="relative rounded-xl overflow-hidden bg-surface-900 aspect-[16/9] group">
        <img :src="images[currentImage]" :alt="name" class="w-full h-full object-cover transition-all duration-500" loading="lazy" />
        <button v-if="currentImage > 0" class="absolute left-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-black/50 text-white opacity-0 group-hover:opacity-100 transition-opacity" @click="currentImage--">‹</button>
        <button v-if="currentImage < images.length - 1" class="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-black/50 text-white opacity-0 group-hover:opacity-100 transition-opacity" @click="currentImage++">›</button>
        <div class="absolute bottom-3 left-1/2 -translate-x-1/2 flex gap-1.5">
          <span v-for="(_, i) in images" :key="i" class="w-2 h-2 rounded-full transition-all" :class="i === currentImage ? 'bg-white scale-110' : 'bg-white/40'" />
        </div>
      </div>

      <!-- 基本信息 -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
        <div v-if="detail.rating" class="p-3 rounded-xl bg-surface-700/40 text-center">
          <div class="text-xl font-bold text-amber-400">{{ detail.rating }}</div>
          <div class="text-[10px] text-slate-400 mt-0.5">评分</div>
        </div>
        <div v-if="detail.price_range" class="p-3 rounded-xl bg-surface-700/40 text-center">
          <div class="text-sm font-bold text-emerald-400">{{ detail.price_range }}</div>
          <div class="text-[10px] text-slate-400 mt-0.5">价格</div>
        </div>
        <div v-if="detail.address" class="p-3 rounded-xl bg-surface-700/40 text-center col-span-2 sm:col-span-1">
          <div class="text-xs text-white line-clamp-1" :title="detail.address">{{ detail.address }}</div>
          <div class="text-[10px] text-slate-400 mt-0.5">地址</div>
        </div>
        <div v-if="detail.phone" class="p-3 rounded-xl bg-surface-700/40 text-center">
          <div class="text-xs text-white">{{ detail.phone }}</div>
          <div class="text-[10px] text-slate-400 mt-0.5">电话</div>
        </div>
      </div>

      <!-- 设施 -->
      <div v-if="detail.facilities?.length">
        <h3 class="text-sm font-semibold text-white mb-2">🏨 酒店设施</h3>
        <div class="flex flex-wrap gap-1.5">
          <span v-for="f in detail.facilities" :key="f" class="px-2.5 py-1 rounded-lg text-xs bg-accent-500/10 text-accent-400 border border-accent-500/15">{{ f }}</span>
        </div>
      </div>

      <!-- 描述 -->
      <p v-if="detail.description" class="text-sm text-slate-300 leading-relaxed">{{ detail.description }}</p>

      <!-- 评价 -->
      <div v-if="detail.reviews?.length">
        <h3 class="text-sm font-semibold text-white mb-2">💬 住客评价</h3>
        <div class="space-y-2">
          <div v-for="(r, i) in detail.reviews" :key="i" class="p-3 rounded-xl bg-surface-700/30 border border-surface-600/20">
            <a :href="r.source" target="_blank" class="text-xs font-medium text-primary-400 hover:underline">{{ r.title }}</a>
            <p class="text-xs text-slate-400 mt-1 line-clamp-3">{{ r.content }}</p>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="flex gap-2">
        <button class="flex-1 py-2.5 rounded-xl text-sm font-medium bg-surface-700 hover:bg-surface-600 text-slate-300 transition-colors" @click="openMap">
          🗺️ 查看地图
        </button>
        <button class="flex-1 py-2.5 rounded-xl text-sm font-medium bg-gradient-brand text-white hover:opacity-90 transition-opacity shadow-lg shadow-primary-500/20" @click="emit('close')">
          关闭
        </button>
      </div>
    </template>
  </BaseModal>
</template>
