<script setup lang="ts">
import type { Category, Counts } from "../types";
import VaultIcon from "./VaultIcon.vue";

defineProps<{
  version: string;
  nav: string;
  counts: Counts;
  categories: Category[];
  auditCount: number;
}>();

const emit = defineEmits<{
  selectNav: [value: string];
  openCategories: [];
  renameCategory: [category: Category];
  openAudit: [];
  openGenerator: [];
  openDataFolder: [];
  backup: [];
  restore: [];
  openUpdate: [];
  lock: [];
}>();
</script>

<template>
  <aside class="sidebar">
    <div class="sidebar-brand" data-tauri-drag-region>
      <span class="brand-badge">
        <VaultIcon name="shield-lock" :size="14" :stroke-width="2" />
      </span>
      <span class="brand-name">Password Vault</span>
      <span v-if="version" class="version-pill tnum">v{{ version }}</span>
    </div>

    <nav class="nav-scroll scroll-area" aria-label="密码库导航">
      <div class="nav-group">
        <button
          type="button"
          class="nav-item"
          :class="{ active: nav === '__all__' }"
          @click="emit('selectNav', '__all__')"
        >
          <span class="nav-left">
            <VaultIcon name="layers" :size="15" class="nav-ico" />
            <span class="nav-text">全部条目</span>
          </span>
          <span class="nav-count tnum">{{ counts.total }}</span>
        </button>

        <button
          type="button"
          class="nav-item"
          :class="{ active: nav === '__favorites__' }"
          @click="emit('selectNav', '__favorites__')"
        >
          <span class="nav-left">
            <VaultIcon
              :name="nav === '__favorites__' ? 'star-filled' : 'star'"
              :size="15"
              class="nav-ico star-ico"
            />
            <span class="nav-text">星标收藏</span>
          </span>
          <span class="nav-count tnum">{{ counts.favorites }}</span>
        </button>

        <button
          type="button"
          class="nav-item"
          :class="{ active: nav === '__uncategorized__' }"
          @click="emit('selectNav', '__uncategorized__')"
        >
          <span class="nav-left">
            <VaultIcon name="inbox" :size="15" class="nav-ico" />
            <span class="nav-text">未分类</span>
          </span>
          <span class="nav-count tnum">{{ counts.uncategorized }}</span>
        </button>
      </div>

      <div class="section-head">
        <span>分类</span>
        <button
          type="button"
          class="head-action"
          title="管理分类"
          @click="emit('openCategories')"
        >
          <VaultIcon name="settings" :size="12" />
          <span>管理</span>
        </button>
      </div>

      <div class="nav-group">
        <button
          v-for="cat in categories"
          :key="cat.id"
          type="button"
          class="nav-item"
          :class="{ active: nav === cat.id }"
          :title="`${cat.name}（双击重命名）`"
          @click="emit('selectNav', cat.id)"
          @dblclick="emit('renameCategory', cat)"
        >
          <span class="nav-left">
            <VaultIcon name="folder" :size="15" class="nav-ico" />
            <span class="nav-text">{{ cat.name }}</span>
          </span>
          <span class="nav-count tnum">{{ cat.item_count }}</span>
        </button>
        <p v-if="!categories.length" class="empty-cat subtle small">暂无自定义分类</p>
      </div>

      <div class="audit-wrap">
        <button
          type="button"
          class="nav-item"
          :class="{ 'has-alert': auditCount > 0 }"
          @click="emit('openAudit')"
        >
          <span class="nav-left">
            <VaultIcon
              :name="auditCount > 0 ? 'shield-alert' : 'shield-check'"
              :size="15"
              class="nav-ico"
            />
            <span class="nav-text">安全检查</span>
          </span>
          <span class="nav-count tnum" :class="{ danger: auditCount > 0 }">{{ auditCount }}</span>
        </button>
      </div>
    </nav>

    <div class="side-tools">
      <button
        type="button"
        class="tool-primary"
        title="打开强密码生成器 (Ctrl+G)"
        @click="emit('openGenerator')"
      >
        <span class="tool-left">
          <VaultIcon name="key-round" :size="14" />
          <span>密码生成器</span>
        </span>
        <kbd class="kbd">Ctrl+G</kbd>
      </button>

      <div class="tool-grid">
        <button
          type="button"
          class="tool-tile"
          title="打开存储目录"
          @click="emit('openDataFolder')"
        >
          <VaultIcon name="folder-open" :size="14" />
          <span>存储目录</span>
        </button>
        <button
          type="button"
          class="tool-tile"
          title="导出数据库备份"
          @click="emit('backup')"
        >
          <VaultIcon name="download" :size="14" />
          <span>导出备份</span>
        </button>
        <button
          type="button"
          class="tool-tile"
          title="从备份还原"
          @click="emit('restore')"
        >
          <VaultIcon name="upload" :size="14" />
          <span>备份还原</span>
        </button>
        <button
          type="button"
          class="tool-tile"
          title="检查更新"
          @click="emit('openUpdate')"
        >
          <VaultIcon name="refresh-cw" :size="14" />
          <span>检查更新</span>
        </button>
      </div>

      <button
        type="button"
        class="tool-lock"
        title="立即锁定保险箱 (Ctrl+L)"
        @click="emit('lock')"
      >
        <span class="tool-left">
          <VaultIcon name="lock" :size="14" />
          <span>立即锁定</span>
        </span>
        <kbd class="kbd">Ctrl+L</kbd>
      </button>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.sidebar-brand {
  height: var(--top-zone-h);
  flex: none;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 12px 0 14px;
}

