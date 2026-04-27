<script setup lang="ts">
const history = [""]
</script>

<template>
  <aside class="left-sidebar">
    <button class="left-sidebar__new" type="button">+ 新建对话</button>

    <div class="left-sidebar__section">
      <p class="left-sidebar__title">最近对话</p>
      <button
        v-for="item in history"
        :key="item"
        class="left-sidebar__item"
        type="button"
      >
        {{ item }}
      </button>
    </div>

    <div class="left-sidebar__bottom">
      <button class="left-sidebar__ghost" type="button">智能体设置</button>
      <button class="left-sidebar__ghost" type="button">帮助中心</button>
    </div>
  </aside>
</template>
