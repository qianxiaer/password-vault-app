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
  version: string;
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
  <header class="titlebar">
    <div class="titlebar-brand" data-tauri-drag-region>
      <span class="brand-badge" data-tauri-drag-region>
        <VaultIcon name="shield-lock" :size="14" :stroke-width="2" />
      </span>
      <span class="brand-name" data-tauri-drag-region>Password Vault</span>
      <span v-if="version" class="version-pill tnum" data-tauri-drag-region>v{{ version }}</span>
    </div>

    <div
      class="titlebar-drag"
      data-tauri-drag-region
      @dblclick="toggleMaximizeWindow"
    ></div>

    <div class="titlebar-controls">
      <button
        type="button"
        class="tb-btn tb-theme"
        :title="theme === 'dark' ? '切换为浅色主题' : '切换为深色主题'"
        :aria-label="theme === 'dark' ? '切换为浅色主题' : '切换为深色主题'"
        @click="emit('toggleTheme')"
      >
        <VaultIcon :name="theme === 'dark' ? 'sun' : 'moon'" :size="14" />
      </button>

      <span class="tb-sep" aria-hidden="true"></span>

      <button
        type="button"
        class="tb-btn"
        title="最小化"
        aria-label="最小化窗口"
        @click="minimizeWindow"
      >
        <VaultIcon name="minus" :size="13" />
      </button>
      <button
        type="button"
        class="tb-btn"
        :title="maximized ? '还原窗口' : '最大化'"
        :aria-label="maximized ? '还原窗口' : '最大化窗口'"
        @click="toggleMaximizeWindow"
      >
        <VaultIcon :name="maximized ? 'copy-window' : 'square'" :size="12" />
      </button>
      <button
        type="button"
        class="tb-btn tb-close"
        title="关闭"
        aria-label="关闭窗口"
        @click="closeWindow"
      >
        <VaultIcon name="x" :size="14" />
      </button>
    </div>
  </header>
</template>

<style scoped>
.titlebar {
  height: var(--titlebar-h);
  background: var(--bg-titlebar);
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: stretch;
  justify-content: space-between;
  flex: none;
  z-index: 30;
}

.titlebar-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 14px;
  padding-right: 10px;
}

.brand-badge {
  width: 22px;
  height: 22px;
  border-radius: 6px;
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  color: var(--accent);
  display: grid;
  place-items: center;
}

.brand-name {
  font-size: 12.5px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--text-primary);
}

.version-pill {
  font-size: 11px;
  color: var(--text-tertiary);
  background: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: 999px;
  padding: 0 7px;
  line-height: 18px;
}

.titlebar-drag {
  flex: 1;
  min-width: 40px;
}

.titlebar-controls {
  display: flex;
  align-items: stretch;
}

.tb-sep {
  width: 1px;
  height: 14px;
  align-self: center;
  background: var(--border-subtle);
  margin: 0 4px;
}

.tb-btn {
  width: 42px;
  height: 100%;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  display: grid;
  place-items: center;
  transition: background var(--dur-fast) var(--ease-out), color var(--dur-fast) var(--ease-out);
}

.tb-theme {
  width: 36px;
}

@media (hover: hover) {
  .tb-btn:hover {
    background: var(--bg-surface-elevated);
    color: var(--text-primary);
  }

  .tb-close:hover {
    background: var(--win-close-hover-bg);
    color: var(--win-close-hover-fg);
  }
}

.tb-btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: -2px;
}
</style>
