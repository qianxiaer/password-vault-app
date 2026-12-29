<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { open as openDialog, save as saveDialog } from "@tauri-apps/plugin-dialog";

interface Category { id: string; name: string; sort_order: number; item_count: number }
interface Counts { total: number; favorites: number; uncategorized: number }
interface ItemSummary {
  id: string; title: string; category_id: string | null; category_name: string | null;
  url: string; account: string; is_favorite: boolean; updated_at: string;
}
interface ItemDetail extends ItemSummary {
  password: string; notes: string; created_at: string;
}
interface Strength { score: number; label: string; color: string }
interface AuditProblem {
  id: string; title: string; category_name: string | null;
  score: number; label: string; issues: string[]; reuse_count: number | null;
}
interface AuditReport { total: number; problems: AuditProblem[]; weak: number; reused: number; empty: number }
interface UpdateInfo {
  current_version: string; latest_version: string; tag_name: string; notes: string;
  html_url: string | null; has_update: boolean; asset_size: number;
  can_hot_swap: boolean; writable_reason: string | null; via_api: boolean;
}

const initialized = ref(false);
const unlocked = ref(false);
const version = ref("");
const masterInput = ref("");
const masterConfirm = ref("");
const masterError = ref("");
const masterStrength = ref<Strength | null>(null);
const showMaster = ref(false);

const categories = ref<Category[]>([]);
const counts = ref<Counts>({ total: 0, favorites: 0, uncategorized: 0 });
const auditCount = ref(0);
const nav = ref<string>("__all__"); // __all__ | __favorites__ | __uncategorized__ | category id
const keyword = ref("");
const items = ref<ItemSummary[]>([]);
const selected = ref<ItemDetail | null>(null);
const pwdVisible = ref(false);
let pwdHideTimer: number | undefined;
const toast = ref("");
let toastTimer: number | undefined;

const modal = ref<"" | "item" | "generator" | "categories" | "audit" | "update">("");
const editingId = ref<string | null>(null);
const form = ref({ title: "", category_id: "" as string, url: "", account: "", password: "", notes: "", is_favorite: false });
const formStrength = ref<Strength | null>(null);
const showFormPwd = ref(false);

const gen = ref(loadGenPrefs());
const generated = ref("");
const genStrength = ref<Strength | null>(null);

const auditReport = ref<AuditReport | null>(null);
const auditFilter = ref<string>("");

const updateInfo = ref<UpdateInfo | null>(null);
const updateBusy = ref("");
const updateError = ref("");
const downloadProgress = ref<{ done: number; total: number } | null>(null);
const tokenInput = ref("");
const hasToken = ref(false);

const searchInput = ref<HTMLInputElement | null>(null);
let searchTimer: number | undefined;
let idleTimer: number | undefined;
let lastActivity = 0;

function loadGenPrefs() {
  try {
    const raw = localStorage.getItem("generator-prefs");
    if (raw) return { length: 16, use_upper: true, use_lower: true, use_digits: true, use_symbols: false, exclude_ambiguous: false, ...JSON.parse(raw) };
  } catch { /* ignore */ }
  return { length: 16, use_upper: true, use_lower: true, use_digits: true, use_symbols: false, exclude_ambiguous: false };
}

function showToast(msg: string) {
  toast.value = msg;
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => (toast.value = ""), 2600);
}

async function refreshStatus() {
  const s = await invoke<{ initialized: boolean; unlocked: boolean; version: string }>("vault_status");
  initialized.value = s.initialized;
  unlocked.value = s.unlocked;
  version.value = s.version;
}

async function submitMaster() {
  masterError.value = "";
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
    showToast("✓ 保险箱已解锁");
  } catch (e) {
    masterError.value = String(e);
  }
}

watch(masterInput, async (v) => {
  masterStrength.value = v ? await invoke<Strength>("password_strength", { password: v }) : null;
});

