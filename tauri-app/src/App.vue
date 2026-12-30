<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { open as openDialog, save as saveDialog } from "@tauri-apps/plugin-dialog";
import type {
  AuditReport,
  Category,
  ConfirmDialogState,
  Counts,
  GeneratorPrefs,
  ItemDetail as ItemDetailType,
  ItemFormInput,
  ItemSummary,
  Strength,
  ThemeMode,
  UpdateInfo,
} from "./types";
import { isTauriEnv } from "./utils/windowBridge";
import AuditModal from "./components/AuditModal.vue";
import CategoriesModal from "./components/CategoriesModal.vue";
import ConfirmDialog from "./components/ConfirmDialog.vue";
import GeneratorModal from "./components/GeneratorModal.vue";
import ItemDetail from "./components/ItemDetail.vue";
import ItemList from "./components/ItemList.vue";
import ItemModal from "./components/ItemModal.vue";
import LockScreen from "./components/LockScreen.vue";
import Sidebar from "./components/Sidebar.vue";
import UpdateModal from "./components/UpdateModal.vue";
import VaultIcon from "./components/VaultIcon.vue";

function loadTheme(): ThemeMode {
  try {
    const saved = localStorage.getItem("pv-theme");
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    /* ignore */
  }
  return "dark";
}

const theme = ref<ThemeMode>(loadTheme());

function applyTheme(mode: ThemeMode) {
  document.documentElement.dataset.theme = mode;
  document.documentElement.style.colorScheme = mode;
}

function toggleTheme() {
  theme.value = theme.value === "dark" ? "light" : "dark";
  applyTheme(theme.value);
  try {
    localStorage.setItem("pv-theme", theme.value);
  } catch {
    /* ignore */
  }
}

const initialized = ref(false);
const unlocked = ref(false);
const version = ref("1.0.2");
const masterInput = ref("");
const masterConfirm = ref("");
const masterError = ref("");
const masterStrength = ref<Strength | null>(null);
const unlockBusy = ref(false);

const categories = ref<Category[]>([]);
const counts = ref<Counts>({ total: 0, favorites: 0, uncategorized: 0 });
const auditCount = ref(0);
const nav = ref<string>("__all__");
const keyword = ref("");
const items = ref<ItemSummary[]>([]);
const selected = ref<ItemDetailType | null>(null);
const selectedStrength = ref<Strength | null>(null);
const pwdVisible = ref(false);
let pwdHideTimer: number | undefined;

const toast = ref<{ text: string; isError: boolean } | null>(null);
let toastTimer: number | undefined;

const modal = ref<"" | "item" | "generator" | "categories" | "audit" | "update">("");
const editingId = ref<string | null>(null);
const itemFormInit = ref<ItemFormInput>({
  title: "",
  category_id: "",
  url: "",
  account: "",
  password: "",
  notes: "",
  is_favorite: false,
});
const formStrength = ref<Strength | null>(null);
const itemModalRef = ref<InstanceType<typeof ItemModal> | null>(null);
const itemListRef = ref<InstanceType<typeof ItemList> | null>(null);

const gen = ref<GeneratorPrefs>(loadGenPrefs());
const generated = ref("");
const genStrength = ref<Strength | null>(null);

const auditReport = ref<AuditReport | null>(null);

const updateInfo = ref<UpdateInfo | null>(null);
const updateBusy = ref("");
const updateError = ref("");
const downloadProgress = ref<{ done: number; total: number } | null>(null);

const confirmState = ref<ConfirmDialogState>({
  open: false,
  mode: "confirm",
  title: "",
  message: "",
  confirmText: "确定",
  cancelText: "取消",
  inputValue: "",
});
let confirmResolver: ((value: boolean | string | null) => void) | null = null;

let searchTimer: number | undefined;
let idleTimer: number | undefined;
let lastActivity = 0;

