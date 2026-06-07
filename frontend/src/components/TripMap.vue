<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import AMapLoader from '@amap/amap-jsapi-loader'
import type { Attraction } from '@/types'

const props = defineProps<{
  attractions: Attraction[]
  days: { day_index: number; attractions: Attraction[] }[]
}>()

const mapContainer = ref<HTMLDivElement>()
let mapInstance: any = null
let markers: any[] = []
let polylines: any[] = []
const mapReady = ref(false)
const mapError = ref('')

const AMAP_KEY = import.meta.env.VITE_AMAP_KEY || import.meta.env.VITE_AMAP_WEB_JS_KEY || ''

function initMap() {
  if (!AMAP_KEY) {
    mapError.value = '未配置高德地图JS API Key (VITE_AMAP_WEB_JS_KEY)'
    return
  }
  if (!mapContainer.value) return

  const validAttractions = props.attractions.filter(a => {
    return a.location && a.location.longitude !== 0 && a.location.latitude !== 0
  })

  AMapLoader.load({
    key: AMAP_KEY,
    version: '2.0',
    plugins: ['AMap.Marker', 'AMap.Polyline', 'AMap.InfoWindow'],
  })
    .then((AMap: any) => {
      // 计算地图中心（所有景点的中心点）
      const lngs = validAttractions.map(a => a.location.longitude)
      const lats = validAttractions.map(a => a.location.latitude)
      const center = lngs.length > 0
        ? [lngs.reduce((a, b) => a + b, 0) / lngs.length, lats.reduce((a, b) => a + b, 0) / lats.length]
        : [116.397, 39.916] // 默认北京

      mapInstance = new AMap.Map(mapContainer.value!, {
        zoom: 11,
        center,
        viewMode: '3D',
        pitch: 45,
        mapStyle: 'amap://styles/dark',
      })

      // 按天分组颜色
      const dayColors = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899']

      // 每天景点的路线连线
      props.days.forEach((day, di) => {
        const dayAttrs = day.attractions.filter(a =>
          a.location && a.location.longitude !== 0 && a.location.latitude !== 0
        )
        if (dayAttrs.length < 2) return

        const path = dayAttrs.map(a => [a.location.longitude, a.location.latitude])
        const polyline = new AMap.Polyline({
          path,
          strokeColor: dayColors[di % dayColors.length],
          strokeWeight: 4,
          strokeOpacity: 0.6,
          strokeStyle: 'dashed',
          showDir: true,
        })
        polyline.setMap(mapInstance)
        polylines.push(polyline)
      })

      // 景点标记
      const infoWindow = new AMap.InfoWindow({ offset: new AMap.Pixel(0, -30) })

      validAttractions.forEach((attr, i) => {
        const dayIdx = props.days.findIndex(d => d.attractions.includes(attr))
        const color = dayColors[dayIdx >= 0 ? dayIdx % dayColors.length : 0]

        const content = document.createElement('div')
        content.innerHTML = `
          <div style="
            background: ${color}; color: white; width: 28px; height: 28px;
            border-radius: 50%; display: flex; align-items: center; justify-content: center;
            font-size: 12px; font-weight: bold; box-shadow: 0 2px 8px rgba(0,0,0,0.3);
            border: 2px solid white; cursor: pointer;
          ">${i + 1}</div>
        `

        const marker = new AMap.Marker({
          position: [attr.location.longitude, attr.location.latitude],
          content,
          anchor: 'bottom-center',
        })

        marker.on('click', () => {
          infoWindow.setContent(`
            <div style="padding:8px;max-width:200px;">
              <b>${attr.name}</b><br/>
              <span style="font-size:12px;color:#666;">${attr.description || ''}</span><br/>
              <span style="font-size:12px;color:#999;">⏱${attr.visit_duration}分钟 | ¥${attr.ticket_price || 0}</span>
            </div>
          `)
          infoWindow.open(mapInstance, marker.getPosition())
        })

        marker.setMap(mapInstance)
        markers.push(marker)
      })

      mapReady.value = true
    })
    .catch((e: any) => {
      console.error('高德地图加载失败:', e)
      mapError.value = `地图加载失败: ${e.message || e}`
    })
}

function destroyMap() {
  markers.forEach(m => m.setMap(null))
  polylines.forEach(p => p.setMap(null))
  markers = []
  polylines = []
  if (mapInstance) {
    mapInstance.destroy()
    mapInstance = null
  }
  mapReady.value = false
}

onMounted(() => {
  nextTick(initMap)
})

onUnmounted(destroyMap)

watch(() => props.attractions, () => {
  destroyMap()
  nextTick(initMap)
})
</script>

<template>
  <div class="relative w-full rounded-xl overflow-hidden bg-surface-700/40 border border-surface-600/30" style="min-height: 300px;">
    <!-- 错误态 -->
    <div v-if="mapError" class="flex flex-col items-center justify-center h-64 text-slate-400 text-sm gap-3">
      <svg class="w-10 h-10 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <circle cx="12" cy="12" r="10" />
        <line x1="12" y1="8" x2="12" y2="12" />
        <line x1="12" y1="16" x2="12.01" y2="16" />
      </svg>
      <div class="text-center">
        <p class="text-slate-400 font-medium">{{ mapError }}</p>
        <p v-if="!AMAP_KEY" class="text-xs text-slate-500 mt-1">请配置 .env 文件中的 VITE_AMAP_KEY</p>
      </div>
    </div>
    <!-- 地图容器 -->
    <div v-show="!mapError" ref="mapContainer" class="w-full h-[300px] sm:h-[400px] lg:h-[450px]" />
    <!-- 加载态 -->
    <div
      v-if="!mapReady && !mapError"
      class="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-surface-800/90 backdrop-blur-sm"
    >
      <div class="flex gap-1.5">
        <span class="w-2 h-2 rounded-full bg-primary-400 animate-pulse" style="animation-delay: 0ms" />
        <span class="w-2 h-2 rounded-full bg-primary-400 animate-pulse" style="animation-delay: 200ms" />
        <span class="w-2 h-2 rounded-full bg-primary-400 animate-pulse" style="animation-delay: 400ms" />
      </div>
      <span class="text-slate-400 text-sm">地图加载中...</span>
    </div>
  </div>
</template>
