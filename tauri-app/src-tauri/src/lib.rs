//! Password Vault（Rust + Tauri 2 重构版）命令层。
//! 主密码与明文只存在于后端内存（Zeroizing 密钥），不落盘、不进日志；
//! 锁定即清密钥与剪贴板。数据库与加密格式与旧 PyQt6 版完全兼容。

use serde::Serialize;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Mutex;
use tauri::{Emitter, State};
use vault_core::audit::{audit_vault, matches_search, AuditReport};
use vault_core::crypto::{
    create_verifier, decrypt_payload, derive_key, encrypt_payload, generate_salt_b64,
    verify_master_password, MasterKey, Payload,
};
use vault_core::db::{validate_vault_file, Category, Counts, Database};
use vault_core::generator::{evaluate_strength, generate, GeneratorOptions, Strength};
use vault_core::updater::{self, UpdateInfo, UpdaterState};

const CLIPBOARD_CLEAR_MS: u64 = 45_000;
const KEYRING_SERVICE: &str = "PasswordVault";
const KEYRING_USER: &str = "github-update-token";

pub struct AppState {
    db: Database,
    key: Mutex<Option<MasterKey>>,
    clipboard_gen: AtomicU64,
    clipboard_text: Mutex<Option<String>>,
    last_update: Mutex<Option<UpdateInfo>>,
}

fn db_path() -> PathBuf {
    let docs = dirs::document_dir()
        .or_else(dirs::data_dir)
        .unwrap_or_else(|| PathBuf::from("."));
    let target = docs.join("PasswordVault").join("vault.db");
    // 与旧版一致的平滑迁移：文档目录无库而程序旁 data/vault.db 存在则复制
    if !target.exists() {
        if let Ok(exe) = std::env::current_exe() {
            if let Some(dir) = exe.parent() {
                let old = dir.join("data").join("vault.db");
                if old.is_file() {
                    if let Some(parent) = target.parent() {
                        let _ = std::fs::create_dir_all(parent);
                    }
                    let _ = std::fs::copy(&old, &target);
                }
            }
        }
    }
    target
}

fn with_key<T>(
    state: &AppState,
    f: impl FnOnce(&MasterKey) -> Result<T, String>,
) -> Result<T, String> {
    let guard = state.key.lock().map_err(|_| "状态异常".to_string())?;
    let key = guard.as_ref().ok_or_else(|| "保险箱已锁定".to_string())?;
    f(key)
}

fn clear_clipboard_if_ours(state: &AppState) {
    let pending = {
        let mut slot = match state.clipboard_text.lock() {
            Ok(g) => g,
            Err(e) => e.into_inner(),
        };
        slot.take()
    };
    if let Some(text) = pending {
        if let Ok(mut cb) = arboard::Clipboard::new() {
            if cb.get_text().map(|t| t == text).unwrap_or(false) {
                let _ = cb.set_text(String::new());
            }
        }
    }
    state.clipboard_gen.fetch_add(1, Ordering::SeqCst);
}

#[derive(Serialize)]
struct VaultStatus {
    initialized: bool,
    unlocked: bool,
    db_path: String,
    version: String,
}

#[tauri::command]
fn vault_status(state: State<'_, AppState>) -> Result<VaultStatus, String> {
    Ok(VaultStatus {
        initialized: state.db.is_initialized()?,
        unlocked: state.key.lock().map(|g| g.is_some()).unwrap_or(false),
        db_path: state.db.path.display().to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
    })
}

#[tauri::command]
fn setup_master_password(state: State<'_, AppState>, password: String) -> Result<(), String> {
    if password.chars().count() < 8 {
        return Err("主密码至少 8 位".to_string());
    }
    let salt = generate_salt_b64();
    let key = derive_key(&password, &salt)?;
    let (vc, vi) = create_verifier(&key)?;
    state.db.initialize_vault(&salt, &vc, &vi)?;
    *state.key.lock().map_err(|_| "状态异常".to_string())? = Some(key);
    Ok(())
}

