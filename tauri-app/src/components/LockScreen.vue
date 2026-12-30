<script setup lang="ts">
import { ref } from "vue";
import type { Strength, ThemeMode } from "../types";
import VaultIcon from "./VaultIcon.vue";
import WindowControls from "./WindowControls.vue";

defineProps<{
  initialized: boolean;
  version: string;
  theme: ThemeMode;
  masterInput: string;
  masterConfirm: string;
  masterError: string;
  masterStrength: Strength | null;
  busy?: boolean;
}>();

const emit = defineEmits<{
  toggleTheme: [];
  "update:masterInput": [value: string];
  "update:masterConfirm": [value: string];
  submit: [];
}>();

const showMaster = ref(false);
</script>

<template>
  <div class="lock-shell">
    <div class="lock-chrome">
      <div class="lock-drag" data-tauri-drag-region></div>
      <WindowControls :theme="theme" @toggle-theme="emit('toggleTheme')" />
    </div>

    <main class="lock-screen scroll-area">
      <div class="lock-card">
      <div class="lock-header">
        <div class="lock-emblem">
          <VaultIcon name="shield-lock" :size="24" :stroke-width="1.8" />
        </div>
        <h1>Password Vault</h1>
        <p class="muted lock-subtitle">
          {{ initialized ? "输入主密码以解锁本地加密保险箱" : "首次使用，请设置主密码（至少 8 位，建议 12 位以上）" }}
        </p>
      </div>

      <form class="lock-form" @submit.prevent="emit('submit')">
        <label class="pv-field-label" for="master-pwd-input">主密码</label>
        <div class="pwd-input-wrap">
          <input
            id="master-pwd-input"
            :value="masterInput"
            :type="showMaster ? 'text' : 'password'"
            class="pv-input has-trailing"
            placeholder="请输入主密码"
            autofocus
            autocomplete="current-password"
            @input="emit('update:masterInput', ($event.target as HTMLInputElement).value)"
          />
          <button
            type="button"
            class="pwd-toggle-btn"
            :title="showMaster ? '隐藏主密码' : '显示主密码'"
            :aria-label="showMaster ? '隐藏主密码' : '显示主密码'"
            @click="showMaster = !showMaster"
          >
            <VaultIcon :name="showMaster ? 'eye-off' : 'eye'" :size="15" />
          </button>
        </div>

        <div v-if="masterStrength" class="strength-row">
          <div class="strength-track">
            <div
              class="strength-fill"
              :style="{ width: masterStrength.score + '%', backgroundColor: masterStrength.color }"
            ></div>
          </div>
          <span class="strength-label tnum" :style="{ color: masterStrength.color }">
            {{ masterStrength.label }}
          </span>
        </div>

        <template v-if="!initialized">
          <label class="pv-field-label" for="master-pwd-confirm">确认主密码</label>
          <input
            id="master-pwd-confirm"
            :value="masterConfirm"
            :type="showMaster ? 'text' : 'password'"
            class="pv-input"
            placeholder="请再次输入主密码"
            autocomplete="new-password"
            @input="emit('update:masterConfirm', ($event.target as HTMLInputElement).value)"
          />
          <div class="banner warn">
            <VaultIcon name="alert-triangle" :size="15" class="banner-icon" />
            <span>主密码不可找回：忘记主密码将无法解开密码库，请务必妥善牢记。</span>
          </div>
        </template>

        <div v-if="masterError" class="banner danger" role="alert">
          <VaultIcon name="alert-triangle" :size="15" class="banner-icon" />
          <span>{{ masterError }}</span>
        </div>

        <button type="submit" class="btn btn-primary btn-lg submit-btn" :disabled="busy">
          <VaultIcon name="lock" :size="15" />
          <span>{{ initialized ? "解锁保险箱" : "设置主密码并进入" }}</span>
        </button>
      </form>

      <footer class="lock-footer subtle small tnum">
        <span>v{{ version }}</span>
        <span>·</span>
        <span>数据仅存本地 · AES-256-GCM 加密</span>
      </footer>
    </div>
    </main>
  </div>
</template>

<style scoped>
.lock-shell {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background-color: var(--bg-sidebar);
  background-image: var(--lock-glow);
}

.lock-chrome {
  height: var(--win-controls-h);
  flex: none;
  display: flex;
  align-items: stretch;
  justify-content: space-between;
}

.lock-drag {
  flex: 1;
  min-width: 40px;
}

.lock-screen {
  flex: 1;
  min-height: 0;
  display: grid;
  place-items: center;
  place-items: safe center;
  padding: 8px 24px 24px;
  overflow-y: auto;
  overscroll-behavior: contain;
}

.lock-card {
  width: min(410px, 92vw);
  background: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-xl);
  padding: 28px 28px 22px;
  box-shadow: var(--shadow-dialog);
}

.lock-header {
  text-align: center;
  margin-bottom: 18px;
}

.lock-emblem {
  width: 48px;
  height: 48px;
  margin: 0 auto 12px;
  border-radius: 14px;
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  color: var(--accent);
  display: grid;
  place-items: center;
}

.lock-header h1 {
  margin: 0 0 6px;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}

@media (max-height: 620px) {
  .lock-screen {
    padding: 12px 24px;
  }

  .lock-card {
    padding: 20px 24px 16px;
  }

  .lock-emblem {
    width: 40px;
    height: 40px;
    margin-bottom: 8px;
  }

  .lock-header {
    margin-bottom: 12px;
  }

  .submit-btn {
    margin-top: 14px;
  }

  .lock-footer {
    margin-top: 14px;
    padding-top: 10px;
  }
}

.lock-subtitle {
  margin: 0;
  font-size: 13px;
}

.pwd-input-wrap {
  position: relative;
}

.pv-input.has-trailing {
  padding-right: 38px;
}

.pwd-toggle-btn {
  position: absolute;
  top: 50%;
  right: 6px;
  transform: translateY(-50%);
  width: 28px;
  height: 28px;
  border: none;
  border-radius: var(--radius-xs);
  background: transparent;
  color: var(--text-tertiary);
  display: grid;
  place-items: center;
  transition: color var(--dur-fast) var(--ease-out), background var(--dur-fast) var(--ease-out);
}

@media (hover: hover) {
  .pwd-toggle-btn:hover {
    color: var(--text-primary);
    background: var(--bg-surface-elevated);
  }
}

.submit-btn {
  margin-top: 18px;
}

.lock-footer {
  margin-top: 20px;
  padding-top: 14px;
  border-top: 1px solid var(--border-subtle);
  display: flex;
  justify-content: center;
  gap: 8px;
}
</style>
