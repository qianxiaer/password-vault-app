//! SQLite 存储：表结构与旧 PyQt6 版（src/database.py）完全一致，
//! vault_meta / vault_categories / vault_items 三表同名同列，
//! 新版直接打开旧 vault.db，不做格式迁移。

use rusqlite::{params, Connection, OpenFlags};
use serde::Serialize;
use std::collections::HashMap;
use std::path::{Path, PathBuf};

pub const REQUIRED_TABLES: [&str; 2] = ["vault_meta", "vault_items"];
pub const REQUIRED_KEYS: [&str; 3] = ["master_salt", "verifier_ciphertext", "verifier_iv"];

#[derive(Debug, Clone, Serialize)]
pub struct Category {
    pub id: String,
    pub name: String,
    pub sort_order: i64,
    pub item_count: i64,
}

#[derive(Debug, Clone, Serialize)]
pub struct ItemRow {
    pub id: String,
    pub title: String,
    pub category_id: Option<String>,
    pub category_name: Option<String>,
    pub url: String,
    pub encrypted_payload: String,
    pub iv: String,
    pub is_favorite: bool,
    pub created_at: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize)]
pub struct Counts {
    pub total: i64,
    pub favorites: i64,
    pub uncategorized: i64,
}

fn now_local_sql() -> &'static str {
    "strftime('%Y-%m-%dT%H:%M:%f','now','localtime')"
}

pub struct Database {
    pub path: PathBuf,
}

impl Database {
    pub fn open(path: PathBuf) -> Result<Self, String> {
        if let Some(parent) = path.parent() {
            std::fs::create_dir_all(parent)
                .map_err(|e| format!("创建数据目录失败: {e}"))?;
        }
        let db = Self { path };
        db.init_tables()?;
        Ok(db)
    }

    fn conn(&self) -> Result<Connection, String> {
        let conn = Connection::open(&self.path).map_err(|e| format!("打开数据库失败: {e}"))?;
        conn.execute_batch("PRAGMA foreign_keys = ON;")
            .map_err(|e| format!("初始化数据库连接失败: {e}"))?;
        Ok(conn)
    }

    fn init_tables(&self) -> Result<(), String> {
        let conn = self.conn()?;
        conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS vault_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS vault_categories (
                id TEXT PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                sort_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS vault_items (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                category_id TEXT,
                url TEXT,
                encrypted_payload TEXT NOT NULL,
                iv TEXT NOT NULL,
                is_favorite INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES vault_categories(id) ON DELETE SET NULL
            );",
        )
        .map_err(|e| format!("建表失败: {e}"))?;

        let count: i64 = conn
            .query_row("SELECT COUNT(*) FROM vault_categories", [], |r| r.get(0))
            .map_err(|e| format!("读取分类失败: {e}"))?;
        if count == 0 {
            for (name, order) in [
                ("常用网站", 1),
                ("工作办公", 2),
                ("社交网络", 3),
                ("金融支付", 4),
                ("游戏娱乐", 5),
            ] {
                conn.execute(
                    "INSERT INTO vault_categories (id, name, sort_order) VALUES (?1, ?2, ?3)",
                    params![uuid::Uuid::new_v4().to_string(), name, order],
                )
                .map_err(|e| format!("插入默认分类失败: {e}"))?;
            }
        }
        Ok(())
    }

    pub fn is_initialized(&self) -> Result<bool, String> {
        let conn = self.conn()?;
        let cnt: i64 = conn
            .query_row(
                "SELECT COUNT(*) FROM vault_meta WHERE key='master_salt'",
                [],
                |r| r.get(0),
            )
            .map_err(|e| format!("读取元信息失败: {e}"))?;
        Ok(cnt > 0)
    }

    /// 首次初始化；已有主密钥时拒绝覆盖（与旧版一致）。
    pub fn initialize_vault(
        &self,
        salt_b64: &str,
        verifier_b64: &str,
        iv_b64: &str,
    ) -> Result<(), String> {
        if self.is_initialized()? {
            return Err("保险箱已初始化，拒绝覆盖主密钥".to_string());
        }
        let conn = self.conn()?;
        for (k, v) in [
            ("master_salt", salt_b64),
            ("verifier_ciphertext", verifier_b64),
            ("verifier_iv", iv_b64),
        ] {
            conn.execute(
                "INSERT OR REPLACE INTO vault_meta (key, value) VALUES (?1, ?2)",
                params![k, v],
            )
            .map_err(|e| format!("写入元信息失败: {e}"))?;
        }
        conn.execute(
            &format!(
                "INSERT OR REPLACE INTO vault_meta (key, value) VALUES ('created_at', {})",
                now_local_sql()
            ),
            [],
        )
        .map_err(|e| format!("写入元信息失败: {e}"))?;
        Ok(())
    }

