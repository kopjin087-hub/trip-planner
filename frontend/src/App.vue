<script setup lang="ts">
</script>

<template>
  <div class="h-dvh flex flex-col bg-surface-900">
    <router-view v-slot="{ Component }">
      <Transition name="page-fade" mode="out-in">
        <component :is="Component" />
      </Transition>
    </router-view>
  </div>
</template>