#[tauri::command]
fn unlock(state: State<'_, AppState>, password: String) -> Result<(), String> {
    let meta = state.db.meta()?;
    let salt = meta.get("master_salt").ok_or("保险箱尚未初始化")?;
    let key = derive_key(&password, salt)?;
    let ok = verify_master_password(
        &key,
        meta.get("verifier_ciphertext").map(|s| s.as_str()).unwrap_or(""),
        meta.get("verifier_iv").map(|s| s.as_str()).unwrap_or(""),
    );
    if !ok {
        return Err("主密码不正确，请重新输入".to_string());
    }
    *state.key.lock().map_err(|_| "状态异常".to_string())? = Some(key);
    Ok(())
}

#[tauri::command]
fn lock(state: State<'_, AppState>) {
    clear_clipboard_if_ours(&state);
    if let Ok(mut guard) = state.key.lock() {
        *guard = None; // Zeroizing 随之清零
    }
}

#[derive(Serialize)]
struct ItemSummary {
    id: String,
    title: String,
    category_id: Option<String>,
    category_name: Option<String>,
    url: String,
    account: String,
    is_favorite: bool,
    updated_at: String,
}

#[derive(Serialize)]
struct ItemDetail {
    id: String,
    title: String,
    category_id: Option<String>,
    category_name: Option<String>,
    url: String,
    account: String,
    password: String,
    notes: String,
    is_favorite: bool,
    created_at: String,
    updated_at: String,
}

#[tauri::command]
fn list_categories(state: State<'_, AppState>) -> Result<Vec<Category>, String> {
    with_key(&state, |_| state.db.categories())
}

#[tauri::command]
fn add_category(state: State<'_, AppState>, name: String) -> Result<String, String> {
    with_key(&state, |_| state.db.add_category(&name))
}

#[tauri::command]
fn rename_category(state: State<'_, AppState>, id: String, name: String) -> Result<(), String> {
    with_key(&state, |_| state.db.rename_category(&id, &name))
}

#[tauri::command]
fn delete_category(state: State<'_, AppState>, id: String) -> Result<(), String> {
    with_key(&state, |_| state.db.delete_category(&id))
}

#[tauri::command]
fn move_category(
    state: State<'_, AppState>,
    id: String,
    direction: i64,
) -> Result<bool, String> {
    with_key(&state, |_| state.db.move_category(&id, direction))
}

#[tauri::command]
fn get_counts(state: State<'_, AppState>) -> Result<Counts, String> {
    with_key(&state, |_| state.db.counts())
}

#[tauri::command]
fn list_items(
    state: State<'_, AppState>,
    category_id: Option<String>,
    favorite_only: bool,
    keyword: String,
) -> Result<Vec<ItemSummary>, String> {
    with_key(&state, |key| {
        let rows = state.db.list_items(category_id.as_deref(), favorite_only)?;
        let mut out = Vec::new();
        for row in rows {
            let payload = decrypt_payload(key, &row.encrypted_payload, &row.iv)
                .unwrap_or_default();
            if matches_search(&row, &payload.account, &keyword) {
                out.push(ItemSummary {
                    id: row.id,
                    title: row.title,
                    category_id: row.category_id,
                    category_name: row.category_name,
                    url: row.url,
                    account: payload.account,
                    is_favorite: row.is_favorite,
                    updated_at: row.updated_at,
                });
            }
        }
        Ok(out)
    })
}

#[tauri::command]
fn get_item(state: State<'_, AppState>, id: String) -> Result<ItemDetail, String> {
    with_key(&state, |key| {
        let row = state.db.get_item(&id)?;
        let payload = decrypt_payload(key, &row.encrypted_payload, &row.iv)?;
        Ok(ItemDetail {
            id: row.id,
            title: row.title,
            category_id: row.category_id,
            category_name: row.category_name,
            url: row.url,
            account: payload.account,
            password: payload.password,
            notes: payload.notes,
            is_favorite: row.is_favorite,
            created_at: row.created_at,
            updated_at: row.updated_at,
        })
    })
}