function loadGenPrefs(): GeneratorPrefs {
  try {
    const raw = localStorage.getItem("generator-prefs");
    if (raw) {
      return {
        length: 16,
        use_upper: true,
        use_lower: true,
        use_digits: true,
        use_symbols: false,
        exclude_ambiguous: false,
        ...JSON.parse(raw),
      };
    }
  } catch {
    /* ignore */
  }
  return {
    length: 16,
    use_upper: true,
    use_lower: true,
    use_digits: true,
    use_symbols: false,
    exclude_ambiguous: false,
  };
}

function showToast(text: string, isError = false) {
  toast.value = { text, isError };
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    toast.value = null;
  }, 2600);
}

function openDialogPromise<T extends boolean | string | null>(
  opts: Partial<ConfirmDialogState> & { mode: ConfirmDialogState["mode"]; title: string; message: string }
): Promise<T> {
  return new Promise((resolve) => {
    confirmResolver = (res) => resolve(res as T);
    confirmState.value = {
      open: true,
      mode: opts.mode,
      title: opts.title,
      message: opts.message,
      detail: opts.detail,
      confirmText: opts.confirmText ?? "确定",
      cancelText: opts.cancelText ?? "取消",
      danger: opts.danger ?? false,
      tone: opts.tone ?? (opts.danger ? "danger" : "info"),
      inputValue: opts.inputValue ?? "",
      inputPlaceholder: opts.inputPlaceholder,
    };
  });
}

function resolveConfirmDialog(result: boolean | string | null) {
  confirmState.value.open = false;
  const resolver = confirmResolver;
  confirmResolver = null;
  resolver?.(result);
}

function askConfirm(opts: {
  title: string;
  message: string;
  detail?: string;
  confirmText?: string;
  cancelText?: string;
  danger?: boolean;
  tone?: ConfirmDialogState["tone"];
}): Promise<boolean> {
  return openDialogPromise<boolean>({ mode: "confirm", ...opts });
}

async function showAlert(opts: {
  title: string;
  message: string;
  detail?: string;
  tone?: ConfirmDialogState["tone"];
}): Promise<void> {
  await openDialogPromise<boolean>({ mode: "alert", confirmText: "知道了", ...opts });
}

function askPrompt(opts: {
  title: string;
  message: string;
  inputValue?: string;
  inputPlaceholder?: string;
  confirmText?: string;
}): Promise<string | null> {
  return openDialogPromise<string | null>({ mode: "prompt", ...opts });
}

async function refreshStatus() {
  if (!isTauriEnv()) return;
  try {
    const s = await invoke<{ initialized: boolean; unlocked: boolean; version: string }>("vault_status");
    initialized.value = s.initialized;
    unlocked.value = s.unlocked;
    version.value = s.version;
  } catch {
    /* ignore in preview */
  }
}

async function submitMaster() {
  masterError.value = "";
  unlockBusy.value = true;
  try {
    if (!initialized.value) {
      if (masterInput.value !== masterConfirm.value) {
        masterError.value = "两次输入的主密码不一致";
        return;
      }
      await invoke("setup_master_password", { password: masterInput.value });
    } else {
      await invoke("unlock", { password: masterInput.value });
    }
    masterInput.value = "";
    masterConfirm.value = "";
    await refreshStatus();
    await reloadAll();
    startIdleTimer();
    showToast("保险箱已解锁");
  } catch (e) {
    masterError.value = String(e);
  } finally {
    unlockBusy.value = false;
  }
}

watch(masterInput, async (v) => {
  if (!v || !isTauriEnv()) {
    masterStrength.value = null;
    return;
  }
  try {
    masterStrength.value = await invoke<Strength>("password_strength", { password: v });
  } catch {
    masterStrength.value = null;
  }
});

async function lockVault(auto = false) {
  hidePassword();
  selected.value = null;
  selectedStrength.value = null;
  items.value = [];
  modal.value = "";
  if (confirmState.value.open) {
    resolveConfirmDialog(null);
  }
  if (isTauriEnv()) {
    await invoke("lock");
  }
  await refreshStatus();
  if (auto) {
    masterError.value = "已因长时间无操作自动锁定，请重新输入主密码";
  }
}

