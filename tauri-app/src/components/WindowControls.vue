<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import type { ThemeMode } from "../types";
import VaultIcon from "./VaultIcon.vue";
import {
  closeWindow,
  isWindowMaximized,
  minimizeWindow,
  onWindowResized,
  toggleMaximizeWindow,
} from "../utils/windowBridge";

defineProps<{
  theme: ThemeMode;
}>();

const emit = defineEmits<{
  toggleTheme: [];
}>();

const maximized = ref(false);
let unlistenResize: (() => void) | undefined;

async function syncMaximized() {
  maximized.value = await isWindowMaximized();
}

onMounted(async () => {
  await syncMaximized();
  unlistenResize = await onWindowResized(() => {
    void syncMaximized();
  });
});

onBeforeUnmount(() => {
  unlistenResize?.();
});
</script>

<template>
  <div class="win-controls" data-tauri-drag-region="false">
    <button
      type="button"
      class="wc-btn wc-theme"
      :title="theme === 'dark' ? '切换为浅色主题' : '切换为深色主题'"
      :aria-label="theme === 'dark' ? '切换为浅色主题' : '切换为深色主题'"
      @click="emit('toggleTheme')"
    >
      <VaultIcon :name="theme === 'dark' ? 'sun' : 'moon'" :size="14" />
    </button>

    <span class="wc-sep" aria-hidden="true"></span>

    <button
      type="button"
      class="wc-btn"
      title="最小化"
      aria-label="最小化窗口"
      @click="minimizeWindow"
    >
      <VaultIcon name="minus" :size="13" />
    </button>
    <button
      type="button"
      class="wc-btn"
      :title="maximized ? '还原窗口' : '最大化'"
      :aria-label="maximized ? '还原窗口' : '最大化窗口'"
      @click="toggleMaximizeWindow"
    >
      <VaultIcon :name="maximized ? 'copy-window' : 'square'" :size="12" />
    </button>
    <button
      type="button"
      class="wc-btn wc-close"
      title="关闭"
      aria-label="关闭窗口"
      @click="closeWindow"
    >
      <VaultIcon name="x" :size="14" />
    </button>
  </div>
</template>

<style scoped>
.win-controls {
  height: var(--win-controls-h);
  display: flex;
  align-items: stretch;
  flex: none;
}

.wc-sep {
  width: 1px;
  height: 14px;
  align-self: center;
  background: var(--border-subtle);
  margin: 0 4px;
}

.wc-btn {
  width: 42px;
  height: 100%;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  display: grid;
  place-items: center;
  transition: background var(--dur-fast) var(--ease-out), color var(--dur-fast) var(--ease-out);
}

.wc-theme {
  width: 36px;
}

@media (hover: hover) {
  .wc-btn:hover {
    background: var(--bg-surface-elevated);
    color: var(--text-primary);
  }

  .wc-close:hover {
    background: var(--win-close-hover-bg);
    color: var(--win-close-hover-fg);
  }
}

.wc-btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: -2px;
}
</style>