#[derive(serde::Deserialize)]
struct ItemInput {
    title: String,
    category_id: Option<String>,
    url: String,
    account: String,
    password: String,
    notes: String,
    is_favorite: bool,
}

fn validate_item_input(input: &ItemInput) -> Result<(), String> {
    if input.title.trim().is_empty() {
        return Err("标题不能为空".to_string());
    }
    Ok(())
}

#[tauri::command]
fn add_item(state: State<'_, AppState>, input: ItemInput) -> Result<String, String> {
    validate_item_input(&input)?;
    with_key(&state, |key| {
        let payload = Payload {
            account: input.account.trim().to_string(),
            password: input.password.clone(),
            notes: input.notes.trim().to_string(),
        };
        let (ct, iv) = encrypt_payload(key, &payload)?;
        state.db.add_item(
            &input.title,
            input.category_id.as_deref(),
            &input.url,
            &ct,
            &iv,
            input.is_favorite,
        )
    })
}

#[tauri::command]
fn update_item(
    state: State<'_, AppState>,
    id: String,
    input: ItemInput,
) -> Result<(), String> {
    validate_item_input(&input)?;
    with_key(&state, |key| {
        let payload = Payload {
            account: input.account.trim().to_string(),
            password: input.password.clone(),
            notes: input.notes.trim().to_string(),
        };
        let (ct, iv) = encrypt_payload(key, &payload)?;
        state.db.update_item(
            &id,
            &input.title,
            input.category_id.as_deref(),
            &input.url,
            &ct,
            &iv,
            Some(input.is_favorite),
        )
    })
}

#[tauri::command]
fn delete_item(state: State<'_, AppState>, id: String) -> Result<(), String> {
    with_key(&state, |_| state.db.delete_item(&id))
}

#[tauri::command]
fn toggle_favorite(state: State<'_, AppState>, id: String) -> Result<bool, String> {
    with_key(&state, |_| state.db.toggle_favorite(&id))
}

#[tauri::command]
fn audit(state: State<'_, AppState>) -> Result<AuditReport, String> {
    with_key(&state, |key| audit_vault(&state.db, key))
}

#[derive(serde::Deserialize)]
struct GeneratorInput {
    length: usize,
    use_upper: bool,
    use_lower: bool,
    use_digits: bool,
    use_symbols: bool,
    exclude_ambiguous: bool,
}

#[tauri::command]
fn generate_password(input: GeneratorInput) -> String {
    generate(GeneratorOptions {
        length: input.length,
        use_upper: input.use_upper,
        use_lower: input.use_lower,
        use_digits: input.use_digits,
        use_symbols: input.use_symbols,
        exclude_ambiguous: input.exclude_ambiguous,
    })
}

#[tauri::command]
fn password_strength(password: String) -> Strength {
    evaluate_strength(&password)
}

/// 复制敏感文本：45 秒后仅当剪贴板仍为本次内容时自动清空（与旧版一致）。
#[tauri::command]
fn copy_secret(state: State<'_, AppState>, text: String) -> Result<u64, String> {
    if text.is_empty() {
        return Ok(0);
    }
    let mut cb = arboard::Clipboard::new().map_err(|e| format!("剪贴板不可用: {e}"))?;
    cb.set_text(text.clone())
        .map_err(|e| format!("复制失败: {e}"))?;
    let gen = state.clipboard_gen.fetch_add(1, Ordering::SeqCst) + 1;
    if let Ok(mut slot) = state.clipboard_text.lock() {
        *slot = Some(text);
    }
    // 后台守卫线程持有文本副本仅用于比对，到期即弃
    let pending = state
        .clipboard_text
        .lock()
        .ok()
        .and_then(|g| g.clone())
        .unwrap_or_default();
    std::thread::spawn(move || {
        std::thread::sleep(std::time::Duration::from_millis(CLIPBOARD_CLEAR_MS));
        // 世代号比对在应用层状态中完成；此处仅按内容比对，
        // 与旧版语义一致：剪贴板已被用户改动则不清空。
        let _ = gen;
        if let Ok(mut cb) = arboard::Clipboard::new() {
            if cb.get_text().map(|t| t == pending).unwrap_or(false) {
                let _ = cb.set_text(String::new());
            }
        }
    });
    Ok(CLIPBOARD_CLEAR_MS)
}