function startIdleTimer() {
  window.clearTimeout(idleTimer);
  idleTimer = window.setTimeout(() => {
    if (!unlocked.value) return;
    if (modal.value || confirmState.value.open) {
      startIdleTimer();
      return;
    }
    void lockVault(true);
  }, 5 * 60 * 1000);
}

function onActivity() {
  if (!unlocked.value) return;
  const now = Date.now();
  if (now - lastActivity >= 1000) {
    lastActivity = now;
    startIdleTimer();
  }
}

async function reloadAll(preferredId?: string) {
  categories.value = await invoke<Category[]>("list_categories");
  counts.value = await invoke<Counts>("get_counts");
  const report = await invoke<AuditReport>("audit");
  auditCount.value = report.problems.length;
  await reloadItems(preferredId);
}

async function reloadItems(preferredId?: string) {
  const favoriteOnly = nav.value === "__favorites__";
  const categoryId = favoriteOnly ? null : nav.value;
  items.value = await invoke<ItemSummary[]>("list_items", {
    categoryId,
    favoriteOnly,
    keyword: keyword.value,
  });
  const target = preferredId ?? selected.value?.id;
  const found = items.value.find((i) => i.id === target) ?? items.value[0];
  if (found) {
    await selectItem(found.id);
  } else {
    selected.value = null;
    selectedStrength.value = null;
    hidePassword();
  }
}

async function selectItem(id: string) {
  hidePassword();
  const detail = await invoke<ItemDetailType>("get_item", { id });
  selected.value = detail;
  if (detail.password) {
    try {
      selectedStrength.value = await invoke<Strength>("password_strength", { password: detail.password });
    } catch {
      selectedStrength.value = null;
    }
  } else {
    selectedStrength.value = null;
  }
}

function selectNav(value: string) {
  nav.value = value;
  void reloadItems();
}

watch(keyword, () => {
  window.clearTimeout(searchTimer);
  searchTimer = window.setTimeout(() => void reloadItems(), 200);
});

function hidePassword() {
  pwdVisible.value = false;
  window.clearTimeout(pwdHideTimer);
}

function togglePassword() {
  if (pwdVisible.value) {
    hidePassword();
    return;
  }
  pwdVisible.value = true;
  window.clearTimeout(pwdHideTimer);
  pwdHideTimer = window.setTimeout(hidePassword, 30_000);
}

async function copySecret(text: string, label: string) {
  if (!text) return;
  await invoke("copy_secret", { text });
  showToast(`已复制${label}，45 秒后自动清空剪贴板`);
}

async function toggleFavorite() {
  if (!selected.value) return;
  await invoke("toggle_favorite", { id: selected.value.id });
  await reloadAll(selected.value.id);
}

async function evaluateFormStrength(pwd: string) {
  if (!pwd) {
    formStrength.value = null;
    return;
  }
  try {
    formStrength.value = await invoke<Strength>("password_strength", { password: pwd });
  } catch {
    formStrength.value = null;
  }
}

function openAdd() {
  editingId.value = null;
  itemFormInit.value = {
    title: "",
    category_id: nav.value.startsWith("__") ? "" : nav.value,
    url: "",
    account: "",
    password: "",
    notes: "",
    is_favorite: false,
  };
  formStrength.value = null;
  modal.value = "item";
}

function openEdit() {
  if (!selected.value) return;
  editingId.value = selected.value.id;
  itemFormInit.value = {
    title: selected.value.title,
    category_id: selected.value.category_id ?? "",
    url: selected.value.url,
    account: selected.value.account,
    password: selected.value.password,
    notes: selected.value.notes,
    is_favorite: selected.value.is_favorite,
  };
  void evaluateFormStrength(selected.value.password);
  modal.value = "item";
}

async function quickGenerate() {
  const pwd = await invoke<string>("generate_password", { input: gen.value });
  itemModalRef.value?.setGeneratedPassword(pwd);
  await evaluateFormStrength(pwd);
}