async function lockVault(auto = false) {
  hidePassword();
  selected.value = null;
  items.value = [];
  modal.value = "";
  await invoke("lock");
  await refreshStatus();
  if (auto) masterError.value = "已因长时间无操作自动锁定，请重新输入主密码";
}

function startIdleTimer() {
  window.clearTimeout(idleTimer);
  idleTimer = window.setTimeout(() => {
    if (!unlocked.value) return;
    if (modal.value) { startIdleTimer(); return; } // 编辑弹窗打开期间顺延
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
    categoryId, favoriteOnly, keyword: keyword.value,
  });
  const target = preferredId ?? selected.value?.id;
  const found = items.value.find((i) => i.id === target) ?? items.value[0];
  if (found) await selectItem(found.id);
  else { selected.value = null; hidePassword(); }
}

async function selectItem(id: string) {
  hidePassword();
  selected.value = await invoke<ItemDetail>("get_item", { id });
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
  if (pwdVisible.value) { hidePassword(); return; }
  pwdVisible.value = true;
  window.clearTimeout(pwdHideTimer);
  pwdHideTimer = window.setTimeout(hidePassword, 30_000);
}

async function copySecret(text: string, label: string) {
  if (!text) return;
  await invoke("copy_secret", { text });
  showToast(`✓ 已复制${label}，45 秒后自动清空剪贴板`);
}

async function toggleFavorite() {
  if (!selected.value) return;
  await invoke("toggle_favorite", { id: selected.value.id });
  await reloadAll(selected.value.id);
}

function openAdd() {
  editingId.value = null;
  form.value = {
    title: "", category_id: nav.value.startsWith("__") ? "" : nav.value,
    url: "", account: "", password: "", notes: "", is_favorite: false,
  };
  showFormPwd.value = false;
  modal.value = "item";
}

function openEdit() {
  if (!selected.value) return;
  editingId.value = selected.value.id;
  form.value = {
    title: selected.value.title,
    category_id: selected.value.category_id ?? "",
    url: selected.value.url,
    account: selected.value.account,
    password: selected.value.password,
    notes: selected.value.notes,
    is_favorite: selected.value.is_favorite,
  };
  showFormPwd.value = false;
  modal.value = "item";
}

watch(() => form.value.password, async (v) => {
  formStrength.value = v ? await invoke<Strength>("password_strength", { password: v }) : null;
});

async function quickGenerate() {
  form.value.password = await invoke<string>("generate_password", { input: gen.value });
  showFormPwd.value = true;
}

async function saveItem() {
  const input = { ...form.value, category_id: form.value.category_id || null };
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
    showToast("✓ 已保存");
  } catch (e) {
    showToast(String(e));
  }
}

async function deleteItem() {
  if (!selected.value) return;
  if (!window.confirm(`确定删除条目「${selected.value.title}」吗？此操作不可恢复。`)) return;
  const title = selected.value.title;
  await invoke("delete_item", { id: selected.value.id });
  selected.value = null;
  await reloadAll();
  showToast(`✓ 已删除条目: ${title}`);
}

async function openGenerator() {
  modal.value = "generator";
  await regenerate();
}

async function regenerate() {
  generated.value = await invoke<string>("generate_password", { input: gen.value });
  genStrength.value = await invoke<Strength>("password_strength", { password: generated.value });
  localStorage.setItem("generator-prefs", JSON.stringify(gen.value));
}

async function openAudit() {
  auditReport.value = await invoke<AuditReport>("audit");
  auditFilter.value = "";
  modal.value = "audit";
}

const auditProblems = computed(() =>
  (auditReport.value?.problems ?? []).filter(
    (p) => !auditFilter.value || p.issues.includes(auditFilter.value)
  )
);

async function jumpToItem(id: string) {
  modal.value = "";
  nav.value = "__all__";
  keyword.value = "";
  await reloadItems(id);
}

const newCategoryName = ref("");
async function addCategory() {
  if (!newCategoryName.value.trim()) return;
  try {
    await invoke("add_category", { name: newCategoryName.value });
    newCategoryName.value = "";
    await reloadAll(selected.value?.id);
  } catch (e) { showToast(String(e)); }
}

