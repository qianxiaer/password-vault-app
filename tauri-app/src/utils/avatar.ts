/**
 * 根据条目标题稳定映射至 8 组低饱和柔和配色索引（0..7），
 * 配合 CSS [data-tone="0..7"] 实现深浅双主题自适应的 Squircle 头像。
 */
export function getAvatarTone(title: string): string {
  const normalized = (title || "?").trim();
  let hash = 2166136261;
  for (let i = 0; i < normalized.length; i += 1) {
    hash ^= normalized.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return String(Math.abs(hash) % 8);
}

export function getAvatarInitial(title: string): string {
  const trimmed = (title || "").trim();
  if (!trimmed) return "?";
  return Array.from(trimmed)[0].toUpperCase();
}
