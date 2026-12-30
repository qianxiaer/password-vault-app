<script setup lang="ts">
import { ref, watch } from "vue";
import type { Category, ItemFormInput, Strength } from "../types";
import BaseDialog from "./BaseDialog.vue";
import VaultIcon from "./VaultIcon.vue";

const props = defineProps<{
  open: boolean;
  editingId: string | null;
  categories: Category[];
  initialForm: ItemFormInput;
  strength: Strength | null;
}>();

const emit = defineEmits<{
  close: [];
  save: [input: ItemFormInput];
  generatePassword: [];
  passwordChange: [password: string];
}>();

const form = ref<ItemFormInput>({
  title: "",
  category_id: "",
  url: "",
  account: "",
  password: "",
  notes: "",
  is_favorite: false,
});
const showPwd = ref(false);

watch(
  () => [props.open, props.initialForm] as const,
  ([isOpen, init]) => {
    if (isOpen) {
      form.value = {
        title: init.title,
        category_id: init.category_id ?? "",
        url: init.url,
        account: init.account,
        password: init.password,
        notes: init.notes,
        is_favorite: init.is_favorite,
      };
      showPwd.value = false;
    }
  },
  { immediate: true, deep: true }
);

function setGeneratedPassword(pwd: string) {
  form.value.password = pwd;
  showPwd.value = true;
}

defineExpose({ setGeneratedPassword });

function submitForm() {
  emit("save", {
    ...form.value,
    category_id: form.value.category_id || null,
  });
}
</script>

<template>
  <BaseDialog
    :open="open"
    :title="editingId ? '编辑条目' : '新建条目'"
    :close-on-backdrop="false"
    @close="emit('close')"
  >
    <form id="pv-item-form" @submit.prevent="submitForm">
      <label class="pv-field-label" for="item-title">标题 *</label>
      <input
        id="item-title"
        v-model="form.title"
        type="text"
        class="pv-input"
        placeholder="例如：GitHub、公司邮箱"
        autofocus
      />

      <div class="two-col">
        <div>
          <label class="pv-field-label" for="item-category">分类</label>
          <select id="item-category" v-model="form.category_id" class="pv-select">
            <option value="">未分类</option>
            <option v-for="cat in categories" :key="cat.id" :value="cat.id">
              {{ cat.name }}
            </option>
          </select>
        </div>
        <div>
          <label class="pv-field-label" for="item-url">网址</label>
          <input
            id="item-url"
            v-model="form.url"
            type="text"
            class="pv-input"
            placeholder="https://…"
          />
        </div>
      </div>

      <label class="pv-field-label" for="item-account">账号</label>
      <input
        id="item-account"
        v-model="form.account"
        type="text"
        class="pv-input"
        placeholder="例如：user@example.com 或手机号"
      />

      <label class="pv-field-label" for="item-password">密码</label>
      <div class="row">
        <div class="pwd-wrap grow">
          <input
            id="item-password"
            v-model="form.password"
            :type="showPwd ? 'text' : 'password'"
            class="pv-input mono pwd-input"
            placeholder="输入或点击右侧生成强密码"
            @input="emit('passwordChange', form.password)"
          />
          <button
            type="button"
            class="pwd-eye"
            :title="showPwd ? '隐藏密码' : '显示密码'"
            :aria-label="showPwd ? '隐藏密码' : '显示密码'"
            @click="showPwd = !showPwd"
          >
            <VaultIcon :name="showPwd ? 'eye-off' : 'eye'" :size="15" />
          </button>
        </div>
        <button type="button" class="btn" @click="emit('generatePassword')">
          <VaultIcon name="sparkles" :size="14" />
          <span>生成</span>
        </button>
      </div>

      <div v-if="strength" class="strength-row">
        <div class="strength-track">
          <div
            class="strength-fill"
            :style="{ width: strength.score + '%', backgroundColor: strength.color }"
          ></div>
        </div>
        <span class="strength-label tnum" :style="{ color: strength.color }">
          {{ strength.label }}
        </span>
      </div>

      <label class="pv-field-label" for="item-notes">备注</label>
      <textarea
        id="item-notes"
        v-model="form.notes"
        class="pv-textarea"
        rows="3"
        placeholder="备用邮箱、安全提示问题、API Key 或其他说明…"
      ></textarea>

      <label class="pv-check fav-toggle">
        <input v-model="form.is_favorite" type="checkbox" />
        <span>星标收藏此条目</span>
      </label>
    </form>

    <template #footer>
      <button type="button" class="btn btn-subtle" @click="emit('close')">取消</button>
      <button type="submit" form="pv-item-form" class="btn btn-primary">
        <VaultIcon name="check" :size="14" />
        <span>保存</span>
      </button>
    </template>
  </BaseDialog>
</template>

<style scoped>
.two-col {
  display: grid;
  grid-template-columns: 1fr 1.35fr;
  gap: 12px;
  margin-top: 14px;
}

.two-col .pv-field-label {
  margin-top: 0;
}

.pwd-wrap {
  position: relative;
}

.pwd-input {
  padding-right: 36px;
}

.pwd-eye {
  position: absolute;
  top: 50%;
  right: 5px;
  transform: translateY(-50%);
  width: 26px;
  height: 26px;
  border: none;
  border-radius: var(--radius-xs);
  background: transparent;
  color: var(--text-tertiary);
  display: grid;
  place-items: center;
}

@media (hover: hover) {
  .pwd-eye:hover {
    color: var(--text-primary);
    background: var(--bg-surface-elevated);
  }
}

.fav-toggle {
  margin-top: 14px;
}
</style>
