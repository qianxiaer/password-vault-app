"""
密码库健康检查
批量解密所有条目，识别弱密码、重复使用与空密码，为"安全检查"面板提供数据。
"""

from typing import Any, Dict, List

from src.crypto import CryptoManager
from src.generator import PasswordGenerator

ISSUE_WEAK = "weak"
ISSUE_REUSED = "reused"
ISSUE_EMPTY = "empty"

ISSUE_LABELS = {
    ISSUE_WEAK: "弱密码",
    ISSUE_REUSED: "重复使用",
    ISSUE_EMPTY: "密码为空",
}

ISSUE_COLORS = {
    ISSUE_WEAK: "#f59e0b",
    ISSUE_REUSED: "#f472b6",
    ISSUE_EMPTY: "#ef4444",
}

#: 强度评分低于该值即视为弱密码
WEAK_SCORE_THRESHOLD = 40


def audit_vault(db, master_key: bytes) -> Dict[str, Any]:
    """
    体检整个密码库。

    返回结构：
        {
          "total": 条目总数,
          "problems": [{id, title, category_name, score, label, issues: [..]}, ...],
          "weak": 弱密码条数, "reused": 重复使用条数, "empty": 空密码条数,
        }

    注意：返回结果中不包含任何明文密码，避免 UI 层再次持有敏感数据。
    """
    items = db.list_items()
    records: List[Dict[str, Any]] = []
    # 密码 -> 使用该密码的条目 id 列表（仅在内存中短暂存在）
    password_usage: Dict[str, List[str]] = {}

    for item in items:
        payload = CryptoManager.decrypt_payload(
            master_key, item.get("encrypted_payload", ""), item.get("iv", "")
        ) or {}
        password = payload.get("password", "")

        if password:
            password_usage.setdefault(password, []).append(item["id"])

        score, label, _ = PasswordGenerator.evaluate_strength(password)
        records.append({
            "id": item["id"],
            "title": item.get("title", "未命名"),
            "category_name": item.get("category_name"),
            "score": score,
            "label": label,
            "issues": [],
        })
        records[-1]["_password"] = password

    for record in records:
        password = record.pop("_password", "")
        if not password:
            record["issues"].append(ISSUE_EMPTY)
        elif record["score"] < WEAK_SCORE_THRESHOLD:
            record["issues"].append(ISSUE_WEAK)
        if password and len(password_usage.get(password, [])) > 1:
            record["issues"].append(ISSUE_REUSED)
            record["reuse_count"] = len(password_usage[password])

    problems = [r for r in records if r["issues"]]
    # 问题多的排前面，其次按强度分从低到高
    problems.sort(key=lambda r: (-len(r["issues"]), r["score"]))

    return {
        "total": len(records),
        "problems": problems,
        "weak": sum(1 for r in problems if ISSUE_WEAK in r["issues"]),
        "reused": sum(1 for r in problems if ISSUE_REUSED in r["issues"]),
        "empty": sum(1 for r in problems if ISSUE_EMPTY in r["issues"]),
    }
