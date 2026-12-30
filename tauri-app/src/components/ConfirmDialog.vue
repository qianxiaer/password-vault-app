<script setup lang="ts">
import { ref, watch } from "vue";
import type { ConfirmDialogState } from "../types";
import BaseDialog from "./BaseDialog.vue";
import VaultIcon from "./VaultIcon.vue";

const props = defineProps<{
  state: ConfirmDialogState;
}>();

const emit = defineEmits<{
  resolve: [result: boolean | string | null];
}>();

const promptValue = ref("");

watch(
  () => [props.state.open, props.state.inputValue] as const,
  ([isOpen, initVal]) => {
    if (isOpen) {
      promptValue.value = initVal;
    }
  },
  { immediate: true }
);

function handleCancel() {
  if (props.state.mode === "prompt") {
    emit("resolve", null);
  } else {
    emit("resolve", false);
  }
}

function handleConfirm() {
  if (props.state.mode === "prompt") {
    emit("resolve", promptValue.value);
  } else {
    emit("resolve", true);
  }
}
</script>

<template>
  <BaseDialog
    :open="state.open"
    :title="state.title"
    size="compact"
    :close-on-backdrop="state.mode !== 'confirm' || !state.danger"
    @close="handleCancel"
  >
    <div class="confirm-content">
      <div
        v-if="state.tone"
        class="confirm-badge"
        :class="`tone-${state.tone}`"
      >
        <VaultIcon
          :name="
            state.tone === 'danger' || state.tone === 'warning'
              ? 'alert-triangle'
              : state.tone === 'success'
                ? 'check'
                : 'info'
          "
          :size="18"
        />
      </div>
      <div class="confirm-text">
        <p class="confirm-message">{{ state.message }}</p>
        <pre v-if="state.detail" class="confirm-detail scroll-area">{{ state.detail }}</pre>
      </div>
    </div>

    <div v-if="state.mode === 'prompt'" class="prompt-wrap">
      <input
        v-model="promptValue"
        type="text"
        class="pv-input"
        :placeholder="state.inputPlaceholder"
        autofocus
        @keyup.enter="handleConfirm"
      />
    </div>

    <template #footer>
      <button
        v-if="state.mode !== 'alert'"
        type="button"
        class="btn btn-subtle"
        :autofocus="state.danger"
        @click="handleCancel"
      >
        {{ state.cancelText }}
      </button>
      <button
        type="button"
        class="btn"
        :class="state.danger ? 'btn-danger' : 'btn-primary'"
        :autofocus="!state.danger && state.mode !== 'prompt'"
        @click="handleConfirm"
      >
        {{ state.confirmText }}
      </button>
    </template>
  </BaseDialog>
</template>

<style scoped>
.confirm-content {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.confirm-badge {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  flex: none;
}

.tone-info {
  background: var(--accent-soft);
  color: var(--accent);
}

.tone-success {
  background: var(--success-soft);
  color: var(--success);
}

.tone-warning {
  background: var(--warning-soft);
  color: var(--warning);
}

.tone-danger {
  background: var(--danger-soft);
  color: var(--danger);
}

.confirm-text {
  flex: 1;
  min-width: 0;
}

.confirm-message {
  margin: 0;
  line-height: 1.6;
  white-space: pre-wrap;
}

.confirm-detail {
  margin: 10px 0 0;
  padding: 9px 11px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 140px;
  overflow-y: auto;
  user-select: text;
}

.prompt-wrap {
  margin-top: 12px;
}
</style>
