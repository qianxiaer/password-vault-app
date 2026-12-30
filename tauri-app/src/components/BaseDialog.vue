<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import VaultIcon from "./VaultIcon.vue";

const props = withDefaults(
  defineProps<{
    open: boolean;
    title: string;
    size?: "compact" | "normal" | "wide";
    closeOnBackdrop?: boolean;
  }>(),
  {
    size: "normal",
    closeOnBackdrop: true,
  }
);

const emit = defineEmits<{
  close: [];
}>();

const dialogEl = ref<HTMLDialogElement | null>(null);
const titleId = `pv-dlg-${Math.random().toString(36).slice(2, 9)}`;
let pressedOutside = false;

function syncOpenState(isOpen: boolean) {
  const el = dialogEl.value;
  if (!el) return;
  if (isOpen) {
    if (!el.open) {
      el.showModal();
    }
  } else if (el.open) {
    el.close();
  }
}

watch(
  () => props.open,
  (val) => {
    syncOpenState(val);
  }
);

onMounted(() => {
  syncOpenState(props.open);
});

function onCancel(e: Event) {
  e.preventDefault();
  emit("close");
}

function isOutsideDialog(e: PointerEvent, el: HTMLDialogElement): boolean {
  const r = el.getBoundingClientRect();
  return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
}

function onPointerDown(e: PointerEvent) {
  if (!props.closeOnBackdrop || !dialogEl.value) {
    pressedOutside = false;
    return;
  }
  pressedOutside = isOutsideDialog(e, dialogEl.value);
}

function onPointerUp(e: PointerEvent) {
  if (!props.closeOnBackdrop || !dialogEl.value) return;
  if (pressedOutside && isOutsideDialog(e, dialogEl.value)) {
    emit("close");
  }
  pressedOutside = false;
}
</script>

<template>
  <dialog
    ref="dialogEl"
    class="pv-dialog"
    :class="[size === 'wide' ? 'wide' : size === 'compact' ? 'compact' : '']"
    :aria-labelledby="titleId"
    @cancel="onCancel"
    @pointerdown="onPointerDown"
    @pointerup="onPointerUp"
  >
    <header class="dialog-header">
      <h2 :id="titleId" class="dialog-title">{{ title }}</h2>
      <button
        type="button"
        class="btn btn-ghost btn-icon"
        title="关闭 (Esc)"
        aria-label="关闭弹窗"
        @click="emit('close')"
      >
        <VaultIcon name="x" :size="15" />
      </button>
    </header>

    <div class="dialog-body scroll-area">
      <slot />
    </div>

    <footer v-if="$slots.footer" class="dialog-footer">
      <slot name="footer" />
    </footer>
  </dialog>
</template>
