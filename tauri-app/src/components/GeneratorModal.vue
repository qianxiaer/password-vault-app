<script setup lang="ts">
import { computed } from "vue";
import type { GeneratorPrefs, Strength } from "../types";
import { tokenizePassword } from "../utils/passwordTokens";
import BaseDialog from "./BaseDialog.vue";
import VaultIcon from "./VaultIcon.vue";

const props = defineProps<{
  open: boolean;
  generated: string;
  strength: Strength | null;
  prefs: GeneratorPrefs;
}>();

const emit = defineEmits<{
  close: [];
  regenerate: [];
  copy: [];
  "update:prefs": [prefs: GeneratorPrefs];
}>();

const tokens = computed(() => tokenizePassword(props.generated));

function updatePref<K extends keyof GeneratorPrefs>(key: K, value: GeneratorPrefs[K]) {
  emit("update:prefs", { ...props.prefs, [key]: value });
  emit("regenerate");
}
</script>

<template>
  <BaseDialog :open="open" title="强密码生成器" @close="emit('close')">
    <div class="gen-preview">
      <div class="gen-code pwd-colored" title="点击换一个或右侧复制">
        <span v-for="(tk, idx) in tokens" :key="idx" :class="`ch-${tk.kind}`">{{ tk.char }}</span>
      </div>
      <div class="gen-actions">
        <button type="button" class="btn btn-sm" @click="emit('copy')">
          <VaultIcon name="copy" :size="13" />
          <span>复制</span>
        </button>
        <button type="button" class="btn btn-sm btn-primary" @click="emit('regenerate')">
          <VaultIcon name="refresh-cw" :size="13" />
          <span>换一个</span>
        </button>
      </div>
    </div>

    <div v-if="strength" class="strength-row">
      <div class="strength-track">
        <div
          class="strength-fill"
          :style="{ width: strength.score + '%', backgroundColor: strength.color }"
        ></div>
      </div>
      <span class="strength-label tnum" :style="{ color: strength.color }">
        {{ strength.label }} · {{ strength.score }}
      </span>
    </div>

    <div class="range-head">
      <label class="pv-field-label" for="gen-len-slider">密码长度</label>
      <span class="len-pill tnum">{{ prefs.length }} 位</span>
    </div>
    <input
      id="gen-len-slider"
      type="range"
      min="6"
      max="48"
      :value="prefs.length"
      class="len-slider"
      @input="updatePref('length', Number(($event.target as HTMLInputElement).value))"
    />
    <div class="range-scale subtle small tnum">
      <span>6</span>
      <span>16</span>
      <span>32</span>
      <span>48</span>
    </div>

    <div class="option-grid">
      <label class="option-tile">
        <input
          type="checkbox"
          :checked="prefs.use_upper"
          @change="updatePref('use_upper', ($event.target as HTMLInputElement).checked)"
        />
        <span>大写字母 <span class="subtle small">A-Z</span></span>
      </label>

      <label class="option-tile">
        <input
          type="checkbox"
          :checked="prefs.use_lower"
          @change="updatePref('use_lower', ($event.target as HTMLInputElement).checked)"
        />
        <span>小写字母 <span class="subtle small">a-z</span></span>
      </label>

      <label class="option-tile">
        <input
          type="checkbox"
          :checked="prefs.use_digits"
          @change="updatePref('use_digits', ($event.target as HTMLInputElement).checked)"
        />
        <span>数字 <span class="subtle small">0-9</span></span>
      </label>

      <label class="option-tile">
        <input
          type="checkbox"
          :checked="prefs.use_symbols"
          @change="updatePref('use_symbols', ($event.target as HTMLInputElement).checked)"
        />
        <span>符号 <span class="subtle small">@#_</span></span>
      </label>

      <label class="option-tile full-span">
        <input
          type="checkbox"
          :checked="prefs.exclude_ambiguous"
          @change="updatePref('exclude_ambiguous', ($event.target as HTMLInputElement).checked)"
        />
        <span>排除易混淆字符（1 / l / I、0 / O）</span>
      </label>
    </div>

    <template #footer>
      <button type="button" class="btn" @click="emit('close')">关闭</button>
    </template>
  </BaseDialog>
</template>

<style scoped>
.gen-preview {
  background: var(--bg-input);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.gen-code {
  font-size: 16.5px;
  line-height: 1.5;
  min-height: 26px;
}

.gen-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.range-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16px;
  margin-bottom: 6px;
}

.range-head .pv-field-label {
  margin: 0;
}

.len-pill {
  font-size: 12px;
  font-weight: 600;
  color: var(--accent);
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  border-radius: 999px;
  padding: 1px 9px;
}

.len-slider {
  width: 100%;
  margin: 2px 0 4px;
  cursor: pointer;
}

.range-scale {
  display: flex;
  justify-content: space-between;
}

.option-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-top: 16px;
}

.option-tile {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 11px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  cursor: pointer;
  font-size: 13px;
  transition: border-color var(--dur-fast) var(--ease-out);
}

@media (hover: hover) {
  .option-tile:hover {
    border-color: var(--border-default);
  }
}

.option-tile.full-span {
  grid-column: 1 / -1;
}

.option-tile input[type="checkbox"] {
  width: 15px;
  height: 15px;
  margin: 0;
  cursor: pointer;
}
</style>
