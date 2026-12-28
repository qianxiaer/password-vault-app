"""
条目检索辅助。

标题、网址、分类名是明文，可以直接交给 SQL；
但账号与密码位于 encrypt_payload 的密文里，无法用 SQL LIKE 检索，
只能在解密后于内存中匹配。本模块把这部分逻辑独立出来，便于单元测试。
"""

from typing import Any, Dict


def matches_search(item: Dict[str, Any], account: str, keyword: str) -> bool:
    """
    判断一条记录是否命中关键词。

    匹配范围：标题、网址、账号、分类名（均忽略大小写）。
    密码与备注不参与匹配——既能避免"搜到密码明文等于确认密码存在"，
    也能避免长备注导致误命中。
    """
    kw = (keyword or "").strip().lower()
    if not kw:
        return True

    fields = (
        item.get("title") or "",
        item.get("url") or "",
        account or "",
        item.get("category_name") or "",
    )
    return any(kw in str(field).lower() for field in fields)
