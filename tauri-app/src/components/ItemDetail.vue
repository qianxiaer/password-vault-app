<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import type { ItemDetail, Strength, ThemeMode } from "../types";
import { getAvatarInitial, getAvatarTone } from "../utils/avatar";
import { tokenizePassword } from "../utils/passwordTokens";
import VaultIcon from "./VaultIcon.vue";
import WindowControls from "./WindowControls.vue";

const props = defineProps<{
  selected: ItemDetail | null;
  pwdVisible: boolean;
  strength: Strength | null;
  theme: ThemeMode;
}>();

const emit = defineEmits<{
  toggleTheme: [];
  toggleFavorite: [];
  edit: [];
  delete: [];
  togglePassword: [];
  openUrl: [url: string];
  copySecret: [text: string, label: string];
}>();

const copiedField = ref<"" | "url" | "account" | "password" | "notes">("");
let copiedTimer: number | undefined;

function handleCopy(field: "url" | "account" | "password" | "notes", text: string, label: string) {
  if (!text) return;
  emit("copySecret", text, label);
  copiedField.value = field;
  window.clearTimeout(copiedTimer);
  copiedTimer = window.setTimeout(() => {
    copiedField.value = "";
  }, 1600);
}

watch(
  () => props.selected?.id,
  () => {
    copiedField.value = "";
    window.clearTimeout(copiedTimer);
  }
);

onBeforeUnmount(() => {
  window.clearTimeout(copiedTimer);
});

const passwordTokens = computed(() =>
  props.selected?.password ? tokenizePassword(props.selected.password) : []
);

function formatTs(raw: string) {
  return raw ? raw.slice(0, 16).replace("T", " ") : "";
}
</script>