async function saveItem(input: ItemFormInput) {
  try {
    let id: string;
    if (editingId.value) {
      await invoke("update_item", { id: editingId.value, input });
      id = editingId.value;
    } else {
      id = await invoke<string>("add_item", { input });
    }
    modal.value = "";
    await reloadAll(id);
    showToast("条目已保存");
  } catch (e) {
    showToast(String(e), true);
  }
}

async function deleteItem() {
  if (!selected.value) return;
  const target = selected.value;
  const ok = await askConfirm({
    title: "删除条目",
    message: `确定删除条目「${target.title}」吗？此操作不可恢复。`,
    confirmText: "确认删除",
    cancelText: "保留",
    danger: true,
    tone: "danger",
  });
  if (!ok) return;
  await invoke("delete_item", { id: target.id });
  selected.value = null;
  selectedStrength.value = null;
  await reloadAll();
  showToast(`已删除条目：${target.title}`);
}

async function openGenerator() {
  modal.value = "generator";
  await regenerate();
}

async function regenerate() {
  generated.value = await invoke<string>("generate_password", { input: gen.value });
  genStrength.value = await invoke<Strength>("password_strength", { password: generated.value });
  try {
    localStorage.setItem("generator-prefs", JSON.stringify(gen.value));
  } catch {
    /* ignore */
  }
}

async function openAudit() {
  auditReport.value = await invoke<AuditReport>("audit");
  modal.value = "audit";
}

async function jumpToItem(id: string) {
  modal.value = "";
  nav.value = "__all__";
  keyword.value = "";
  await reloadItems(id);
}

async function addCategory(name: string) {
  try {
    await invoke("add_category", { name });
    await reloadAll(selected.value?.id);
  } catch (e) {
    showToast(String(e), true);
  }
}

async function renameCategoryInline(cat: Category, newName: string) {
  try {
    await invoke("rename_category", { id: cat.id, name: newName });
    await reloadAll(selected.value?.id);
    showToast("分类已重命名");
  } catch (e) {
    showToast(String(e), true);
  }
}

async function promptRenameCategory(cat: Category) {
  const res = await askPrompt({
    title: "重命名分类",
    message: `请输入「${cat.name}」的新名称：`,
    inputValue: cat.name,
    inputPlaceholder: "分类名称",
    confirmText: "保存名称",
  });
  if (!res) return;
  const trimmed = res.trim();
  if (!trimmed || trimmed === cat.name) return;
  await renameCategoryInline(cat, trimmed);
}

async function deleteCategory(cat: Category) {
  const ok = await askConfirm({
    title: "删除分类",
    message: `确定删除分类「${cat.name}」吗？其中的条目将移至未分类，不会丢失。`,
    confirmText: "删除分类",
    cancelText: "取消",
    danger: true,
    tone: "warning",
  });
  if (!ok) return;
  await invoke("delete_category", { id: cat.id });
  if (nav.value === cat.id) nav.value = "__all__";
  await reloadAll(selected.value?.id);
}

async function moveCategory(cat: Category, direction: number) {
  await invoke("move_category", { id: cat.id, direction });
  await reloadAll(selected.value?.id);
}

async function backup() {
  const stamp = new Date().toISOString().replace(/[-:T]/g, "").slice(0, 15);
  const dest = await saveDialog({
    title: "导出加密数据库备份",
    defaultPath: `vault_backup_${stamp}.db`,
    filters: [{ name: "SQLite 数据库", extensions: ["db"] }],
  });
  if (!dest) return;
  try {
    const msg = await invoke<string>("export_backup", { dest });
    await showAlert({
      title: "备份成功",
      message: "加密数据库已安全导出：",
      detail: `${dest}\n\n${msg}`,
      tone: "success",
    });
  } catch (e) {
    await showAlert({
      title: "备份失败",
      message: String(e),
      tone: "danger",
    });
  }
}

