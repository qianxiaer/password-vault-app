# Password Vault - 本地加密密码管理软件

本地优先的桌面密码管理客户端。**v1.0.0 起重构为 Rust + Tauri 2**（`tauri-app/`），
旧 PyQt6 版代码保留在仓库根目录（`main.py`、`src/`）作参照，后续清理时删除。

## 数据兼容（重要）

新版与旧版**同表同加密**，直接打开旧数据库，无需迁移、不丢数据：

- 数据库位置不变：`Documents/PasswordVault/vault.db`（程序旁 `data/vault.db` 的旧路径复制逻辑保留）
- 表结构不变：`vault_meta` / `vault_categories` / `vault_items`
- 加密不变：PBKDF2-HMAC-SHA256（120,000 次）派生密钥 + AES-256-GCM，
  校验密文与条目 payload（JSON：account/password/notes）格式一致
- 旧版导出的 `.db` 备份新版可还原，反之亦然

兼容性由自动化测试覆盖：测试夹具库由旧 PyQt6 代码真实生成，
新版核心库测试验证可解锁并读出条目（`tauri-app/crates/vault-core/tests/legacy_compat.rs`）。

## 功能（与旧版对齐）

- 条目增删改、星标收藏、分类管理（新增/重命名/删除/排序，删分类条目移至未分类）
- 搜索标题/网址/账号/分类名（密码与备注不参与匹配）
- 强密码生成器（长度 6~48、字符集、排除易混淆字符，记住上次配置）+ 强度评估
- 安全检查：弱密码 / 重复使用 / 密码为空，侧边栏计数，点击跳转
- 剪贴板守卫：复制后 45 秒自动清空（仅当内容未被改动），锁定/退出立即清空
- 5 分钟无操作自动锁定（编辑弹窗打开期间顺延），`Ctrl+L` 手动锁定
- 密码明文显示 30 秒自动收起，切窗口/切条目/锁定立即收起
- 快捷键：`Ctrl+F` 搜索、`Ctrl+N` 新建、`Ctrl+G` 生成器、`Ctrl+L` 锁定
- 备份导出（SQLite 在线备份）与还原（还原前自动另存安全副本，还原后强制重新解锁）
- 打开存储目录、打开网址、窗口尺寸记忆

## 检查更新与一键重启更新

更新源为 GitHub Releases（模式复用 lite-office 已验证方案）：
`latest.json` 清单 + `SHA256SUMS.txt` 强制校验 + 只升不降 +
PE 版本校验 + 后端下载会话制 + 同目录热替换重启。

**仓库为私有时的取舍**（二选一，代码两种都支持）：

1. **填只读令牌（保持私有）**：在 GitHub 创建 fine-grained PAT，
   仅授权本仓 `Contents: Read`，在软件「检查更新」里填入。
   令牌存系统凭据管理器（Windows 凭据管理器），不落盘明文、不进日志，
   只发往 `api.github.com`，重定向到资产域名时不再携带。
   代价：令牌过期需重新填；令牌泄露的影响限于读本仓内容。
2. **仓库改公开（匿名更新）**：无需令牌，`latest.json` 匿名可达。
   代价：源码公开（代码本身无密钥，数据库不在仓库里）。

发版 workflow（`.github/workflows/release.yml`）推送 `v*` Tag 触发：
Windows runner 构建单 exe + NSIS 安装包，精确收集产物、校验 PE 版本、
生成 `SHA256SUMS.txt` 与 `latest.json` 并发布 Release。
workflow 文件需用浏览器或本地 git 添加（连接器无 workflows 权限）。

## 开发

```bash
cd tauri-app
npm install
npm run tauri dev        # 开发运行
npm run build            # 前端构建
cargo test --manifest-path crates/vault-core/Cargo.toml   # 核心库测试
npm run tauri build      # 打包（Windows 上产出 exe + NSIS 安装包）
```

图标为脚本生成的占位图（`scripts/gen-icons.mjs`，深色底+金色挂锁）；
旧版 `assets/app.ico` / `app.png` 是二进制未随迁移进入仓库，
要换回原图标可用 `npx tauri icon assets/app.png` 重新生成。

## 安全提醒

- **主密码不可逆**：没有找回后门，忘记主密码无法解开密码库。
- 主密码请用 12 位以上独立密码；数据库抗暴力破解能力取决于主密码强度。
- 备份 `.db` 与主库一样是密文，可放移动硬盘，但没有主密码同样打不开。