<template>
  <section class="detail-pane" aria-label="条目详情">
    <div class="detail-chrome">
      <div class="detail-drag" data-tauri-drag-region></div>
      <WindowControls :theme="theme" @toggle-theme="emit('toggleTheme')" />
    </div>

    <div class="detail-scroll scroll-area">
      <div v-if="selected" class="detail-container">
      <header class="detail-hero">
        <div class="hero-identity">
          <span class="squircle-avatar lg" :data-tone="getAvatarTone(selected.title)">
            {{ getAvatarInitial(selected.title) }}
          </span>
          <div class="hero-text">
            <div class="hero-title-row">
              <h2>{{ selected.title }}</h2>
              <span class="category-chip">
                {{ selected.category_name ?? "未分类" }}
              </span>
            </div>
            <p class="hero-meta subtle small tnum">
              创建 {{ formatTs(selected.created_at) }} · 更新 {{ formatTs(selected.updated_at) }}
            </p>
          </div>
        </div>

        <div class="hero-actions">
          <button
            type="button"
            class="btn btn-sm btn-subtle"
            :class="{ 'is-fav': selected.is_favorite }"
            :aria-pressed="selected.is_favorite"
            @click="emit('toggleFavorite')"
          >
            <VaultIcon :name="selected.is_favorite ? 'star-filled' : 'star'" :size="14" class="fav-ico" />
            <span>{{ selected.is_favorite ? "已收藏" : "收藏" }}</span>
          </button>
          <button type="button" class="btn btn-sm" @click="emit('edit')">
            <VaultIcon name="pencil" :size="13" />
            <span>编辑</span>
          </button>
          <button type="button" class="btn btn-sm btn-danger-ghost" @click="emit('delete')">
            <VaultIcon name="trash" :size="13" />
            <span>删除</span>
          </button>
        </div>
      </header>

      <!-- 分组凭据容器 -->
      <div class="grouped-card">
        <!-- 网址 -->
        <div class="field-row">
          <div class="field-main">
            <div class="field-label">
              <VaultIcon name="globe" :size="13" />
              <span>网址</span>
            </div>
            <div class="field-value" :class="{ empty: !selected.url }">
              {{ selected.url || "（未设置）" }}
            </div>
          </div>
          <div v-if="selected.url" class="field-actions">
            <button
              type="button"
              class="btn btn-sm btn-ghost"
              title="在浏览器中打开"
              @click="emit('openUrl', selected.url)"
            >
              <VaultIcon name="external-link" :size="13" />
              <span>打开</span>
            </button>
            <button
              type="button"
              class="btn btn-sm btn-subtle"
              :class="{ 'btn-success-state': copiedField === 'url' }"
              @click="handleCopy('url', selected.url, '网址')"
            >
              <VaultIcon :name="copiedField === 'url' ? 'check' : 'copy'" :size="13" />
              <span>{{ copiedField === 'url' ? '已复制' : '复制' }}</span>
            </button>
          </div>
        </div>

        <!-- 账号 -->
        <div class="field-row">
          <div class="field-main">
            <div class="field-label">
              <VaultIcon name="user" :size="13" />
              <span>账号</span>
            </div>
            <div class="field-value" :class="{ empty: !selected.account }">
              {{ selected.account || "（未设置账号）" }}
            </div>
          </div>
          <div v-if="selected.account" class="field-actions">
            <button
              type="button"
              class="btn btn-sm btn-subtle"
              :class="{ 'btn-success-state': copiedField === 'account' }"
              @click="handleCopy('account', selected.account, '账号')"
            >
              <VaultIcon :name="copiedField === 'account' ? 'check' : 'copy'" :size="13" />
              <span>{{ copiedField === 'account' ? '已复制' : '复制' }}</span>
            </button>
          </div>
        </div>

        <!-- 密码 -->
        <div class="field-row">
          <div class="field-main">
            <div class="field-label">
              <VaultIcon name="key-round" :size="13" />
              <span>密码</span>
              <span
                v-if="strength && selected.password"
                class="strength-pill"
                :style="{ color: strength.color, borderColor: strength.color }"
              >
                {{ strength.label }}
              </span>
            </div>
            <div class="field-value" :class="{ empty: !selected.password }">
              <template v-if="!selected.password">（未设置密码）</template>
              <span v-else-if="pwdVisible" class="pwd-colored">
                <span
                  v-for="(tk, idx) in passwordTokens"
                  :key="idx"
                  :class="`ch-${tk.kind}`"
                >{{ tk.char }}</span>
              </span>
              <span v-else class="pwd-dots" aria-label="密码已隐藏">••••••••••••</span>
            </div>
            <p v-if="pwdVisible && selected.password" class="pwd-hint subtle small">
              明文 30 秒后自动收起，切换窗口立即收起
            </p>
          </div>
          <div v-if="selected.password" class="field-actions">
            <button
              type="button"
              class="btn btn-sm btn-ghost"
              @click="emit('togglePassword')"
            >
              <VaultIcon :name="pwdVisible ? 'eye-off' : 'eye'" :size="13" />
              <span>{{ pwdVisible ? "隐藏" : "显示" }}</span>
            </button>
            <button
              type="button"
              class="btn btn-sm btn-subtle"
              :class="{ 'btn-success-state': copiedField === 'password' }"
              @click="handleCopy('password', selected.password, '密码')"
            >
              <VaultIcon :name="copiedField === 'password' ? 'check' : 'copy'" :size="13" />
              <span>{{ copiedField === 'password' ? '已复制' : '复制' }}</span>
            </button>
          </div>
        </div>
      </div>

      <!-- 备注信息 -->
      <div v-if="selected.notes" class="notes-card">
        <div class="notes-head">
          <div class="field-label">
            <VaultIcon name="file-text" :size="13" />
            <span>备注信息</span>
          </div>
          <button
            type="button"
            class="btn btn-sm btn-ghost"
            :class="{ 'btn-success-state': copiedField === 'notes' }"
            @click="handleCopy('notes', selected.notes, '备注')"
          >
            <VaultIcon :name="copiedField === 'notes' ? 'check' : 'copy'" :size="13" />
            <span>{{ copiedField === 'notes' ? '已复制' : '复制' }}</span>
          </button>
        </div>
        <p class="notes-body">{{ selected.notes }}</p>
      </div>
    </div>

    <div v-else class="detail-empty">
      <div class="empty-shield">
        <VaultIcon name="shield-lock" :size="30" :stroke-width="1.6" />
      </div>
      <h3>选择条目查看详情</h3>
      <p class="muted">从中间列表选择任意账号，或使用快捷键快速开始</p>
      <div class="shortcut-grid">
        <div class="shortcut-item"><kbd class="kbd">Ctrl+F</kbd><span>搜索条目</span></div>
        <div class="shortcut-item"><kbd class="kbd">Ctrl+N</kbd><span>新建条目</span></div>
        <div class="shortcut-item"><kbd class="kbd">Ctrl+G</kbd><span>密码生成器</span></div>
        <div class="shortcut-item"><kbd class="kbd">Ctrl+L</kbd><span>立即锁定</span></div>
      </div>
    </div>
    </div>
  </section>