async function restore() {
  const src = await openDialog({
    title: "选择要还原的备份文件",
    multiple: false,
    filters: [{ name: "SQLite 数据库", extensions: ["db"] }],
  });
  if (!src || typeof src !== "string") return;
  try {
    const msg = await invoke<string>("validate_backup", { path: src });
    const ok = await askConfirm({
      title: "从备份还原",
      message:
        "即将用这份备份覆盖当前密码库。还原前会自动为当前数据库保存一份安全副本；还原后需要用该备份当时的主密码重新解锁。",
      detail: `备份内容：${msg}\n备份文件：${src}`,
      confirmText: "继续还原",
      cancelText: "取消",
      danger: true,
      tone: "warning",
    });
    if (!ok) return;
    const safety = await invoke<string>("restore_backup", { src });
    selected.value = null;
    selectedStrength.value = null;
    items.value = [];
    await refreshStatus();
    await showAlert({
      title: "还原完成",
      message: "请使用该备份当时的主密码重新解锁。还原前的数据库已另存为：",
      detail: safety,
      tone: "success",
    });
  } catch (e) {
    await showAlert({
      title: "无法还原",
      message: String(e),
      tone: "danger",
    });
  }
}

function openUpdate() {
  modal.value = "update";
  updateError.value = "";
}

async function checkUpdate() {
  updateBusy.value = "check";
  updateError.value = "";
  try {
    updateInfo.value = await invoke<UpdateInfo>("check_for_updates");
  } catch (e) {
    updateError.value = String(e);
    updateInfo.value = null;
  } finally {
    updateBusy.value = "";
  }
}

async function downloadAndRestart() {
  if (!updateInfo.value?.has_update) return;
  const ok = await askConfirm({
    title: `更新到 v${updateInfo.value.latest_version}`,
    message:
      "更新包会先校验 SHA-256 与版本号，校验通过后替换程序并自动重启，密码库数据不受影响。确定现在更新吗？",
    confirmText: "下载并重启",
    cancelText: "稍后再说",
    tone: "info",
  });
  if (!ok) return;
  updateBusy.value = "download";
  updateError.value = "";
  downloadProgress.value = null;
  try {
    const sessionId = await invoke<string>("download_update");
    updateBusy.value = "apply";
    await invoke("apply_update_and_restart", { sessionId });
  } catch (e) {
    updateError.value = String(e);
    updateBusy.value = "";
  }
}

function handleOpenDataFolder() {
  invoke("open_data_folder").catch((e) => showToast(String(e), true));
}

function handleOpenUrl(url: string) {
  invoke("open_url", { url }).catch((e) => showToast(String(e), true));
}

function onKeydown(e: KeyboardEvent) {
  onActivity();
  if (!unlocked.value) return;
  if (e.ctrlKey && e.key.toLowerCase() === "f") {
    e.preventDefault();
    itemListRef.value?.focusSearch();
  } else if (e.ctrlKey && e.key.toLowerCase() === "n") {
    e.preventDefault();
    openAdd();
  } else if (e.ctrlKey && e.key.toLowerCase() === "g") {
    e.preventDefault();
    void openGenerator();
  } else if (e.ctrlKey && e.key.toLowerCase() === "l") {
    e.preventDefault();
    void lockVault();
  } else if (modal.value === "categories" && e.ctrlKey && e.key === "ArrowUp") {
    e.preventDefault();
  }
}

function onBlur() {
  hidePassword();
}

let unlistenProgress: (() => void) | undefined;

onMounted(async () => {
  applyTheme(theme.value);
  await refreshStatus();
  if (unlocked.value) {
    await reloadAll();
    startIdleTimer();
  }
  window.addEventListener("keydown", onKeydown);
  window.addEventListener("mousemove", onActivity);
  window.addEventListener("mousedown", onActivity);
  window.addEventListener("wheel", onActivity);
  window.addEventListener("blur", onBlur);

  if (isTauriEnv()) {
    try {
      unlistenProgress = await listen<{ done: number; total: number }>(
        "update-progress",
        (e) => {
          downloadProgress.value = e.payload;
        }
      );
    } catch {
      /* ignore in preview */
    }
  }
});

onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKeydown);
  window.removeEventListener("mousemove", onActivity);
  window.removeEventListener("mousedown", onActivity);
  window.removeEventListener("wheel", onActivity);
  window.removeEventListener("blur", onBlur);
  unlistenProgress?.();
});

