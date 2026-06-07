<script setup lang="ts">
import SkeletonCard from './SkeletonCard.vue'
</script>

<template>
  <div class="mt-3 rounded-2xl overflow-hidden border border-surface-600/40 bg-surface-800/40 shadow-xl shadow-black/20">
    <!-- 头部骨架 -->
    <div class="px-4 sm:px-5 py-4 border-b border-surface-600/30 space-y-3">
      <div class="flex items-start justify-between gap-3">
        <div class="flex-1 space-y-2">
          <SkeletonCard width="120px" height="22px" rounded="rounded-lg" />
          <SkeletonCard width="200px" height="14px" rounded="rounded-md" />
        </div>
        <div class="text-right space-y-1">
          <SkeletonCard width="80px" height="24px" rounded="rounded-lg" />
          <SkeletonCard width="60px" height="12px" rounded="rounded-md" />
        </div>
      </div>
      <SkeletonCard height="14px" rounded="rounded-md" />
    </div>

    <!-- Tab 栏骨架 -->
    <div class="flex border-b border-surface-600/40 px-2 py-2 gap-2">
      <SkeletonCard v-for="i in 3" :key="i" width="80px" height="30px" rounded="rounded-lg" />
    </div>

    <!-- 每日行程骨架（3 天手风琴） -->
    <div class="p-3 sm:p-4 space-y-3">
      <div
        v-for="d in 3"
        :key="d"
        class="border border-surface-600/20 rounded-xl overflow-hidden"
      >
        <!-- 天标题 -->
        <div class="flex items-center gap-3 px-3 py-3 bg-surface-700/30">
          <SkeletonCard width="28px" height="28px" rounded="rounded-full" />
          <div class="flex-1 space-y-1.5">
            <SkeletonCard width="100px" height="14px" rounded="rounded-md" />
            <SkeletonCard width="60%" height="12px" rounded="rounded-md" />
          </div>
        </div>
        <!-- 内容骨架 -->
        <div class="px-3 py-3 space-y-3 bg-surface-800/20">
          <!-- 酒店骨架 -->
          <div class="flex gap-3 p-3 bg-surface-700/30 rounded-lg">
            <SkeletonCard width="24px" height="24px" rounded="rounded-md" />
            <div class="flex-1 space-y-1.5">
              <SkeletonCard width="150px" height="14px" rounded="rounded-md" />
              <SkeletonCard width="200px" height="12px" rounded="rounded-md" />
            </div>
          </div>
          <!-- 景点骨架 -->
          <div v-for="a in 2" :key="a" class="flex gap-3 p-3 bg-surface-700/30 rounded-lg">
            <SkeletonCard width="20px" height="20px" rounded="rounded-full" />
            <div class="flex-1 space-y-1.5">
              <SkeletonCard width="160px" height="14px" rounded="rounded-md" />
              <SkeletonCard height="12px" rounded="rounded-md" />
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 预算骨架 -->
    <div class="px-4 py-3 border-t border-surface-600/30 bg-surface-800/40">
      <div class="flex gap-4 items-center">
        <div class="flex-1 space-y-1.5">
          <SkeletonCard v-for="i in 4" :key="i" width="120px" height="12px" rounded="rounded-md" />
        </div>
        <SkeletonCard width="100px" height="100px" rounded="rounded-full" />
      </div>
    </div>
  </div>
</template>
