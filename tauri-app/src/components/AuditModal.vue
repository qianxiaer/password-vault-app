<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { AuditReport } from "../types";
import BaseDialog from "./BaseDialog.vue";
import VaultIcon from "./VaultIcon.vue";

const props = defineProps<{
  open: boolean;
  report: AuditReport | null;
}>();

const emit = defineEmits<{
  close: [];
  jumpToItem: [id: string];
}>();

const filter = ref<"" | "weak" | "reused" | "empty">("");

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) filter.value = "";
  }
);

const filteredProblems = computed(() =>
  (props.report?.problems ?? []).filter(
    (p) => !filter.value || p.issues.includes(filter.value)
  )
);

function issueLabel(issue: string) {
  return { weak: "弱密码", reused: "重复使用", empty: "密码为空" }[issue] ?? issue;
}
</script>

<template>
  <BaseDialog
    :open="open"
    :title="report ? `安全检查（共 ${report.total} 条）` : '安全检查'"
    size="wide"
    @close="emit('close')"
  >
    <template v-if="report">
      <div class="stat-grid">
        <button
          type="button"
          class="stat-card"
          :class="{ active: filter === '' }"
          @click="filter = ''"
        >
          <span class="stat-num tnum">{{ report.problems.length }}</span>
          <span class="stat-label">全部问题</span>
        </button>
        <button
          type="button"
          class="stat-card"
          :class="{ active: filter === 'weak' }"
          @click="filter = 'weak'"
        >
          <span class="stat-num tnum is-warn">{{ report.weak }}</span>
          <span class="stat-label">弱密码</span>
        </button>
        <button
          type="button"
          class="stat-card"
          :class="{ active: filter === 'reused' }"
          @click="filter = 'reused'"
        >
          <span class="stat-num tnum is-warn">{{ report.reused }}</span>
          <span class="stat-label">重复使用</span>
        </button>
        <button
          type="button"
          class="stat-card"
          :class="{ active: filter === 'empty' }"
          @click="filter = 'empty'"
        >
          <span class="stat-num tnum is-danger">{{ report.empty }}</span>
          <span class="stat-label">密码为空</span>
        </button>
      </div>

      <div class="audit-list scroll-area">
        <button
          v-for="p in filteredProblems"
          :key="p.id"
          type="button"
          class="audit-row"
          @click="emit('jumpToItem', p.id)"
        >
          <div class="audit-main">
            <div class="audit-title">{{ p.title }}</div>
            <div class="audit-sub subtle small tnum">
              {{ p.category_name ?? "未分类" }} · 强度 {{ p.score }}（{{ p.label }}）
            </div>
          </div>
          <div class="audit-tags">
            <span
              v-for="issue in p.issues"
              :key="issue"
              class="issue-tag"
              :class="`tag-${issue}`"
            >
              {{ issueLabel(issue) }}{{ issue === "reused" && p.reuse_count ? ` ×${p.reuse_count}` : "" }}
            </span>
          </div>
        </button>

        <div v-if="!filteredProblems.length" class="audit-ok">
          <VaultIcon name="shield-check" :size="30" class="ok-ico" />
          <p class="ok-title">没有发现安全问题</p>
          <p class="subtle small">当前筛选范围内的账号密码均符合安全建议</p>
        </div>
      </div>
    </template>

    <template #footer>
      <button type="button" class="btn" @click="emit('close')">关闭</button>
    </template>
  </BaseDialog>
</template>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-bottom: 14px;
}

.stat-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  text-align: left;
  transition: border-color var(--dur-fast) var(--ease-out), background var(--dur-fast) var(--ease-out);
}

@media (hover: hover) {
  .stat-card:hover {
    border-color: var(--border-default);
  }
}

.stat-card.active {
  border-color: var(--accent-border);
  background: var(--accent-soft);
}

.stat-num {
  font-size: 20px;
  font-weight: 700;
  line-height: 1.2;
}

.stat-num.is-warn {
  color: var(--warning);
}

.stat-num.is-danger {
  color: var(--danger);
}

.stat-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.audit-list {
  max-height: 44vh;
  overflow-y: auto;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: var(--bg-input);
}

.audit-row {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 13px;
  border: none;
  background: transparent;
  text-align: left;
  transition: background var(--dur-fast) var(--ease-out);
}

.audit-row + .audit-row {
  border-top: 1px solid var(--border-subtle);
}

@media (hover: hover) {
  .audit-row:hover {
    background: var(--bg-surface-elevated);
  }
}

.audit-main {
  min-width: 0;
  flex: 1;
}

.audit-title {
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.audit-sub {
  margin-top: 2px;
}

.audit-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  flex: none;
}

.issue-tag {
  font-size: 11.5px;
  font-weight: 500;
  padding: 2px 9px;
  border-radius: 999px;
  white-space: nowrap;
}

.tag-weak,
.tag-reused {
  background: var(--warning-soft);
  color: var(--warning);
  border: 1px solid var(--warning-border);
}

.tag-empty {
  background: var(--danger-soft);
  color: var(--danger);
  border: 1px solid var(--danger-border);
}

.audit-ok {
  padding: 36px 16px;
  text-align: center;
}

.ok-ico {
  color: var(--success);
  margin-bottom: 8px;
}

.ok-title {
  margin: 0 0 4px;
  font-weight: 600;
}
</style>