.sidebar-brand > * {
  pointer-events: none;
}

.brand-badge {
  width: 24px;
  height: 24px;
  border-radius: 7px;
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  color: var(--accent);
  display: grid;
  place-items: center;
  flex: none;
}

.brand-name {
  font-size: 13px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}

.version-pill {
  margin-inline-start: auto;
  flex: none;
  font-size: 10.5px;
  color: var(--text-tertiary);
  background: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: 999px;
  padding: 0 6px;
  line-height: 18px;
}

.nav-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 4px 10px 8px;
}

.nav-group {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-item {
  position: relative;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 7px 10px;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text-secondary);
  text-align: left;
  transition: background var(--dur-fast) var(--ease-out), color var(--dur-fast) var(--ease-out);
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
  flex: 1;
}

.nav-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  font-weight: 500;
}

.nav-ico {
  color: var(--text-tertiary);
  transition: color var(--dur-fast) var(--ease-out);
}

.star-ico {
  color: var(--warning);
}

@media (hover: hover) {
  .nav-item:hover {
    background: var(--bg-surface-elevated);
    color: var(--text-primary);
  }

  .nav-item:hover .nav-ico:not(.star-ico) {
    color: var(--text-secondary);
  }
}

.nav-item.active {
  background: var(--accent-soft);
  color: var(--text-primary);
}

.nav-item.active .nav-text {
  font-weight: 600;
}

.nav-item.active .nav-ico:not(.star-ico) {
  color: var(--accent);
}

.nav-item.active::before {
  content: "";
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--accent);
}

.nav-item.has-alert {
  color: var(--text-primary);
}

.nav-item.has-alert .nav-ico {
  color: var(--danger);
}

.nav-count {
  font-size: 11.5px;
  font-weight: 500;
  color: var(--text-tertiary);
  padding: 0 7px;
  min-width: 24px;
  height: 19px;
  line-height: 19px;
  text-align: center;
  border-radius: 999px;
  background: var(--bg-surface-elevated);
}

.nav-item.active .nav-count {
  background: var(--accent);
  color: var(--accent-ink);
}

.nav-count.danger {
  background: var(--danger-soft);
  color: var(--danger);
  border: 1px solid var(--danger-border);
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 10px 6px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-tertiary);
  letter-spacing: 0.02em;
}

.head-action {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 6px;
  border: none;
  border-radius: var(--radius-xs);
  background: transparent;
  color: var(--text-tertiary);
  font-size: 11.5px;
  transition: color var(--dur-fast) var(--ease-out), background var(--dur-fast) var(--ease-out);
}

@media (hover: hover) {
  .head-action:hover {
    background: var(--bg-surface-elevated);
    color: var(--text-primary);
  }
}

.empty-cat {
  margin: 4px 10px;
}

.audit-wrap {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--border-subtle);
}

/* 底部紧凑工具区 */
.side-tools {
  padding: 10px;
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: none;
}

.tool-primary,
.tool-lock {
  width: 100%;
  height: 32px;
  padding: 0 10px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12.5px;
  font-weight: 500;
  transition: background var(--dur-fast) var(--ease-out), border-color var(--dur-fast) var(--ease-out), color var(--dur-fast) var(--ease-out);
}

.tool-primary {
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  color: var(--text-primary);
}

.tool-left {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}

@media (hover: hover) {
  .tool-primary:hover {
    background: var(--bg-surface-elevated);
    border-color: var(--border-strong);
  }
}

.tool-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
}

.tool-tile {
  height: 30px;
  padding: 0 8px;
  border-radius: var(--radius-xs);
  border: 1px solid var(--border-subtle);
  background: transparent;
  color: var(--text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: flex-start;
  gap: 6px;
  font-size: 12px;
  white-space: nowrap;
  overflow: hidden;
  transition: background var(--dur-fast) var(--ease-out), border-color var(--dur-fast) var(--ease-out), color var(--dur-fast) var(--ease-out);
}

@media (hover: hover) {
  .tool-tile:hover {
    background: var(--bg-surface-elevated);
    border-color: var(--border-default);
    color: var(--text-primary);
  }
}

.tool-lock {
  background: transparent;
  border: 1px solid var(--danger-border);
  color: var(--danger);
}

.tool-lock .kbd {
  color: var(--danger);
  background: var(--danger-soft);
  border-color: transparent;
}

@media (hover: hover) {
  .tool-lock:hover {
    background: var(--danger-soft);
  }
}
</style>
