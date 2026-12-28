"""
自动化测试与逻辑自校验脚本
"""

import os
import shutil
import tempfile
from src.crypto import CryptoManager
from src.generator import PasswordGenerator
from src.database import Database

def run_tests():
    print("=== 1. 测试 CryptoManager 加解密逻辑 ===")
    master_pwd = "MySuperSecretMasterPassword2026!"
    salt = CryptoManager.generate_salt()
    key = CryptoManager.derive_key(master_pwd, salt)
    assert len(key) == 32, "派生密钥应为 32 字节 (256 位)"

    verifier_c, verifier_iv = CryptoManager.create_verifier(key)
    assert CryptoManager.verify_master_password(key, verifier_c, verifier_iv) is True
    wrong_key = CryptoManager.derive_key("WrongPassword123", salt)
    assert CryptoManager.verify_master_password(wrong_key, verifier_c, verifier_iv) is False
    print("[OK] Key derivation and verification passed")

    payload = {"account": "admin@example.com", "password": "Password123!@#", "notes": "测试备注"}
    c_b64, iv_b64 = CryptoManager.encrypt_payload(key, payload)
    decrypted = CryptoManager.decrypt_payload(key, c_b64, iv_b64)
    assert decrypted == payload, "解密内容必须与原文一致"
    print("[OK] AES-256-GCM encryption and decryption passed")

    print("\n=== 2. Test PasswordGenerator ===")
    pwd = PasswordGenerator.generate(length=20, use_symbols=True)
    assert len(pwd) == 20
    score, label, color = PasswordGenerator.evaluate_strength(pwd)
    print(f"Generated password: {pwd}, strength: {label} ({score})")
    assert score >= 70, "高质量密码得分应大于等于 70"
    print("[OK] Password generator and evaluation passed")

    print("\n=== 3. Test Database SQLite ===")
    tmp_dir = tempfile.mkdtemp()
    test_db_path = os.path.join(tmp_dir, "test_vault.db")
    db = Database(test_db_path)
    
    assert db.is_vault_initialized() is False
    db.initialize_vault(salt, verifier_c, verifier_iv)
    assert db.is_vault_initialized() is True
    print("[OK] Database initialization passed")

    # 分类测试
    cats = db.get_categories()
    initial_cat_count = len(cats)
    assert initial_cat_count > 0, "应有初始默认分类"
    
    new_cat_id = db.add_category("证券交易")
    cats_after_add = db.get_categories()
    assert len(cats_after_add) == initial_cat_count + 1
    
    db.update_category(new_cat_id, "理财证券")
    cats_after_update = db.get_categories()
    assert any(c["name"] == "理财证券" for c in cats_after_update)
    print("[OK] Custom category add and rename passed")

    # 新建分类应追加在末尾（而不是并列在 sort_order=99）
    tail_id = db.add_category("末尾分类")
    assert db.get_categories()[-1]["id"] == tail_id, "新建分类未排在末尾"

    # 上移 / 下移 / 边界保护
    assert db.move_category(tail_id, -1) is True, "末位分类应能上移"
    order_after = [c["id"] for c in db.get_categories()]
    assert order_after.index(tail_id) == len(order_after) - 2, "上移后位置不正确"
    assert db.move_category(order_after[0], -1) is False, "顶端分类不应继续上移"
    assert db.move_category(order_after[-1], 1) is False, "底端分类不应继续下移"
    assert db.move_category("not-exist-id", -1) is False, "不存在的分类应返回 False"

    # 全量重排：只给一个 id 时其余分类保持相对顺序
    db.reorder_categories([order_after[-1]])
    assert db.get_categories()[0]["id"] == order_after[-1], "重排后首位不正确"
    db.delete_category(tail_id)
    print("[OK] Category reorder (move up/down + boundary) passed")

    # 密码条目测试
    item_id = db.add_item(
        title="招商银行",
        category_id=new_cat_id,
        url="https://cmbchina.com",
        encrypted_payload=c_b64,
        iv=iv_b64,
        is_favorite=True
    )
    items = db.list_items()
    assert len(items) == 1
    assert items[0]["title"] == "招商银行"
    assert items[0]["category_name"] == "理财证券"
    assert items[0]["is_favorite"] == 1
    print("[OK] Item add and category relation passed")

    # 删除分类测试 (条目安全归入未分类)
    db.delete_category(new_cat_id)
    items_after_del = db.list_items()
    assert len(items_after_del) == 1
    assert items_after_del[0]["category_id"] is None
    print("[OK] Safe category delete (items preserved) passed")

    shutil.rmtree(tmp_dir, ignore_errors=True)

    print("\n=== 4. 密码体检与备份还原 ===")
    from src.audit import audit_vault, ISSUE_WEAK, ISSUE_REUSED
    from src.database import validate_vault_file

    tmp_dir2 = tempfile.mkdtemp()
    audit_db = Database(os.path.join(tmp_dir2, "audit.db"))
    key2 = CryptoManager.derive_key("AnotherMaster2026", salt)
    vc2, vi2 = CryptoManager.create_verifier(key2)
    audit_db.initialize_vault(salt, vc2, vi2)

    samples = [("站点A", "123456"), ("站点B", "123456"), ("站点C", "Xk9#mQ2vLp7wQz8")]
    for title, plain in samples:
        c, iv = CryptoManager.encrypt_payload(key2, {"account": "u", "password": plain, "notes": ""})
        audit_db.add_item(title=title, category_id=None, url="", encrypted_payload=c, iv=iv)

    report = audit_vault(audit_db, key2)
    assert report["total"] == 3, report["total"]
    assert report["reused"] == 2, f"重复密码统计错误: {report['reused']}"
    assert report["weak"] >= 1, "弱密码未被识别"
    weak_item = [p for p in report["problems"] if ISSUE_WEAK in p["issues"]]
    assert weak_item and ISSUE_REUSED in weak_item[0]["issues"], "同一条目应同时命中弱密码与重复使用"
    assert all("password" not in p for p in report["problems"]), "体检结果中不应携带明文密码"
    print("[OK] Weak / reused password audit passed")

    backup_path = os.path.join(tmp_dir2, "vault_backup.db")
    audit_db.export_backup(backup_path)
    ok, message = validate_vault_file(backup_path)
    assert ok, f"导出的备份应通过校验: {message}"

    junk_path = os.path.join(tmp_dir2, "junk.db")
    with open(junk_path, "wb") as fh:
        fh.write(b"this is definitely not a sqlite database")
    assert validate_vault_file(junk_path)[0] is False, "非数据库文件不应通过校验"
    print("[OK] Backup export and validation passed")

    target_db = Database(os.path.join(tmp_dir2, "target.db"))
    safety_copy = target_db.restore_from(backup_path)
    assert os.path.exists(safety_copy), "还原前应留下当前库的安全副本"
    assert len(target_db.list_items()) == 3, "还原后条目数不一致"
    print("[OK] Restore from backup passed")

    shutil.rmtree(tmp_dir2, ignore_errors=True)

    print("\n=== 5. 条目检索匹配（含密文字段）===")
    from src.search import matches_search

    row = {"title": "招商银行", "url": "https://cmbchina.com", "category_name": "金融支付"}
    assert matches_search(row, "admin@cmb.cn", "招商") is True                 # 标题命中
    assert matches_search(row, "admin@cmb.cn", "CMBCHINA") is True             # 网址 + 忽略大小写
    assert matches_search(row, "admin@cmb.cn", "ADMIN@CMB.CN") is True         # 账号命中（密文解密后匹配）
    assert matches_search(row, "admin@cmb.cn", "金融") is True                 # 分类名命中
    assert matches_search(row, "admin@cmb.cn", "  ") is True                   # 空白关键词视为不过滤
    assert matches_search(row, "admin@cmb.cn", "余额宝") is False
    print("[OK] Search matching (title / url / account / category) passed")

    print("\n[ALL TESTS PASSED SUCCESSFULLY!]")

if __name__ == "__main__":
    run_tests()