const viewLabel = computed(() => {
  if (nav.value === "__all__") return "全部条目";
  if (nav.value === "__favorites__") return "星标收藏";
  if (nav.value === "__uncategorized__") return "未分类";
  return categories.value.find((c) => c.id === nav.value)?.name ?? "条目";
});
</script>

<template>
  <div class="app-root">
    <LockScreen
      v-if="!unlocked"
      v-model:master-input="masterInput"
      v-model:master-confirm="masterConfirm"
      :initialized="initialized"
      :version="version"
      :theme="theme"
      :master-error="masterError"
      :master-strength="masterStrength"
      :busy="unlockBusy"
      @toggle-theme="toggleTheme"
      @submit="submitMaster"
    />

    <div v-else class="app-shell">
      <Sidebar
        :version="version"
        :nav="nav"
        :counts="counts"
        :categories="categories"
        :audit-count="auditCount"
        @select-nav="selectNav"
        @open-categories="modal = 'categories'"
        @rename-category="promptRenameCategory"
        @open-audit="openAudit"
        @open-generator="openGenerator"
        @open-data-folder="handleOpenDataFolder"
        @backup="backup"
        @restore="restore"
        @open-update="openUpdate"
        @lock="lockVault()"
      />

      <ItemList
        ref="itemListRef"
        v-model:keyword="keyword"
        :view-label="viewLabel"
        :items="items"
        :selected-id="selected?.id ?? null"
        @select-item="selectItem"
        @add-item="openAdd"
      />

      <ItemDetail
        :selected="selected"
        :pwd-visible="pwdVisible"
        :strength="selectedStrength"
        :theme="theme"
        @toggle-theme="toggleTheme"
        @toggle-favorite="toggleFavorite"
        @edit="openEdit"
        @delete="deleteItem"
        @toggle-password="togglePassword"
        @open-url="handleOpenUrl"
        @copy-secret="copySecret"
      />
    </div>

    <ItemModal
      ref="itemModalRef"
      :open="modal === 'item'"
      :editing-id="editingId"
      :categories="categories"
      :initial-form="itemFormInit"
      :strength="formStrength"
      @close="modal = ''"
      @save="saveItem"
      @generate-password="quickGenerate"
      @password-change="evaluateFormStrength"
    />

    <GeneratorModal
      v-model:prefs="gen"
      :open="modal === 'generator'"
      :generated="generated"
      :strength="genStrength"
      @close="modal = ''"
      @regenerate="regenerate"
      @copy="copySecret(generated, '生成密码')"
    />

    <CategoriesModal
      :open="modal === 'categories'"
      :categories="categories"
      @close="modal = ''"
      @add="addCategory"
      @rename="renameCategoryInline"
      @delete="deleteCategory"
      @move="moveCategory"
    />

    <AuditModal
      :open="modal === 'audit'"
      :report="auditReport"
      @close="modal = ''"
      @jump-to-item="jumpToItem"
    />

    <UpdateModal
      :open="modal === 'update'"
      :version="version"
      :update-info="updateInfo"
      :busy="updateBusy"
      :error="updateError"
      :progress="downloadProgress"
      @close="modal = ''"
      @check="checkUpdate"
      @download-and-restart="downloadAndRestart"
    />

    <ConfirmDialog :state="confirmState" @resolve="resolveConfirmDialog" />

    <div
      v-if="toast"
      class="pv-toast"
      :class="{ 'is-error': toast.isError }"
      role="status"
      aria-live="polite"
    >
      <VaultIcon :name="toast.isError ? 'alert-triangle' : 'check'" :size="15" class="toast-icon" />
      <span>{{ toast.text }}</span>
    </div>
  </div>
</template>

<style scoped>
.app-root {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--bg-detail);
}

.app-shell {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 232px 304px 1fr;
}

@media (max-width: 980px) {
  .app-shell {
    grid-template-columns: 210px 264px 1fr;
  }
}
</style>