    pub fn meta(&self) -> Result<HashMap<String, String>, String> {
        let conn = self.conn()?;
        let mut stmt = conn
            .prepare("SELECT key, value FROM vault_meta")
            .map_err(|e| format!("读取元信息失败: {e}"))?;
        let rows = stmt
            .query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)))
            .map_err(|e| format!("读取元信息失败: {e}"))?;
        let mut map = HashMap::new();
        for row in rows {
            let (k, v) = row.map_err(|e| format!("读取元信息失败: {e}"))?;
            map.insert(k, v);
        }
        Ok(map)
    }

    // ---- 分类 ----
    pub fn categories(&self) -> Result<Vec<Category>, String> {
        let conn = self.conn()?;
        let mut stmt = conn
            .prepare(
                "SELECT c.id, c.name, c.sort_order, COUNT(i.id) AS item_count
                 FROM vault_categories c
                 LEFT JOIN vault_items i ON c.id = i.category_id
                 GROUP BY c.id
                 ORDER BY c.sort_order ASC, c.created_at ASC",
            )
            .map_err(|e| format!("读取分类失败: {e}"))?;
        let rows = stmt
            .query_map([], |r| {
                Ok(Category {
                    id: r.get(0)?,
                    name: r.get(1)?,
                    sort_order: r.get(2)?,
                    item_count: r.get(3)?,
                })
            })
            .map_err(|e| format!("读取分类失败: {e}"))?;
        rows.collect::<Result<Vec<_>, _>>()
            .map_err(|e| format!("读取分类失败: {e}"))
    }

    pub fn add_category(&self, name: &str) -> Result<String, String> {
        let name = name.trim();
        if name.is_empty() {
            return Err("分类名称不能为空".to_string());
        }
        let conn = self.conn()?;
        let next: i64 = conn
            .query_row(
                "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM vault_categories",
                [],
                |r| r.get(0),
            )
            .map_err(|e| format!("读取分类失败: {e}"))?;
        let id = uuid::Uuid::new_v4().to_string();
        conn.execute(
            "INSERT INTO vault_categories (id, name, sort_order) VALUES (?1, ?2, ?3)",
            params![id, name, next],
        )
        .map_err(|e| format!("新建分类失败（名称可能重复）: {e}"))?;
        Ok(id)
    }

    pub fn rename_category(&self, id: &str, name: &str) -> Result<(), String> {
        let name = name.trim();
        if name.is_empty() {
            return Err("分类名称不能为空".to_string());
        }
        let conn = self.conn()?;
        let n = conn
            .execute(
                "UPDATE vault_categories SET name = ?1 WHERE id = ?2",
                params![name, id],
            )
            .map_err(|e| format!("重命名分类失败（名称可能重复）: {e}"))?;
        if n == 0 {
            return Err("分类不存在".to_string());
        }
        Ok(())
    }

    /// 删除分类，条目 category_id 置 NULL（未分类），不丢数据。
    pub fn delete_category(&self, id: &str) -> Result<(), String> {
        let conn = self.conn()?;
        conn.execute("DELETE FROM vault_categories WHERE id = ?1", params![id])
            .map_err(|e| format!("删除分类失败: {e}"))?;
        Ok(())
    }

    pub fn reorder_categories(&self, ordered_ids: &[String]) -> Result<(), String> {
        let existing: Vec<String> = self.categories()?.into_iter().map(|c| c.id).collect();
        let mut ordered: Vec<String> = ordered_ids
            .iter()
            .filter(|id| existing.contains(id))
            .cloned()
            .collect();
        for id in &existing {
            if !ordered.contains(id) {
                ordered.push(id.clone());
            }
        }
        let conn = self.conn()?;
        for (idx, id) in ordered.iter().enumerate() {
            conn.execute(
                "UPDATE vault_categories SET sort_order = ?1 WHERE id = ?2",
                params![idx as i64, id],
            )
            .map_err(|e| format!("调整分类顺序失败: {e}"))?;
        }
        Ok(())
    }

    pub fn move_category(&self, id: &str, direction: i64) -> Result<bool, String> {
        if direction == 0 {
            return Ok(false);
        }
        let mut ids: Vec<String> = self.categories()?.into_iter().map(|c| c.id).collect();
        let Some(idx) = ids.iter().position(|x| x == id) else {
            return Ok(false);
        };
        let target = idx as i64 + direction;
        if target < 0 || target as usize >= ids.len() {
            return Ok(false);
        }
        ids.swap(idx, target as usize);
        self.reorder_categories(&ids)?;
        Ok(true)
    }

    // ---- 条目 ----
    #[allow(clippy::too_many_arguments)]
    pub fn add_item(
        &self,
        title: &str,
        category_id: Option<&str>,
        url: &str,
        encrypted_payload: &str,
        iv: &str,
        is_favorite: bool,
    ) -> Result<String, String> {
        let id = uuid::Uuid::new_v4().to_string();
        let conn = self.conn()?;
        conn.execute(
            &format!(
                "INSERT INTO vault_items
                 (id, title, category_id, url, encrypted_payload, iv, is_favorite, created_at, updated_at)
                 VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, {now}, {now})",
                now = now_local_sql()
            ),
            params![
                id,
                title.trim(),
                category_id.filter(|s| !s.is_empty()),
                url.trim(),
                encrypted_payload,
                iv,
                if is_favorite { 1 } else { 0 }
            ],
        )
        .map_err(|e| format!("新增条目失败: {e}"))?;
        Ok(id)
    }

    #[allow(clippy::too_many_arguments)]
    pub fn update_item(
        &self,
        id: &str,
        title: &str,
        category_id: Option<&str>,
        url: &str,
        encrypted_payload: &str,
        iv: &str,
        is_favorite: Option<bool>,
    ) -> Result<(), String> {
        let conn = self.conn()?;
        let n = match is_favorite {
            Some(fav) => conn.execute(
                &format!(
                    "UPDATE vault_items SET title=?1, category_id=?2, url=?3,
                     encrypted_payload=?4, iv=?5, is_favorite=?6, updated_at={now}
                     WHERE id=?7",
                    now = now_local_sql()
                ),
                params![
                    title.trim(),
                    category_id.filter(|s| !s.is_empty()),
                    url.trim(),
                    encrypted_payload,
                    iv,
                    if fav { 1 } else { 0 },
                    id
                ],
            ),
            None => conn.execute(
                &format!(
                    "UPDATE vault_items SET title=?1, category_id=?2, url=?3,
                     encrypted_payload=?4, iv=?5, updated_at={now}
                     WHERE id=?6",
                    now = now_local_sql()
                ),
                params![
                    title.trim(),
                    category_id.filter(|s| !s.is_empty()),
                    url.trim(),
                    encrypted_payload,
                    iv,
                    id
                ],
            ),
        }
        .map_err(|e| format!("更新条目失败: {e}"))?;
        if n == 0 {
            return Err("条目不存在".to_string());
        }
        Ok(())
    }

    pub fn toggle_favorite(&self, id: &str) -> Result<bool, String> {
        let conn = self.conn()?;
        let cur: Option<i64> = conn
            .query_row(
                "SELECT is_favorite FROM vault_items WHERE id = ?1",
                params![id],
                |r| r.get(0),
            )
            .ok();
        let Some(cur) = cur else {
            return Err("条目不存在".to_string());
        };
        let new_val = if cur == 1 { 0 } else { 1 };
        conn.execute(
            "UPDATE vault_items SET is_favorite = ?1 WHERE id = ?2",
            params![new_val, id],
        )
        .map_err(|e| format!("切换收藏失败: {e}"))?;
        Ok(new_val == 1)
    }

    pub fn delete_item(&self, id: &str) -> Result<(), String> {
        let conn = self.conn()?;
        conn.execute("DELETE FROM vault_items WHERE id = ?1", params![id])
            .map_err(|e| format!("删除条目失败: {e}"))?;
        Ok(())
    }

    /// category_id: None/__all__ 全部，__uncategorized__ 未分类，其余按分类。
    pub fn list_items(
        &self,
        category_id: Option<&str>,
        favorite_only: bool,
    ) -> Result<Vec<ItemRow>, String> {
        let mut sql = String::from(
            "SELECT i.id, i.title, i.category_id, i.url, i.encrypted_payload, i.iv,
                    i.is_favorite, i.created_at, i.updated_at, c.name
             FROM vault_items i
             LEFT JOIN vault_categories c ON i.category_id = c.id
             WHERE 1=1",
        );
        let mut args: Vec<String> = Vec::new();
        if favorite_only {
            sql.push_str(" AND i.is_favorite = 1");
        } else {
            match category_id {
                Some("__uncategorized__") => sql.push_str(" AND i.category_id IS NULL"),
                Some("__all__") | None | Some("") => {}
                Some(cid) => {
                    sql.push_str(" AND i.category_id = ?");
                    args.push(cid.to_string());
                }
            }
        }
        sql.push_str(" ORDER BY i.is_favorite DESC, i.updated_at DESC");

        let conn = self.conn()?;
        let mut stmt = conn
            .prepare(&sql)
            .map_err(|e| format!("读取条目失败: {e}"))?;
        let rows = stmt
            .query_map(rusqlite::params_from_iter(args.iter()), |r| {
                Ok(ItemRow {
                    id: r.get(0)?,
                    title: r.get(1)?,
                    category_id: r.get(2)?,
                    url: r.get::<_, Option<String>>(3)?.unwrap_or_default(),
                    encrypted_payload: r.get(4)?,
                    iv: r.get(5)?,
                    is_favorite: r.get::<_, i64>(6)? == 1,
                    created_at: r.get::<_, Option<String>>(7)?.unwrap_or_default(),
                    updated_at: r.get::<_, Option<String>>(8)?.unwrap_or_default(),
                    category_name: r.get(9)?,
                })
            })
            .map_err(|e| format!("读取条目失败: {e}"))?;
        rows.collect::<Result<Vec<_>, _>>()
            .map_err(|e| format!("读取条目失败: {e}"))
    }

    pub fn get_item(&self, id: &str) -> Result<ItemRow, String> {
        self.list_items(None, false)?
            .into_iter()
            .find(|i| i.id == id)
            .ok_or_else(|| "条目不存在".to_string())
    }

    pub fn counts(&self) -> Result<Counts, String> {
        let conn = self.conn()?;
        let q = |sql: &str| -> Result<i64, String> {
            conn.query_row(sql, [], |r| r.get(0))
                .map_err(|e| format!("读取统计失败: {e}"))
        };
        Ok(Counts {
            total: q("SELECT COUNT(*) FROM vault_items")?,
            favorites: q("SELECT COUNT(*) FROM vault_items WHERE is_favorite = 1")?,
            uncategorized: q("SELECT COUNT(*) FROM vault_items WHERE category_id IS NULL")?,
        })
    }

    // ---- 备份 / 还原 ----
    /// SQLite 在线备份 API 导出一致性快照（与旧版 export_backup 一致）。
    pub fn export_backup(&self, dest: &Path) -> Result<String, String> {
        if let Some(parent) = dest.parent() {
            if !parent.as_os_str().is_empty() {
                std::fs::create_dir_all(parent)
                    .map_err(|e| format!("创建备份目录失败: {e}"))?;
            }
        }
        if dest.exists() {
            std::fs::remove_file(dest).map_err(|e| format!("覆盖旧备份失败: {e}"))?;
        }
        let src = self.conn()?;
        let mut dst =
            Connection::open(dest).map_err(|e| format!("创建备份文件失败: {e}"))?;
        let backup = rusqlite::backup::Backup::new(&src, &mut dst)
            .map_err(|e| format!("备份失败: {e}"))?;
        backup
            .run_to_completion(100, std::time::Duration::from_millis(10), None)
            .map_err(|e| format!("备份失败: {e}"))?;
        drop(backup);
        drop(dst);
        validate_vault_file(dest)
    }

    /// 用备份覆盖当前库；覆盖前另存安全副本并返回其路径。调用方须强制重新解锁。
    pub fn restore_from(&self, src: &Path) -> Result<String, String> {
        validate_vault_file(src)?;
        let stamp = {
            let conn = self.conn()?;
            conn.query_row(
                "SELECT strftime('%Y%m%d_%H%M%S','now','localtime')",
                [],
                |r| r.get::<_, String>(0),
            )
            .unwrap_or_else(|_| "unknown".to_string())
        };
        let safety = PathBuf::from(format!(
            "{}.before_restore_{stamp}",
            self.path.display()
        ));
        if self.path.exists() {
            std::fs::copy(&self.path, &safety)
                .map_err(|e| format!("保存还原前安全副本失败: {e}"))?;
        }
        for suffix in ["-journal", "-wal", "-shm"] {
            let stale = PathBuf::from(format!("{}{suffix}", self.path.display()));
            let _ = std::fs::remove_file(stale);
        }
        std::fs::copy(src, &self.path).map_err(|e| format!("还原失败: {e}"))?;
        self.init_tables()?;
        Ok(safety.display().to_string())
    }
}

