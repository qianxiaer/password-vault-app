"""
SQLite 本地安全持久化存储引擎
管理 meta、categories (自定义分类) 和 items (密码条目)
"""

import os
import sys
import shutil
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple, Iterator

VAULT_REQUIRED_TABLES = ("vault_meta", "vault_items")
VAULT_REQUIRED_KEYS = ("master_salt", "verifier_ciphertext", "verifier_iv")


def validate_vault_file(path: str) -> Tuple[bool, str]:
    """
    校验指定文件是否为可用的保险箱数据库（只读打开，不做任何修改）。
    返回 (是否有效, 说明文字)
    """
    if not os.path.isfile(path):
        return False, "文件不存在或不是文件"

    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        return False, f"无法打开文件: {exc}"

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}
        missing_tables = [t for t in VAULT_REQUIRED_TABLES if t not in tables]
        if missing_tables:
            return False, "缺少数据表：" + "、".join(missing_tables)

        cursor.execute("SELECT key FROM vault_meta")
        keys = {row[0] for row in cursor.fetchall()}
        missing_keys = [k for k in VAULT_REQUIRED_KEYS if k not in keys]
        if missing_keys:
            return False, "缺少主密码元数据，可能不是本软件导出的备份"

        cursor.execute("SELECT COUNT(*) FROM vault_items")
        count = cursor.fetchone()[0]
        return True, f"包含 {count} 个密码条目"
    except sqlite3.DatabaseError as exc:
        return False, f"不是有效的 SQLite 数据库: {exc}"
    finally:
        conn.close()



def get_default_db_path() -> str:
    """
    获取数据库持久化存储路径
    默认统一存放在用户个人“文档”目录下：~/Documents/PasswordVault/vault.db
    即使单 EXE 被放置在桌面或任何路径，桌面也不会产生冗余文件夹
    """
    docs_dir = None
    try:
        import ctypes.wintypes
        CSIDL_PERSONAL = 5  # My Documents
        SHGFP_TYPE_CURRENT = 0
        buf = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_PERSONAL, None, SHGFP_TYPE_CURRENT, buf)
        if buf.value and os.path.exists(buf.value):
            docs_dir = buf.value
    except Exception:
        pass

    if not docs_dir or not os.path.exists(docs_dir):
        docs_dir = os.path.join(os.path.expanduser("~"), "Documents")

    vault_dir = os.path.join(docs_dir, "PasswordVault")
    try:
        os.makedirs(vault_dir, exist_ok=True)
    except Exception:
        # 回退至 APPDATA
        appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
        vault_dir = os.path.join(appdata, "PasswordVault")
        os.makedirs(vault_dir, exist_ok=True)

    target_db = os.path.join(vault_dir, "vault.db")

    # 兼容性迁移：若个人文档下尚未有数据库，而此前旧路径 data/vault.db 存在，则平滑迁移
    try:
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        old_data_db = os.path.join(base_dir, "data", "vault.db")
        if os.path.exists(old_data_db) and not os.path.exists(target_db):
            import shutil
            shutil.copy2(old_data_db, target_db)
    except Exception:
        pass

    return target_db


