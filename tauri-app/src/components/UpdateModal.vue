<script setup lang="ts">
import { computed } from "vue";
import type { UpdateInfo } from "../types";
import BaseDialog from "./BaseDialog.vue";
import VaultIcon from "./VaultIcon.vue";

const props = defineProps<{
  open: boolean;
  version: string;
  updateInfo: UpdateInfo | null;
  busy: string;
  error: string;
  progress: { done: number; total: number } | null;
}>();

const emit = defineEmits<{
  close: [];
  check: [];
  downloadAndRestart: [];
}>();

const progressPercent = computed(() => {
  if (!props.progress || !props.progress.total) return 0;
  return Math.min(100, Math.round((props.progress.done / props.progress.total) * 100));
});
</script>

<template>
  <BaseDialog
    :open="open"
    :title="`检查更新（当前 v${version}）`"
    size="wide"
    @close="emit('close')"
  >
    <p class="update-desc muted">
      更新源：GitHub Releases（qianxiaer/password-vault-app），匿名检查，无需令牌。
      便携版走热替换，安装版走静默安装，下载后均校验 SHA-256 与版本号。
    </p>

    <div class="row action-bar">
      <button type="button" class="btn btn-primary" :disabled="!!busy" @click="emit('check')">
        <VaultIcon name="refresh-cw" :size="14" />
        <span>{{ busy === "check" ? "检查中…" : "检查更新" }}</span>
      </button>

      <button
        v-if="updateInfo?.has_update"
        type="button"
        class="btn btn-primary"
        :disabled="!!busy || (updateInfo.asset_kind === 'portable' && !updateInfo.can_hot_swap)"
        @click="emit('downloadAndRestart')"
      >
        <VaultIcon name="download" :size="14" />
        <span>
          {{
            busy === "download"
              ? "下载中…"
              : busy === "apply"
                ? "重启中…"
                : `一键更新到 v${updateInfo.latest_version} 并重启`
          }}
        </span>
      </button>
    </div>

    <div v-if="progress && busy === 'download'" class="progress-card">
      <div class="progress-head small tnum">
        <span>正在下载更新包…</span>
        <span>
          {{ (progress.done / 1048576).toFixed(1) }} MB
          <template v-if="progress.total"> / {{ (progress.total / 1048576).toFixed(1) }} MB ({{ progressPercent }}%)</template>
        </span>
      </div>
      <div class="strength-track">
        <div
          class="strength-fill"
          :style="{ width: (progress.total ? progressPercent : 35) + '%', backgroundColor: 'var(--accent)' }"
        ></div>
      </div>
    </div>

    <div v-if="updateInfo" class="update-result">
      <div v-if="updateInfo.has_update" class="banner info">
        <VaultIcon name="sparkles" :size="15" class="banner-icon" />
        <span>
          发现新版本 <strong>v{{ updateInfo.latest_version }}</strong>
          （{{ (updateInfo.asset_size / 1048576).toFixed(1) }} MB ·
          {{ updateInfo.asset_kind === "installer" ? "安装包" : "便携版" }}）
        </span>
      </div>
      <div v-else class="banner info">
        <VaultIcon name="check" :size="15" class="banner-icon" />
        <span>当前已是最新版本 v{{ updateInfo.latest_version }}。</span>
      </div>

      <div
        v-if="updateInfo.has_update && updateInfo.asset_kind === 'portable' && !updateInfo.can_hot_swap"
        class="banner warn"
      >
        <VaultIcon name="alert-triangle" :size="15" class="banner-icon" />
        <span>{{ updateInfo.writable_reason }}</span>
      </div>

      <pre v-if="updateInfo.notes" class="release-notes scroll-area">{{ updateInfo.notes }}</pre>
    </div>

    <div v-if="error" class="banner danger" role="alert">
      <VaultIcon name="alert-triangle" :size="15" class="banner-icon" />
      <span>{{ error }}</span>
    </div>

    <template #footer>
      <button type="button" class="btn" @click="emit('close')">关闭</button>
    </template>
  </BaseDialog>
</template>

<style scoped>
.update-desc {
  margin: 0 0 14px;
  line-height: 1.6;
}

.action-bar {
  flex-wrap: wrap;
}

.progress-card {
  margin-top: 14px;
  padding: 12px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
}

.progress-head {
  display: flex;
  justify-content: space-between;
  margin-bottom: 6px;
  color: var(--text-secondary);
}

.update-result {
  margin-top: 4px;
}

.release-notes {
  margin: 12px 0 0;
  padding: 12px 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  font-family: var(--font-sans);
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  max-height: 220px;
  overflow-y: auto;
}
</style>
