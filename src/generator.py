"""
密码学安全随机密码生成器与强度检测模块
"""

import string
import secrets
from typing import Dict, Any, Tuple


class PasswordGenerator:
    AMBIGUOUS_CHARS = "Il1O0o"

    @classmethod
    def generate(
        cls,
        length: int = 8,
        use_upper: bool = True,
        use_lower: bool = True,
        use_digits: bool = True,
        use_symbols: bool = False,
        exclude_ambiguous: bool = False,
    ) -> str:
        """
        使用操作系统 CSPRNG (secrets 模块) 生成高强度随机密码
        """
        length = max(6, min(64, length))
        chars_pool = ""
        guaranteed = []

        upper = string.ascii_uppercase
        lower = string.ascii_lowercase
        digits = string.digits
        symbols = "@#_"

        if exclude_ambiguous:
            upper = "".join(c for c in upper if c not in cls.AMBIGUOUS_CHARS)
            lower = "".join(c for c in lower if c not in cls.AMBIGUOUS_CHARS)
            digits = "".join(c for c in digits if c not in cls.AMBIGUOUS_CHARS)

        if use_upper and upper:
            chars_pool += upper
            guaranteed.append(secrets.choice(upper))
        if use_lower and lower:
            chars_pool += lower
            guaranteed.append(secrets.choice(lower))
        if use_digits and digits:
            chars_pool += digits
            guaranteed.append(secrets.choice(digits))
        if use_symbols and symbols:
            chars_pool += symbols
            guaranteed.append(secrets.choice(symbols))

        if not chars_pool:
            chars_pool = string.ascii_letters + string.digits

        # 填充剩余位数
        remaining_length = length - len(guaranteed)
        password_chars = guaranteed + [secrets.choice(chars_pool) for _ in range(max(0, remaining_length))]

        # 洗牌打乱顺序
        secrets.SystemRandom().shuffle(password_chars)
        return "".join(password_chars[:length])

    @staticmethod
    def evaluate_strength(password: str) -> Tuple[int, str, str]:
        """
        评估密码强度
        返回: (score, label, color_hex)
        score: 0-100
        label: 极弱 / 较弱 / 良好 / 强 / 极强
        color_hex: 对应展示颜色
        """
        if not password:
            return 0, "空", "#94a3b8"

        score = 0
        length = len(password)

        # 长度评分
        if length >= 8:
            score += 20
        if length >= 12:
            score += 20
        if length >= 16:
            score += 15

        # 字符多样性
        has_lower = any(c.islower() for c in password)
        has_upper = any(c.isupper() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_symbol = any(c in string.punctuation for c in password)

        types_count = sum([has_lower, has_upper, has_digit, has_symbol])
        score += types_count * 10

        # 重复字符与模式惩罚
        unique_chars = len(set(password))
        if unique_chars < length * 0.5:
            score = max(10, score - 20)

        score = min(100, max(0, score))

        if score < 40:
            return score, "较弱", "#ef4444"
        elif score < 65:
            return score, "良好", "#f59e0b"
        elif score < 85:
            return score, "强", "#10b981"
        else:
            return score, "极强", "#059669"
