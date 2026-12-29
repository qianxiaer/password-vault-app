//! 密码库体检与检索匹配：口径与旧版 src/audit.py、src/search.py 一致。
//! 体检结果不包含明文密码。

use crate::crypto::{decrypt_payload, MasterKey};
use crate::db::{Database, ItemRow};
use crate::generator::evaluate_strength;
use serde::Serialize;
use std::collections::HashMap;

pub const WEAK_SCORE_THRESHOLD: i64 = 40;

#[derive(Debug, Clone, Serialize)]
pub struct AuditProblem {
    pub id: String,
    pub title: String,
    pub category_name: Option<String>,
    pub score: i64,
    pub label: String,
    pub issues: Vec<String>,
    pub reuse_count: Option<usize>,
}

#[derive(Debug, Clone, Serialize)]
pub struct AuditReport {
    pub total: usize,
    pub problems: Vec<AuditProblem>,
    pub weak: usize,
    pub reused: usize,
    pub empty: usize,
}

pub fn audit_vault(db: &Database, key: &MasterKey) -> Result<AuditReport, String> {
    let items = db.list_items(None, false)?;
    let mut usage: HashMap<String, Vec<String>> = HashMap::new();
    let mut records: Vec<(AuditProblem, String)> = Vec::new();

    for item in &items {
        let payload = decrypt_payload(key, &item.encrypted_payload, &item.iv)
            .unwrap_or_default();
        if !payload.password.is_empty() {
            usage
                .entry(payload.password.clone())
                .or_default()
                .push(item.id.clone());
        }
        let strength = evaluate_strength(&payload.password);
        records.push((
            AuditProblem {
                id: item.id.clone(),
                title: if item.title.is_empty() {
                    "未命名".into()
                } else {
                    item.title.clone()
                },
                category_name: item.category_name.clone(),
                score: strength.score,
                label: strength.label,
                issues: Vec::new(),
                reuse_count: None,
            },
            payload.password,
        ));
    }

    for (record, password) in &mut records {
        if password.is_empty() {
            record.issues.push("empty".into());
        } else if record.score < WEAK_SCORE_THRESHOLD {
            record.issues.push("weak".into());
        }
        if !password.is_empty() {
            if let Some(ids) = usage.get(password.as_str()) {
                if ids.len() > 1 {
                    record.issues.push("reused".into());
                    record.reuse_count = Some(ids.len());
                }
            }
        }
    }

    let mut problems: Vec<AuditProblem> = records
        .into_iter()
        .map(|(r, _)| r)
        .filter(|r| !r.issues.is_empty())
        .collect();
    problems.sort_by(|a, b| {
        b.issues
            .len()
            .cmp(&a.issues.len())
            .then(a.score.cmp(&b.score))
    });

    let count = |kind: &str| {
        problems
            .iter()
            .filter(|p| p.issues.iter().any(|i| i == kind))
            .count()
    };
    Ok(AuditReport {
        total: items.len(),
        weak: count("weak"),
        reused: count("reused"),
        empty: count("empty"),
        problems,
    })
}

/// 标题/网址/账号/分类名忽略大小写匹配；密码与备注不参与（与旧版一致）。
pub fn matches_search(item: &ItemRow, account: &str, keyword: &str) -> bool {
    let kw = keyword.trim().to_lowercase();
    if kw.is_empty() {
        return true;
    }
    [
        item.title.as_str(),
        item.url.as_str(),
        account,
        item.category_name.as_deref().unwrap_or(""),
    ]
    .iter()
    .any(|f| f.to_lowercase().contains(&kw))
}
