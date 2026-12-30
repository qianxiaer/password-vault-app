<script setup lang="ts">
import { ref } from "vue";
import type { ItemSummary } from "../types";
import { getAvatarInitial, getAvatarTone } from "../utils/avatar";
import VaultIcon from "./VaultIcon.vue";

defineProps<{
  viewLabel: string;
  items: ItemSummary[];
  selectedId: string | null;
  keyword: string;
}>();

const emit = defineEmits<{
  "update:keyword": [value: string];
  selectItem: [id: string];
  addItem: [];
}>();

const searchEl = ref<HTMLInputElement | null>(null);

function focusSearch() {
  searchEl.value?.focus();
  searchEl.value?.select();
}

defineExpose({ focusSearch });
</script>

<template>
  <section class="list-pane" aria-label="条目列表">
    <div class="list-toolbar" data-tauri-drag-region>
      <div class="search-box">
        <VaultIcon name="search" :size="14" class="search-ico" />
        <input
          ref="searchEl"
          :value="keyword"
          type="text"
          class="search-input"
          placeholder="搜索名称、账号…"
          aria-label="搜索条目"
          @input="emit('update:keyword', ($event.target as HTMLInputElement).value)"
        />
        <button
          v-if="keyword"
          type="button"
          class="search-clear"
          title="清空搜索"
          aria-label="清空搜索"
          @click="emit('update:keyword', '')"
        >
          <VaultIcon name="x" :size="13" />
        </button>
        <kbd v-else class="kbd search-kbd">Ctrl+F</kbd>
      </div>

      <button
        type="button"
        class="btn btn-primary add-btn"
        title="新建条目 (Ctrl+N)"
        @click="emit('addItem')"
      >
        <VaultIcon name="plus" :size="15" />
        <span>新建</span>
      </button>
    </div>

    <div class="list-meta">
      <span class="list-heading">
        {{ viewLabel }}
        <span class="count-badge tnum">{{ items.length }}</span>
      </span>
      <button
        v-if="keyword"
        type="button"
        class="clear-filter-link"
        @click="emit('update:keyword', '')"
      >
        清除筛选
      </button>
    </div>

    <div class="item-scroll scroll-area">
      <button
        v-for="item in items"
        :key="item.id"
        type="button"
        class="item-row"
        :class="{ selected: selectedId === item.id }"
        @click="emit('selectItem', item.id)"
      >
        <span class="squircle-avatar sm" :data-tone="getAvatarTone(item.title)">
          {{ getAvatarInitial(item.title) }}
        </span>
        <span class="item-body">
          <span class="item-title-row">
            <span class="item-title">{{ item.title }}</span>
            <VaultIcon
              v-if="item.is_favorite"
              name="star-filled"
              :size="12"
              class="item-star"
            />
          </span>
          <span class="item-sub">{{ item.account || item.url || "未设置账号" }}</span>
        </span>
      </button>

      <div v-if="!items.length" class="list-empty">
        <VaultIcon :name="keyword ? 'search' : 'inbox'" :size="26" class="empty-ico" />
        <p class="empty-title">{{ keyword ? "未找到匹配的条目" : "当前视图没有条目" }}</p>
        <button
          v-if="keyword"
          type="button"
          class="btn btn-sm btn-subtle"
          @click="emit('update:keyword', '')"
        >
          清空搜索词
        </button>
        <button
          v-else
          type="button"
          class="btn btn-sm btn-primary"
          @click="emit('addItem')"
        >
          <VaultIcon name="plus" :size="14" />
          <span>新建条目</span>
        </button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.list-pane {
  background: var(--bg-list);
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.list-toolbar {
  height: var(--top-zone-h);
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 12px;
  border-bottom: 1px solid var(--border-subtle);
  flex: none;
}

.search-box {
  position: relative;
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
}

.search-ico {
  position: absolute;
  left: 10px;
  color: var(--text-tertiary);
  pointer-events: none;
}

.search-input {
  width: 100%;
  height: 32px;
  padding: 0 50px 0 30px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-default);
  background: var(--bg-input);
  color: var(--text-primary);
  font-size: 13px;
  transition: border-color var(--dur-fast) var(--ease-out), box-shadow var(--dur-fast) var(--ease-out);
}

.search-input::placeholder {
  color: var(--text-tertiary);
}

.search-input:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-soft);
}

.search-clear {
  position: absolute;
  right: 5px;
  width: 22px;
  height: 22px;
  border: none;
  border-radius: var(--radius-xs);
  background: transparent;
  color: var(--text-tertiary);
  display: grid;
  place-items: center;
}

@media (hover: hover) {
  .search-clear:hover {
    color: var(--text-primary);
    background: var(--bg-surface-elevated);
  }
}

.search-kbd {
  position: absolute;
  right: 6px;
  pointer-events: none;
  font-size: 10.5px;
}

.add-btn {
  padding: 0 11px;
  flex: none;
}

.list-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 14px 6px;
  flex: none;
}

.list-heading {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.count-badge {
  font-size: 11px;
  font-weight: 500;
  color: var(--text-tertiary);
  background: var(--bg-surface-elevated);
  border-radius: 999px;
  padding: 0 6px;
  line-height: 17px;
}

.clear-filter-link {
  border: none;
  background: transparent;
  color: var(--accent);
  font-size: 12px;
  padding: 2px 4px;
}

.item-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 4px 8px 12px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.item-row {
  position: relative;
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: var(--radius-md);
  border: 1px solid transparent;
  background: transparent;
  text-align: left;
  color: var(--text-primary);
  transition: background var(--dur-fast) var(--ease-out), border-color var(--dur-fast) var(--ease-out);
}

@media (hover: hover) {
  .item-row:hover {
    background: var(--bg-surface);
  }
}

.item-row.selected {
  background: var(--bg-surface);
  border-color: var(--border-default);
  box-shadow: var(--shadow-card);
}

.item-row.selected::before {
  content: "";
  position: absolute;
  left: -1px;
  top: 9px;
  bottom: 9px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--accent);
}

.item-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.item-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.item-title {
  flex: 1;
  min-width: 0;
  font-size: 13.5px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-star {
  color: var(--warning);
  flex: none;
}

.item-sub {
  font-size: 12px;
  color: var(--text-tertiary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.list-empty {
  margin: auto 12px;
  padding: 36px 12px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.empty-ico {
  color: var(--text-tertiary);
  opacity: 0.65;
}

.empty-title {
  margin: 0;
  font-size: 13px;
  color: var(--text-secondary);
}
</style>
