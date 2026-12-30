<script setup lang="ts">
import { ref, watch } from "vue";
import type { Category } from "../types";
import BaseDialog from "./BaseDialog.vue";
import VaultIcon from "./VaultIcon.vue";

const props = defineProps<{
  open: boolean;
  categories: Category[];
}>();

const emit = defineEmits<{
  close: [];
  add: [name: string];
  rename: [category: Category, newName: string];
  delete: [category: Category];
  move: [category: Category, direction: number];
}>();

const newName = ref("");
const editingCatId = ref<string | null>(null);
const editingName = ref("");

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) {
      editingCatId.value = null;
      editingName.value = "";
    }
  }
);

function submitNew() {
  const trimmed = newName.value.trim();
  if (!trimmed) return;
  emit("add", trimmed);
  newName.value = "";
}

function startRename(cat: Category) {
  editingCatId.value = cat.id;
  editingName.value = cat.name;
}

function cancelRename() {
  editingCatId.value = null;
  editingName.value = "";
}

function confirmRename(cat: Category) {
  const trimmed = editingName.value.trim();
  if (!trimmed || trimmed === cat.name) {
    cancelRename();
    return;
  }
  emit("rename", cat, trimmed);
  cancelRename();
}
</script>

<template>
  <BaseDialog :open="open" title="分类管理" @close="emit('close')">
    <div class="row add-row">
      <input
        v-model="newName"
        type="text"
        class="pv-input grow"
        placeholder="输入新分类名称…"
        aria-label="新分类名称"
        @keyup.enter="submitNew"
      />
      <button type="button" class="btn btn-primary" @click="submitNew">
        <VaultIcon name="plus" :size="14" />
        <span>新增</span>
      </button>
    </div>

    <div class="cat-list">
      <div v-for="(cat, idx) in categories" :key="cat.id" class="cat-row">
        <template v-if="editingCatId === cat.id">
          <input
            v-model="editingName"
            type="text"
            class="pv-input inline-input grow"
            aria-label="编辑分类名称"
            autofocus
            @keyup.enter="confirmRename(cat)"
            @keyup.esc.stop="cancelRename"
          />
          <button
            type="button"
            class="btn btn-sm btn-primary"
            @click="confirmRename(cat)"
          >
            保存
          </button>
          <button type="button" class="btn btn-sm btn-ghost" @click="cancelRename">
            取消
          </button>
        </template>

        <template v-else>
          <div class="cat-info grow">
            <VaultIcon name="folder" :size="14" class="subtle" />
            <span class="cat-name">{{ cat.name }}</span>
            <span class="cat-count tnum">{{ cat.item_count }}</span>
          </div>

          <div class="cat-actions">
            <button
              type="button"
              class="btn btn-ghost btn-icon"
              title="上移"
              aria-label="上移分类"
              :disabled="idx === 0"
              @click="emit('move', cat, -1)"
            >
              <VaultIcon name="chevron-up" :size="14" />
            </button>
            <button
              type="button"
              class="btn btn-ghost btn-icon"
              title="下移"
              aria-label="下移分类"
              :disabled="idx === categories.length - 1"
              @click="emit('move', cat, 1)"
            >
              <VaultIcon name="chevron-down" :size="14" />
            </button>
            <button
              type="button"
              class="btn btn-sm btn-ghost"
              @click="startRename(cat)"
            >
              重命名
            </button>
            <button
              type="button"
              class="btn btn-sm btn-danger-ghost"
              @click="emit('delete', cat)"
            >
              删除
            </button>
          </div>
        </template>
      </div>

      <p v-if="!categories.length" class="empty-msg subtle">暂无分类，可在上方新增。</p>
    </div>

    <p class="cat-tip subtle small">删除分类时条目会自动移至未分类，不会丢失数据。</p>

    <template #footer>
      <button type="button" class="btn" @click="emit('close')">关闭</button>
    </template>
  </BaseDialog>
</template>

<style scoped>
.add-row {
  margin-bottom: 14px;
}

.cat-list {
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: var(--bg-input);
  overflow: hidden;
}

.cat-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
}

.cat-row + .cat-row {
  border-top: 1px solid var(--border-subtle);
}

.cat-info {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.cat-name {
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cat-count {
  font-size: 11.5px;
  color: var(--text-tertiary);
  background: var(--bg-surface-elevated);
  border-radius: 999px;
  padding: 0 7px;
  line-height: 18px;
}

.cat-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex: none;
}

.inline-input {
  padding: 5px 9px;
  font-size: 13px;
}

.empty-msg {
  margin: 0;
  padding: 20px;
  text-align: center;
}

.cat-tip {
  margin: 12px 0 0;
}
</style>
