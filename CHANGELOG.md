# 更新日志

## v1.0.1

- 修复 Release Workflow 中 checkout 与版本校验的执行顺序，确保推送版本 Tag 直接触发云端四件套构建与发布
- 同步版本号至 v1.0.1

## v1.0.0

- 重构为 Rust + Tauri 2（tauri-app/），功能与旧 PyQt6 版对齐
- 数据完全兼容：同表同加密，直接打开旧 vault.db 与旧备份，无需迁移
- 新增检查更新与一键重启更新（GitHub Releases 公开仓匿名拉取 latest.json，无需令牌；便携版热替换、安装版静默安装）
- 占位图标由脚本生成，保证可打包