async function renameCategory(cat: Category) {
  const name = window.prompt("重命名分类", cat.name);
  if (!name || name === cat.name) return;
  try {
    await invoke("rename_category", { id: cat.id, name });
    await reloadAll(selected.value?.id);
  } catch (e) { showToast(String(e)); }
}

async function deleteCategory(cat: Category) {
  if (!window.confirm(`删除分类「${cat.name}」？其中条目将移至未分类，不会丢失。`)) return;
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
    window.alert(`备份成功\n\n数据库已安全导出至：\n${dest}\n\n${msg}`);
  } catch (e) { window.alert(`备份失败\n\n${String(e)}`); }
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
    if (!window.confirm(
      `即将用这份备份覆盖当前密码库。\n\n备份内容：${msg}\n备份文件：${src}\n\n` +
      "还原前会自动为当前数据库保存一份安全副本；还原后需要用该备份当时的主密码重新解锁。\n\n确定继续吗？"
    )) return;
    const safety = await invoke<string>("restore_backup", { src });
    selected.value = null;
    items.value = [];
    await refreshStatus();
    window.alert(`还原完成\n\n还原前的数据库已另存为：\n${safety}\n\n请使用该备份当时的主密码重新解锁。`);
  } catch (e) { window.alert(`无法还原\n\n${String(e)}`); }
}

async function openUpdate() {
  modal.value = "update";
  updateError.value = "";
  hasToken.value = await invoke<boolean>("update_token_status");
}

async function saveToken() {
  try {
    await invoke("set_update_token", { token: tokenInput.value });
    tokenInput.value = "";
    hasToken.value = await invoke<boolean>("update_token_status");
    showToast(hasToken.value ? "✓ 更新令牌已存入系统凭据管理器" : "✓ 更新令牌已清除");
  } catch (e) { updateError.value = String(e); }
}

async function checkUpdate() {
  updateBusy.value = "check";
  updateError.value = "";
  try {
    updateInfo.value = await invoke<UpdateInfo>("check_for_updates");
  } catch (e) {
    updateError.value = String(e);
    updateInfo.value = null;
  } finally { updateBusy.value = ""; }
}