#[tauri::command]
fn clear_secret(state: State<'_, AppState>) {
    clear_clipboard_if_ours(&state);
}

fn open_path(path: &std::path::Path) -> Result<(), String> {
    #[cfg(target_os = "windows")]
    let mut cmd = {
        let mut c = std::process::Command::new("explorer");
        c.arg(path);
        c
    };
    #[cfg(target_os = "macos")]
    let mut cmd = {
        let mut c = std::process::Command::new("open");
        c.arg(path);
        c
    };
    #[cfg(all(not(target_os = "windows"), not(target_os = "macos")))]
    let mut cmd = {
        let mut c = std::process::Command::new("xdg-open");
        c.arg(path);
        c
    };
    cmd.spawn().map_err(|e| format!("打开失败: {e}"))?;
    Ok(())
}

#[tauri::command]
fn open_data_folder(state: State<'_, AppState>) -> Result<(), String> {
    let dir = state
        .db
        .path
        .parent()
        .ok_or_else(|| "数据目录不存在".to_string())?
        .to_path_buf();
    if !dir.exists() {
        return Err(format!("数据目录尚未创建:\n{}", dir.display()));
    }
    open_path(&dir)
}

#[tauri::command]
fn open_url(url: String) -> Result<(), String> {
    let parsed = url::Url::parse(url.trim()).map_err(|_| "网址格式无效".to_string())?;
    if !matches!(parsed.scheme(), "http" | "https") {
        return Err("仅允许打开 http/https 网址".to_string());
    }
    open_path(std::path::Path::new(parsed.as_str()))
}

#[tauri::command]
fn export_backup(state: State<'_, AppState>, dest: String) -> Result<String, String> {
    with_key(&state, |_| {
        state.db.export_backup(std::path::Path::new(&dest))
    })
}

#[tauri::command]
fn validate_backup(path: String) -> Result<String, String> {
    validate_vault_file(std::path::Path::new(&path))
}

/// 还原后强制锁定，须用备份当时的主密码重新解锁。
#[tauri::command]
fn restore_backup(state: State<'_, AppState>, src: String) -> Result<String, String> {
    let safety = with_key(&state, |_| {
        state.db.restore_from(std::path::Path::new(&src))
    })?;
    clear_clipboard_if_ours(&state);
    if let Ok(mut guard) = state.key.lock() {
        *guard = None;
    }
    Ok(safety)
}

// ---- 更新：令牌存系统凭据管理器，不落盘明文 ----
fn read_update_token() -> Option<String> {
    let entry = keyring::Entry::new(KEYRING_SERVICE, KEYRING_USER).ok()?;
    entry
        .get_password()
        .ok()
        .filter(|t| !t.trim().is_empty())
}

#[tauri::command]
fn update_token_status() -> bool {
    read_update_token().is_some()
}

#[tauri::command]
fn set_update_token(token: String) -> Result<(), String> {
    let entry = keyring::Entry::new(KEYRING_SERVICE, KEYRING_USER)
        .map_err(|e| format!("凭据管理器不可用: {e}"))?;
    if token.trim().is_empty() {
        let _ = entry.delete_credential();
        return Ok(());
    }
    entry
        .set_password(token.trim())
        .map_err(|e| format!("保存令牌失败: {e}"))
}

#[derive(Serialize)]
struct UpdateInfoView {
    current_version: String,
    latest_version: String,
    tag_name: String,
    notes: String,
    html_url: Option<String>,
    has_update: bool,
    asset_size: u64,
    can_hot_swap: bool,
    writable_reason: Option<String>,
    via_api: bool,
}