class Database:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or get_default_db_path()
        self._init_tables()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        """
        数据库会话上下文：正常退出自动提交，异常自动回滚，无论如何都会关闭连接。
        避免依赖 Python 垃圾回收来释放 SQLite 文件句柄。
        """
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_tables(self):
        with self.session() as conn:
            cursor = conn.cursor()
            # 1. 元信息表（安全盐、校验密文）
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS vault_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """)

            # 2. 自定义分类表
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS vault_categories (
                id TEXT PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                sort_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            # 3. 密码条目数据表（敏感数据完全处于密文存储）
            cursor.execute("""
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
            );
            """)

            # 插入默认分类（若为空）
            cursor.execute("SELECT COUNT(*) as count FROM vault_categories")
            if cursor.fetchone()["count"] == 0:
                default_cats = [
                    ("常用网站", 1),
                    ("工作办公", 2),
                    ("社交网络", 3),
                    ("金融支付", 4),
                    ("游戏娱乐", 5),
                ]
                for name, sort_order in default_cats:
                    cursor.execute(
                        "INSERT INTO vault_categories (id, name, sort_order) VALUES (?, ?, ?)",
                        (str(uuid.uuid4()), name, sort_order)
                    )
            conn.commit()

    # ==========================
    # 主密码与元信息
    # ==========================
    def is_vault_initialized(self) -> bool:
        """检查保险箱是否已经设置过主密码"""
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as cnt FROM vault_meta WHERE key='master_salt'")
            return cursor.fetchone()["cnt"] > 0

    def initialize_vault(self, salt_b64: str, verifier_b64: str, iv_b64: str, force: bool = False):
        """首次初始化：保存主盐与校验密文。若已存在主密钥元数据，严禁意外覆盖。"""
        if not force and self.is_vault_initialized():
            # 已有主密钥，保护现有生产数据库不被覆盖
            return

        now = datetime.now().isoformat()
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.executemany(
                "INSERT OR REPLACE INTO vault_meta (key, value) VALUES (?, ?)",
                [
                    ("master_salt", salt_b64),
                    ("verifier_ciphertext", verifier_b64),
                    ("verifier_iv", iv_b64),
                    ("created_at", now),
                ]
            )
            conn.commit()

    def get_vault_meta(self) -> Dict[str, str]:
        """获取主盐与校验密文"""
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM vault_meta")
            rows = cursor.fetchall()
            return {row["key"]: row["value"] for row in rows}

    # ==========================
    # 自定义分类管理 (CRUD)
    # ==========================
    def get_categories(self) -> List[Dict[str, Any]]:
        """获取全部自定义分类，附带该分类下的条目数量"""
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT c.id, c.name, c.sort_order, COUNT(i.id) as item_count
            FROM vault_categories c
            LEFT JOIN vault_items i ON c.id = i.category_id
            GROUP BY c.id
            ORDER BY c.sort_order ASC, c.created_at ASC
            """)
            return [dict(row) for row in cursor.fetchall()]

    def add_category(self, name: str) -> str:
        """新建自定义分类（自动排到列表末尾）"""
        name = name.strip()
        if not name:
            raise ValueError("分类名称不能为空")
        new_id = str(uuid.uuid4())
        with self.session() as conn:
            cursor = conn.cursor()
            # 取当前最大值 +1，保证新建分类追加在末尾而不是与其它分类并列
            cursor.execute("SELECT COALESCE(MAX(sort_order), -1) + 1 AS next_order FROM vault_categories")
            next_order = cursor.fetchone()["next_order"]
            cursor.execute(
                "INSERT INTO vault_categories (id, name, sort_order) VALUES (?, ?, ?)",
                (new_id, name, next_order)
            )
            conn.commit()
        return new_id

    def reorder_categories(self, ordered_ids: List[str]):
        """按传入的 id 顺序重写排序值（0..n-1），未列出的分类保持原相对顺序排在末尾"""
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM vault_categories ORDER BY sort_order ASC, created_at ASC")
            existing = [row["id"] for row in cursor.fetchall()]

            ordered = [cid for cid in ordered_ids if cid in existing]
            ordered += [cid for cid in existing if cid not in ordered]

            for idx, cid in enumerate(ordered):
                cursor.execute(
                    "UPDATE vault_categories SET sort_order = ? WHERE id = ?",
                    (idx, cid)
                )
            conn.commit()

    def move_category(self, category_id: str, direction: int) -> bool:
        """
        调整分类顺序：direction = -1 上移，+1 下移。
        已在列表顶端/底端时返回 False，便于界面判断是否需要提示。
        """
        if direction == 0:
            return False
        ids = [c["id"] for c in self.get_categories()]
        if category_id not in ids:
            return False
        idx = ids.index(category_id)
        target = idx + direction
        if target < 0 or target >= len(ids):
            return False
        ids[idx], ids[target] = ids[target], ids[idx]
        self.reorder_categories(ids)
        return True

    def update_category(self, category_id: str, new_name: str):
        """重命名分类"""
        new_name = new_name.strip()
        if not new_name:
            raise ValueError("分类名称不能为空")
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE vault_categories SET name = ? WHERE id = ?",
                (new_name, category_id)
            )
            conn.commit()

    def delete_category(self, category_id: str):
        """删除分类。分类下的条目会自动置为 NULL (未分类)，不会丢失数据"""
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM vault_categories WHERE id = ?", (category_id,))
            conn.commit()

    # ==========================
    # 密码条目数据管理 (CRUD)
    # ==========================
    def add_item(
        self,
        title: str,
        category_id: Optional[str],
        url: str,
        encrypted_payload: str,
        iv: str,
        is_favorite: bool = False
    ) -> str:
        """新增密码条目"""
        item_id = str(uuid.uuid4())
        now = datetime.now().isoformat()
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO vault_items 
            (id, title, category_id, url, encrypted_payload, iv, is_favorite, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item_id,
                title.strip(),
                category_id if category_id else None,
                url.strip(),
                encrypted_payload,
                iv,
                1 if is_favorite else 0,
                now,
                now
            ))
            conn.commit()
        return item_id

    def update_item(
        self,
        item_id: str,
        title: str,
        category_id: Optional[str],
        url: str,
        encrypted_payload: str,
        iv: str,
        is_favorite: Optional[bool] = None
    ):
        """更新密码条目"""
        now = datetime.now().isoformat()
        with self.session() as conn:
            cursor = conn.cursor()
            if is_favorite is not None:
                cursor.execute("""
                UPDATE vault_items 
                SET title = ?, category_id = ?, url = ?, encrypted_payload = ?, iv = ?, is_favorite = ?, updated_at = ?
                WHERE id = ?
                """, (
                    title.strip(),
                    category_id if category_id else None,
                    url.strip(),
                    encrypted_payload,
                    iv,
                    1 if is_favorite else 0,
                    now,
                    item_id
                ))
            else:
                cursor.execute("""
                UPDATE vault_items 
                SET title = ?, category_id = ?, url = ?, encrypted_payload = ?, iv = ?, updated_at = ?
                WHERE id = ?
                """, (
                    title.strip(),
                    category_id if category_id else None,
                    url.strip(),
                    encrypted_payload,
                    iv,
                    now,
                    item_id
                ))
            conn.commit()

    def toggle_favorite(self, item_id: str) -> bool:
        """切换星标收藏状态"""
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT is_favorite FROM vault_items WHERE id = ?", (item_id,))
            row = cursor.fetchone()
            if not row:
                return False
            new_val = 0 if row["is_favorite"] == 1 else 1
            cursor.execute("UPDATE vault_items SET is_favorite = ? WHERE id = ?", (new_val, item_id))
            conn.commit()
            return new_val == 1

    def delete_item(self, item_id: str):
        """删除密码条目"""
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM vault_items WHERE id = ?", (item_id,))
            conn.commit()

    def list_items(
        self,
        category_id: Optional[str] = None,
        search_kw: Optional[str] = None,
        favorite_only: bool = False
    ) -> List[Dict[str, Any]]:
        """获取条目列表（按分类、搜索词、收藏过滤）"""
        query = """
        SELECT i.id, i.title, i.category_id, i.url, i.encrypted_payload, i.iv, 
               i.is_favorite, i.created_at, i.updated_at, c.name as category_name
        FROM vault_items i
        LEFT JOIN vault_categories c ON i.category_id = c.id
        WHERE 1=1
        """
        params = []

        if favorite_only:
            query += " AND i.is_favorite = 1"
        elif category_id == "__uncategorized__":
            query += " AND i.category_id IS NULL"
        elif category_id and category_id != "__all__":
            query += " AND i.category_id = ?"
            params.append(category_id)

        if search_kw:
            query += " AND (i.title LIKE ? OR i.url LIKE ?)"
            kw = f"%{search_kw.strip()}%"
            params.extend([kw, kw])

        query += " ORDER BY i.is_favorite DESC, i.updated_at DESC"

        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_counts(self) -> Dict[str, int]:
        """获取统计数字（全部数量、收藏数量、未分类数量）"""
        with self.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as cnt FROM vault_items")
            total = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) as cnt FROM vault_items WHERE is_favorite = 1")
            fav = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) as cnt FROM vault_items WHERE category_id IS NULL")
            uncat = cursor.fetchone()["cnt"]

            return {"total": total, "favorites": fav, "uncategorized": uncat}

    # ==========================
    # 备份导出与还原
    # ==========================
    def export_backup(self, dest_path: str):
        """使用 SQLite 在线备份 API 导出一致性快照（比直接复制文件更安全）"""
        dest_dir = os.path.dirname(os.path.abspath(dest_path))
        if dest_dir:
            os.makedirs(dest_dir, exist_ok=True)
        if os.path.exists(dest_path):
            os.remove(dest_path)

        dest = sqlite3.connect(dest_path)
        try:
            with self.session() as conn:
                conn.backup(dest)
        finally:
            dest.close()

    def restore_from(self, src_path: str) -> str:
        """
        用备份文件覆盖当前数据库。
        覆盖前会先把当前库另存为安全副本，返回该副本路径。
        调用方需在还原后强制重新解锁（盐值与主密码校验密文都会被替换）。
        """
        ok, message = validate_vault_file(src_path)
        if not ok:
            raise ValueError(message)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safety_copy = f"{self.db_path}.before_restore_{stamp}"
        if os.path.exists(self.db_path):
            shutil.copy2(self.db_path, safety_copy)

        # 清掉可能残留的日志文件，避免 SQLite 用旧日志回滚掉刚还原的数据
        for suffix in ("-journal", "-wal", "-shm"):
            stale = self.db_path + suffix
            if os.path.exists(stale):
                try:
                    os.remove(stale)
                except OSError:
                    pass

        shutil.copy2(src_path, self.db_path)
        return safety_copy