</template>

<style scoped>
.detail-pane {
  background: var(--bg-detail);
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.detail-chrome {
  height: var(--win-controls-h);
  flex: none;
  display: flex;
  align-items: stretch;
  justify-content: space-between;
}

.detail-drag {
  flex: 1;
  min-width: 32px;
}

.detail-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
  padding: 8px 24px 24px;
  display: flex;
  flex-direction: column;
}

.detail-container {
  max-width: 720px;
  width: 100%;
  margin: 0 auto;
}

.detail-hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px 16px;
  flex-wrap: wrap;
  padding-bottom: 18px;
}

.hero-identity {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 240px;
  flex: 1 1 260px;
}

.hero-text {
  min-width: 0;
  flex: 1;
}

.hero-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.hero-title-row h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.02em;
  word-break: break-word;
}

.category-chip {
  font-size: 11.5px;
  font-weight: 500;
  color: var(--text-secondary);
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: 999px;
  padding: 1px 9px;
  line-height: 20px;
  white-space: nowrap;
  flex: none;
}

.hero-meta {
  margin: 4px 0 0;
}

.hero-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  flex: none;
}

.is-fav {
  border-color: var(--warning-border);
  background: var(--warning-soft);
  color: var(--text-primary);
}

.is-fav .fav-ico {
  color: var(--warning);
}

.grouped-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-card);
}

.field-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 14px 18px;
}

.field-row + .field-row {
  border-top: 1px solid var(--border-subtle);
}

.field-main {
  flex: 1;
  min-width: 0;
}

.field-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-tertiary);
  margin-bottom: 5px;
}

.strength-pill {
  font-size: 10.5px;
  font-weight: 600;
  padding: 0 7px;
  line-height: 17px;
  border-radius: 999px;
  border: 1px solid currentColor;
  margin-left: 4px;
}

.field-value {
  font-size: 14.5px;
  color: var(--text-primary);
  word-break: break-all;
  user-select: text;
}

.field-value.empty {
  color: var(--text-tertiary);
  font-size: 13.5px;
}

.pwd-dots {
  font-family: var(--font-mono);
  letter-spacing: 0.14em;
  color: var(--text-secondary);
}

.pwd-hint {
  margin: 6px 0 0;
}

.field-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex: none;
}

.notes-card {
  margin-top: 14px;
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  padding: 14px 18px 16px;
  box-shadow: var(--shadow-card);
}

.notes-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}

.notes-head .field-label {
  margin-bottom: 0;
}

.notes-body {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.65;
  color: var(--text-primary);
  user-select: text;
}

/* 无选中空态 */
.detail-empty {
  margin: auto;
  text-align: center;
  max-width: 360px;
  padding: 24px;
}

.empty-shield {
  width: 60px;
  height: 60px;
  margin: 0 auto 14px;
  border-radius: 18px;
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  color: var(--text-tertiary);
  display: grid;
  place-items: center;
}

.detail-empty h3 {
  margin: 0 0 6px;
  font-size: 16px;
  font-weight: 600;
}

.detail-empty p {
  margin: 0 0 20px;
  font-size: 13px;
}

.shortcut-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.shortcut-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 11px;
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  font-size: 12px;
  color: var(--text-secondary);
}
</style>
