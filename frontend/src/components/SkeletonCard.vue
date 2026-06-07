<script setup lang="ts">
withDefaults(
  defineProps<{
    width?: string
    height?: string
    rounded?: string
    className?: string
  }>(),
  {
    width: '100%',
    height: '16px',
    rounded: 'rounded-md',
    className: '',
  }
)
</script>

<template>
  <div
    :class="[rounded, className]"
    :style="{ width, height }"
    class="animate-skeleton-pulse"
  />
</template>