async function downloadAndRestart() {
  if (!updateInfo.value?.has_update) return;
  if (!window.confirm(
    `下载并重启更新到 v${updateInfo.value.latest_version}？\n\n` +
    "更新包会先校验 SHA-256 与版本号，校验通过后替换程序并自动重启，密码库数据不受影响。"
  )) return;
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

function onKeydown(e: KeyboardEvent) {
  onActivity();
  if (!unlocked.value) return;
  if (e.ctrlKey && e.key.toLowerCase() === "f") {
    e.preventDefault();
    searchInput.value?.focus();
    searchInput.value?.select();
  } else if (e.ctrlKey && e.key.toLowerCase() === "n") {
    e.preventDefault(); openAdd();
  } else if (e.ctrlKey && e.key.toLowerCase() === "g") {
    e.preventDefault(); void openGenerator();
  } else if (e.ctrlKey && e.key.toLowerCase() === "l") {
    e.preventDefault(); void lockVault();
  } else if (modal.value === "categories" && e.ctrlKey && e.key === "ArrowUp") {
    e.preventDefault();
  }
}

function onBlur() { hidePassword(); }

let unlistenProgress: (() => void) | undefined;

onMounted(async () => {
  await refreshStatus();
  if (unlocked.value) { await reloadAll(); startIdleTimer(); }
  window.addEventListener("keydown", onKeydown);
  window.addEventListener("mousemove", onActivity);
  window.addEventListener("mousedown", onActivity);
  window.addEventListener("wheel", onActivity);
  window.addEventListener("blur", onBlur);
  unlistenProgress = await listen<{ done: number; total: number }>(
    "update-progress",
    (e) => (downloadProgress.value = e.payload)
  );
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

function issueLabel(issue: string) {
  return { weak: "弱密码", reused: "重复使用", empty: "密码为空" }[issue] ?? issue;
}
</script>

<template>
  <!-- 锁定 / 首次设置 -->
  <div v-if="!unlocked" class="lock-screen">
    <div class="lock-card">
      <div class="lock-icon">🔐</div>
      <h1>Password Vault</h1>
      <p class="muted">{{ initialized ? "输入主密码解锁保险箱" : "首次使用，请设置主密码（至少 8 位，建议 12 位以上）" }}</p>
      <label>主密码</label>
      <div class="row">
        <input
          v-model="masterInput" :type="showMaster ? 'text' : 'password'"
          placeholder="主密码" autofocus @keyup.enter="submitMaster"
        />
        <button class="btn ghost" @click="showMaster = !showMaster">{{ showMaster ? "隐藏" : "显示" }}</button>
      </div>
      <div v-if="masterStrength" class="strength">
        <div class="bar"><div :style="{ width: masterStrength.score + '%', background: masterStrength.color }"></div></div>
        <span :style="{ color: masterStrength.color }">{{ masterStrength.label }}</span>
      </div>
      <template v-if="!initialized">
        <label>再次输入主密码</label>
        <input v-model="masterConfirm" type="password" placeholder="再次输入" @keyup.enter="submitMaster" />
        <p class="warn">主密码不可找回：忘记主密码将无法解开密码库，请务必牢记。</p>
      </template>
      <p v-if="masterError" class="error">{{ masterError }}</p>
      <button class="btn primary big" @click="submitMaster">{{ initialized ? "解锁" : "设置主密码并进入" }}</button>
      <p class="muted small">v{{ version }} · 数据仅存本地，AES-256-GCM 加密</p>
    </div>
  </div>

  <!-- 主界面 -->
  <div v-else class="layout">
    <aside class="sidebar">
      <div class="brand">🔐 Password Vault</div>
      <nav>
        <button :class="{ active: nav === '__all__' }" @click="selectNav('__all__')">
          全部条目 <span class="count">{{ counts.total }}</span>
        </button>
        <button :class="{ active: nav === '__favorites__' }" @click="selectNav('__favorites__')">
          ⭐ 星标收藏 <span class="count">{{ counts.favorites }}</span>
        </button>
        <button :class="{ active: nav === '__uncategorized__' }" @click="selectNav('__uncategorized__')">
          未分类 <span class="count">{{ counts.uncategorized }}</span>
        </button>
        <div class="nav-head">
          <span>分类</span>
          <button class="mini" title="管理分类" @click="modal = 'categories'">管理</button>
        </div>
        <button
          v-for="cat in categories" :key="cat.id"
          :class="{ active: nav === cat.id }" @click="selectNav(cat.id)"
          @dblclick="renameCategory(cat)"
        >
          {{ cat.name }} <span class="count">{{ cat.item_count }}</span>
        </button>
        <button :class="{ alert: auditCount > 0 }" @click="openAudit">
          🛡 安全检查 <span class="count" :class="{ danger: auditCount > 0 }">{{ auditCount }}</span>
        </button>
      </nav>
      <div class="side-actions">
        <button class="btn" @click="openGenerator">🎲 密码生成器</button>
        <button class="btn" @click="invoke('open_data_folder').catch((e) => showToast(String(e)))">📂 打开存储目录</button>
        <button class="btn" @click="backup">💾 导出数据库备份</button>
        <button class="btn" @click="restore">🔄 从备份还原</button>
        <button class="btn" @click="openUpdate">⬆ 检查更新</button>
        <button class="btn danger-outline" @click="lockVault()">🔒 立即锁定</button>
        <p class="muted small">v{{ version }} · Ctrl+F 搜索 · Ctrl+N 新建 · Ctrl+G 生成器 · Ctrl+L 锁定</p>
      </div>
    </aside>

    <section class="list-pane">
      <div class="list-head">
        <input ref="searchInput" v-model="keyword" placeholder="搜索名称、网址、账号、分类…" />
        <button class="btn primary" @click="openAdd">＋ 新建</button>
      </div>
      <div class="list-title">{{ viewLabel }} · {{ items.length }}</div>
      <div class="item-list">
        <button
          v-for="item in items" :key="item.id"
          class="item" :class="{ selected: selected?.id === item.id }"
          @click="selectItem(item.id)"
        >
          <span class="avatar">{{ item.title.slice(0, 1).toUpperCase() }}</span>
          <span class="item-main">
            <span class="item-title">{{ item.title }} <span v-if="item.is_favorite">⭐</span></span>
            <span class="muted small">{{ item.account || "未设置账号" }}</span>
          </span>
        </button>
        <p v-if="!items.length" class="muted center">没有条目</p>
      </div>
    </section>

    <section class="detail-pane">
      <template v-if="selected">
        <div class="detail-head">
          <h2>{{ selected.title }}</h2>
          <div class="row">
            <button class="btn ghost" @click="toggleFavorite">{{ selected.is_favorite ? "⭐ 已收藏" : "☆ 收藏" }}</button>
            <button class="btn" @click="openEdit">编辑</button>
            <button class="btn danger-outline" @click="deleteItem">删除</button>
          </div>
        </div>
        <p class="muted small">
          {{ selected.category_name ?? "未分类" }} ·
          创建 {{ selected.created_at.slice(0, 16).replace("T", " ") }} ·
          更新 {{ selected.updated_at.slice(0, 16).replace("T", " ") }}
        </p>

        <div class="card">
          <label>网址</label>
          <div class="row">
            <span class="value">{{ selected.url || "（未设置）" }}</span>
            <button v-if="selected.url" class="btn ghost" @click="invoke('open_url', { url: selected.url }).catch((e) => showToast(String(e)))">打开</button>
            <button v-if="selected.url" class="btn ghost" @click="copySecret(selected.url, '网址')">复制</button>
          </div>
        </div>
        <div class="card">
          <label>账号</label>
          <div class="row">
            <span class="value">{{ selected.account || "（未设置账号）" }}</span>
            <button class="btn ghost" @click="copySecret(selected.account, '账号')">复制</button>
          </div>
        </div>
        <div class="card">
          <label>密码</label>
          <div class="row">
            <span class="value mono">{{ pwdVisible ? selected.password : "••••••••••••" }}</span>
            <button class="btn ghost" @click="togglePassword">{{ pwdVisible ? "隐藏" : "👁 显示" }}</button>
            <button class="btn ghost" @click="copySecret(selected.password, '密码')">复制</button>
          </div>
          <p v-if="pwdVisible" class="muted small">明文 30 秒后自动收起，切换窗口立即收起</p>
        </div>
        <div v-if="selected.notes" class="card">
          <label>备注信息</label>
          <p class="notes">{{ selected.notes }}</p>
        </div>
      </template>
      <p v-else class="muted center">选择左侧条目查看详情</p>
    </section>

    <!-- 条目编辑 -->
    <div v-if="modal === 'item'" class="overlay" @click.self="modal = ''">
      <div class="dialog">
        <h3>{{ editingId ? "编辑条目" : "新建条目" }}</h3>
        <label>标题 *</label>
        <input v-model="form.title" placeholder="例如: GitHub" />
        <label>分类</label>
        <select v-model="form.category_id">
          <option value="">未分类</option>
          <option v-for="cat in categories" :key="cat.id" :value="cat.id">{{ cat.name }}</option>
        </select>
        <label>网址</label>
        <input v-model="form.url" placeholder="https://…" />
        <label>账号</label>
        <input v-model="form.account" placeholder="例如: user@example.com" />
        <label>密码</label>
        <div class="row">
          <input v-model="form.password" :type="showFormPwd ? 'text' : 'password'" class="grow" />
          <button class="btn ghost" @click="showFormPwd = !showFormPwd">{{ showFormPwd ? "隐藏" : "显示" }}</button>
          <button class="btn" @click="quickGenerate">生成</button>
        </div>
        <div v-if="formStrength" class="strength">
          <div class="bar"><div :style="{ width: formStrength.score + '%', background: formStrength.color }"></div></div>
          <span :style="{ color: formStrength.color }">{{ formStrength.label }}</span>
        </div>
        <label>备注</label>
        <textarea v-model="form.notes" rows="3" placeholder="备用邮箱、安全提示问题、API Key 或备注…"></textarea>
        <label class="check"><input v-model="form.is_favorite" type="checkbox" /> 星标收藏</label>
        <div class="dialog-actions">
          <button class="btn" @click="modal = ''">取消</button>
          <button class="btn primary" @click="saveItem">保存</button>
        </div>
      </div>
    </div>

    <!-- 生成器 -->
    <div v-if="modal === 'generator'" class="overlay" @click.self="modal = ''">
      <div class="dialog">
        <h3>强密码生成器</h3>
        <div class="row">
          <input v-model="generated" readonly class="grow mono" />
          <button class="btn" @click="copySecret(generated, '生成密码')">复制</button>
          <button class="btn primary" @click="regenerate">换一个</button>
        </div>
        <div v-if="genStrength" class="strength">
          <div class="bar"><div :style="{ width: genStrength.score + '%', background: genStrength.color }"></div></div>
          <span :style="{ color: genStrength.color }">{{ genStrength.label }} · {{ genStrength.score }}</span>
        </div>
        <label>长度：{{ gen.length }}（6~48）</label>
        <input v-model.number="gen.length" type="range" min="6" max="48" @input="regenerate" />
        <div class="checks">
          <label class="check"><input v-model="gen.use_upper" type="checkbox" @change="regenerate" /> 大写字母</label>
          <label class="check"><input v-model="gen.use_lower" type="checkbox" @change="regenerate" /> 小写字母</label>
          <label class="check"><input v-model="gen.use_digits" type="checkbox" @change="regenerate" /> 数字</label>
          <label class="check"><input v-model="gen.use_symbols" type="checkbox" @change="regenerate" /> 符号 @#_</label>
          <label class="check"><input v-model="gen.exclude_ambiguous" type="checkbox" @change="regenerate" /> 排除易混淆字符 1/l/I、0/O</label>
        </div>
        <div class="dialog-actions"><button class="btn" @click="modal = ''">关闭</button></div>
      </div>
    </div>

    <!-- 分类管理 -->
    <div v-if="modal === 'categories'" class="overlay" @click.self="modal = ''">
      <div class="dialog">
        <h3>分类管理</h3>
        <div class="row">
          <input v-model="newCategoryName" class="grow" placeholder="新分类名称" @keyup.enter="addCategory" />
          <button class="btn primary" @click="addCategory">新增</button>
        </div>
        <div v-for="cat in categories" :key="cat.id" class="cat-row">
          <span class="grow">{{ cat.name }} <span class="muted small">({{ cat.item_count }})</span></span>
          <button class="btn ghost" title="上移" @click="moveCategory(cat, -1)">▲</button>
          <button class="btn ghost" title="下移" @click="moveCategory(cat, 1)">▼</button>
          <button class="btn ghost" @click="renameCategory(cat)">重命名</button>
          <button class="btn danger-outline" @click="deleteCategory(cat)">删除</button>
        </div>
        <p class="muted small">删除分类时条目自动移至未分类，不会丢失。</p>
        <div class="dialog-actions"><button class="btn" @click="modal = ''">关闭</button></div>
      </div>
    </div>

    <!-- 安全检查 -->
    <div v-if="modal === 'audit' && auditReport" class="overlay" @click.self="modal = ''">
      <div class="dialog wide">
        <h3>安全检查（共 {{ auditReport.total }} 条）</h3>
        <div class="row">
          <button class="btn" :class="{ primary: auditFilter === '' }" @click="auditFilter = ''">全部问题 {{ auditReport.problems.length }}</button>
          <button class="btn" :class="{ primary: auditFilter === 'weak' }" @click="auditFilter = 'weak'">弱密码 {{ auditReport.weak }}</button>
          <button class="btn" :class="{ primary: auditFilter === 'reused' }" @click="auditFilter = 'reused'">重复使用 {{ auditReport.reused }}</button>
          <button class="btn" :class="{ primary: auditFilter === 'empty' }" @click="auditFilter = 'empty'">密码为空 {{ auditReport.empty }}</button>
        </div>
        <div class="audit-list">
          <button v-for="p in auditProblems" :key="p.id" class="cat-row clickable" @click="jumpToItem(p.id)">
            <span class="grow">{{ p.title }} <span class="muted small">{{ p.category_name ?? "未分类" }} · 强度 {{ p.score }} {{ p.label }}</span></span>
            <span v-for="issue in p.issues" :key="issue" class="tag">
              {{ issueLabel(issue) }}{{ issue === "reused" && p.reuse_count ? ` ×${p.reuse_count}` : "" }}
            </span>
          </button>
          <p v-if="!auditProblems.length" class="muted center">没有发现问题 🎉</p>
        </div>
        <div class="dialog-actions"><button class="btn" @click="modal = ''">关闭</button></div>
      </div>
    </div>

    <!-- 更新 -->
    <div v-if="modal === 'update'" class="overlay" @click.self="modal = ''">
      <div class="dialog wide">
        <h3>检查更新（当前 v{{ version }}）</h3>
        <p class="muted">
          更新源：GitHub Releases（qianxiaer/password-vault-app）。仓库为私有时匿名检查不可用，
          需要填一个只读令牌（fine-grained PAT，仅授权本仓 Contents: Read），
          令牌存系统凭据管理器，不落盘明文；仓库改公开后可清空令牌匿名更新。
        </p>
        <label>更新令牌 {{ hasToken ? "（已配置，留空保存则清除）" : "（未配置）" }}</label>
        <div class="row">
          <input v-model="tokenInput" type="password" class="grow" placeholder="github_pat_…" autocomplete="off" />
          <button class="btn" @click="saveToken">保存令牌</button>
        </div>
        <div class="row">
          <button class="btn primary" :disabled="!!updateBusy" @click="checkUpdate">
            {{ updateBusy === "check" ? "检查中…" : "检查更新" }}
          </button>
          <button
            v-if="updateInfo?.has_update" class="btn primary"
            :disabled="!!updateBusy || !updateInfo.can_hot_swap"
            @click="downloadAndRestart"
          >
            {{ updateBusy === "download" ? "下载中…" : updateBusy === "apply" ? "重启中…" : `一键更新到 v${updateInfo.latest_version} 并重启` }}
          </button>
        </div>
        <p v-if="downloadProgress && updateBusy === 'download'" class="muted">
          已下载 {{ (downloadProgress.done / 1048576).toFixed(1) }} MB
          <template v-if="downloadProgress.total">/ {{ (downloadProgress.total / 1048576).toFixed(1) }} MB</template>
        </p>
        <template v-if="updateInfo">
          <p v-if="updateInfo.has_update">
            发现新版本 <strong>v{{ updateInfo.latest_version }}</strong>
            （{{ (updateInfo.asset_size / 1048576).toFixed(1) }} MB{{ updateInfo.via_api ? "，令牌模式" : "" }}）
          </p>
          <p v-else>已是最新版本 v{{ updateInfo.latest_version }}。</p>
          <p v-if="updateInfo.has_update && !updateInfo.can_hot_swap" class="warn">
            {{ updateInfo.writable_reason }}
          </p>
          <pre v-if="updateInfo.notes" class="notes-box">{{ updateInfo.notes }}</pre>
        </template>
        <p v-if="updateError" class="error">{{ updateError }}</p>
        <div class="dialog-actions"><button class="btn" @click="modal = ''">关闭</button></div>
      </div>
    </div>

    <div v-if="toast" class="toast">{{ toast }}</div>
  </div>
</template>
