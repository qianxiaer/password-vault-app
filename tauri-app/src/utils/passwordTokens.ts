export type PasswordCharKind = "letter" | "digit" | "symbol";

export interface PasswordToken {
  char: string;
  kind: PasswordCharKind;
}

/**
 * 将密码拆分为字符级 token，便于对字母 / 数字 / 符号分别着色，
 * 降低 0/O、1/l/I 等视觉混淆风险。
 */
export function tokenizePassword(password: string): PasswordToken[] {
  return Array.from(password).map((char) => {
    if (char >= "0" && char <= "9") {
      return { char, kind: "digit" };
    }
    if ((char >= "a" && char <= "z") || (char >= "A" && char <= "Z")) {
      return { char, kind: "letter" };
    }
    return { char, kind: "symbol" };
  });
}
