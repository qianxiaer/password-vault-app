//! 密码生成器与强度评估：口径与旧版 src/generator.py 一致。

use rand::seq::SliceRandom;
use rand::Rng;
use serde::Serialize;

const AMBIGUOUS: &str = "Il1O0o";

#[derive(Debug, Clone, Copy)]
pub struct GeneratorOptions {
    pub length: usize,
    pub use_upper: bool,
    pub use_lower: bool,
    pub use_digits: bool,
    pub use_symbols: bool,
    pub exclude_ambiguous: bool,
}

impl Default for GeneratorOptions {
    fn default() -> Self {
        Self {
            length: 16,
            use_upper: true,
            use_lower: true,
            use_digits: true,
            use_symbols: false,
            exclude_ambiguous: false,
        }
    }
}

pub fn generate(opts: GeneratorOptions) -> String {
    let length = opts.length.clamp(6, 64);
    let filter = |s: &str| -> Vec<char> {
        s.chars()
            .filter(|c| !opts.exclude_ambiguous || !AMBIGUOUS.contains(*c))
            .collect()
    };
    let upper = filter("ABCDEFGHIJKLMNOPQRSTUVWXYZ");
    let lower = filter("abcdefghijklmnopqrstuvwxyz");
    let digits = filter("0123456789");
    let symbols: Vec<char> = "@#_".chars().collect();

    let mut pool: Vec<char> = Vec::new();
    let mut guaranteed: Vec<char> = Vec::new();
    let mut rng = rand::rngs::OsRng;
    for (enabled, set) in [
        (opts.use_upper, &upper),
        (opts.use_lower, &lower),
        (opts.use_digits, &digits),
        (opts.use_symbols, &symbols),
    ] {
        if enabled && !set.is_empty() {
            pool.extend(set.iter());
            guaranteed.push(set[rng.gen_range(0..set.len())]);
        }
    }
    if pool.is_empty() {
        pool = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            .chars()
            .collect();
    }
    let mut chars = guaranteed;
    while chars.len() < length {
        chars.push(pool[rng.gen_range(0..pool.len())]);
    }
    chars.shuffle(&mut rng);
    chars.into_iter().take(length).collect()
}

#[derive(Debug, Clone, Serialize)]
pub struct Strength {
    pub score: i64,
    pub label: String,
    pub color: String,
}

/// 与旧版 evaluate_strength 相同评分口径。
pub fn evaluate_strength(password: &str) -> Strength {
    if password.is_empty() {
        return Strength {
            score: 0,
            label: "空".into(),
            color: "#94a3b8".into(),
        };
    }
    let length = password.chars().count();
    let mut score: i64 = 0;
    if length >= 8 {
        score += 20;
    }
    if length >= 12 {
        score += 20;
    }
    if length >= 16 {
        score += 15;
    }
    let types = [
        password.chars().any(|c| c.is_lowercase()),
        password.chars().any(|c| c.is_uppercase()),
        password.chars().any(|c| c.is_ascii_digit()),
        password.chars().any(|c| c.is_ascii_punctuation()),
    ]
    .iter()
    .filter(|b| **b)
    .count() as i64;
    score += types * 10;

    let unique: std::collections::HashSet<char> = password.chars().collect();
    if (unique.len() as f64) < length as f64 * 0.5 {
        score = (score - 20).max(10);
    }
    let score = score.clamp(0, 100);
    let (label, color) = if score < 40 {
        ("较弱", "#ef4444")
    } else if score < 65 {
        ("良好", "#f59e0b")
    } else if score < 85 {
        ("强", "#10b981")
    } else {
        ("极强", "#059669")
    };
    Strength {
        score,
        label: label.into(),
        color: color.into(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generate_respects_options() {
        let pw = generate(GeneratorOptions {
            length: 20,
            use_symbols: true,
            exclude_ambiguous: true,
            ..Default::default()
        });
        assert_eq!(pw.chars().count(), 20);
        assert!(!pw.chars().any(|c| AMBIGUOUS.contains(c)));
        assert!(pw.chars().any(|c| c.is_uppercase()));
        assert!(pw.chars().any(|c| c.is_lowercase()));
        assert!(pw.chars().any(|c| c.is_ascii_digit()));
        assert!(pw.chars().any(|c| "@#_".contains(c)));
    }

    #[test]
    fn strength_labels() {
        assert_eq!(evaluate_strength("").label, "空");
        assert!(evaluate_strength("abc").score < 40);
        assert!(evaluate_strength("Tr7$kQ9!mZ2#xW8p").score >= 85);
    }
}