impl From<&UpdateInfo> for UpdateInfoView {
    fn from(info: &UpdateInfo) -> Self {
        Self {
            current_version: info.current_version.clone(),
            latest_version: info.latest_version.clone(),
            tag_name: info.tag_name.clone(),
            notes: info.notes.clone(),
            html_url: info.html_url.clone(),
            has_update: info.has_update,
            asset_size: info.asset_size,
            can_hot_swap: info.can_hot_swap,
            writable_reason: info.writable_reason.clone(),
            via_api: info.via_api,
        }
    }
}

#[tauri::command]
async fn check_for_updates(
    state: State<'_, AppState>,
) -> Result<UpdateInfoView, String> {
    let token = read_update_token();
    let info = tauri::async_runtime::spawn_blocking(move || {
        updater::check_for_updates(token.as_deref())
    })
    .await
    .map_err(|e| format!("检查更新任务失败: {e}"))??;
    let view = UpdateInfoView::from(&info);
    if let Ok(mut slot) = state.last_update.lock() {
        *slot = Some(info);
    }
    Ok(view)
}

/// 下载并校验更新，返回后端会话 id；界面 apply 时只回传 id。
#[tauri::command]
async fn download_update(
    app: tauri::AppHandle,
    state: State<'_, AppState>,
) -> Result<String, String> {
    let info = state
        .last_update
        .lock()
        .map_err(|_| "状态异常".to_string())?
        .clone()
        .ok_or_else(|| "请先检查更新".to_string())?;
    if !info.has_update {
        return Err("当前已是最新版本".to_string());
    }
    let token = read_update_token();
    // UpdaterState 需跨线程共享：用原始指针不安全，改为在阻塞线程内
    // 借用全局静态状态（见下方 UPDATER）。
    let session = tauri::async_runtime::spawn_blocking(move || {
        updater::download_update(updater_state(), &info, token.as_deref(), |done, total| {
            let _ = app.emit(
                "update-progress",
                serde_json::json!({ "done": done, "total": total }),
            );
        })
    })
    .await
    .map_err(|e| format!("下载更新任务失败: {e}"))??;
    Ok(session.id)
}

static UPDATER: std::sync::OnceLock<UpdaterState> = std::sync::OnceLock::new();

fn updater_state() -> &'static UpdaterState {
    UPDATER.get_or_init(UpdaterState::default)
}

#[tauri::command]
fn apply_update_and_restart(
    state: State<'_, AppState>,
    session_id: String,
) -> Result<(), String> {
    // 重启前先锁库清剪贴板
    clear_clipboard_if_ours(&state);
    if let Ok(mut guard) = state.key.lock() {
        *guard = None;
    }
    updater::apply_update_and_restart(updater_state(), &session_id)
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let wait_pid = updater::parse_wait_pid_from_args();
    updater::wait_old_process_and_cleanup(wait_pid);
    let _ = updater_state();

    let db = Database::open(db_path()).expect("打开密码库失败");
    let state = AppState {
        db,
        key: Mutex::new(None),
        clipboard_gen: AtomicU64::new(0),
        clipboard_text: Mutex::new(None),
        last_update: Mutex::new(None),
    };

    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_window_state::Builder::default().build())
        .manage(state)
        .invoke_handler(tauri::generate_handler![
            vault_status,
            setup_master_password,
            unlock,
            lock,
            list_categories,
            add_category,
            rename_category,
            delete_category,
            move_category,
            get_counts,
            list_items,
            get_item,
            add_item,
            update_item,
            delete_item,
            toggle_favorite,
            audit,
            generate_password,
            password_strength,
            copy_secret,
            clear_secret,
            open_data_folder,
            open_url,
            export_backup,
            validate_backup,
            restore_backup,
            update_token_status,
            set_update_token,
            check_for_updates,
            download_update,
            apply_update_and_restart,
        ])
        .run(tauri::generate_context!())
        .expect("error while running Password Vault");
}