/// 只读校验文件是否为可用保险箱库，返回说明（与旧版 validate_vault_file 一致）。
pub fn validate_vault_file(path: &Path) -> Result<String, String> {
    if !path.is_file() {
        return Err("文件不存在或不是文件".to_string());
    }
    let conn = Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY)
        .map_err(|e| format!("无法打开文件: {e}"))?;
    let mut stmt = conn
        .prepare("SELECT name FROM sqlite_master WHERE type='table'")
        .map_err(|e| format!("不是有效的 SQLite 数据库: {e}"))?;
    let tables: Vec<String> = stmt
        .query_map([], |r| r.get(0))
        .map_err(|e| format!("不是有效的 SQLite 数据库: {e}"))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("不是有效的 SQLite 数据库: {e}"))?;
    let missing: Vec<&str> = REQUIRED_TABLES
        .iter()
        .filter(|t| !tables.iter().any(|x| x == *t))
        .copied()
        .collect();
    if !missing.is_empty() {
        return Err(format!("缺少数据表：{}", missing.join("、")));
    }
    let mut stmt = conn
        .prepare("SELECT key FROM vault_meta")
        .map_err(|e| format!("不是有效的 SQLite 数据库: {e}"))?;
    let keys: Vec<String> = stmt
        .query_map([], |r| r.get(0))
        .map_err(|e| format!("不是有效的 SQLite 数据库: {e}"))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("不是有效的 SQLite 数据库: {e}"))?;
    if REQUIRED_KEYS.iter().any(|k| !keys.iter().any(|x| x == k)) {
        return Err("缺少主密码元数据，可能不是本软件导出的备份".to_string());
    }
    let count: i64 = conn
        .query_row("SELECT COUNT(*) FROM vault_items", [], |r| r.get(0))
        .map_err(|e| format!("不是有效的 SQLite 数据库: {e}"))?;
    Ok(format!("包含 {count} 个密码条目"))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_db() -> (Database, PathBuf) {
        let dir = std::env::temp_dir().join(format!("pv-test-{}", uuid::Uuid::new_v4()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("vault.db");
        (Database::open(path.clone()).unwrap(), path)
    }

    #[test]
    fn category_crud_and_delete_sets_uncategorized() {
        let (db, _p) = temp_db();
        assert_eq!(db.categories().unwrap().len(), 5);
        let cid = db.add_category("测试分类").unwrap();
        let item = db
            .add_item("t", Some(&cid), "", "ct", "iv", false)
            .unwrap();
        db.delete_category(&cid).unwrap();
        let row = db.get_item(&item).unwrap();
        assert!(row.category_id.is_none());
        assert_eq!(db.counts().unwrap().uncategorized, 1);
    }

    #[test]
    fn backup_restore_roundtrip() {
        let (db, path) = temp_db();
        db.initialize_vault("c2FsdA==", "dmVyaWZpZXI=", "aXY=").unwrap();
        db.add_item("a", None, "", "ct", "iv", true).unwrap();
        let backup = path.with_file_name("backup.db");
        let msg = db.export_backup(&backup).unwrap();
        assert!(msg.contains('1'));
        db.delete_item(&db.list_items(None, false).unwrap()[0].id)
            .unwrap();
        assert_eq!(db.counts().unwrap().total, 0);
        let safety = db.restore_from(&backup).unwrap();
        assert!(Path::new(&safety).exists());
        assert_eq!(db.counts().unwrap().total, 1);
        assert!(validate_vault_file(&path).is_ok());
        assert!(validate_vault_file(Path::new("/nonexistent/x.db")).is_err());
    }
}
