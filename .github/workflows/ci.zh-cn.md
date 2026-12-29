# 构建与发布工作流

> **[📖 English](ci.md)**
> **[📖 简体中文(大陆)](ci.zh-cn.md)**
> **[📖 繁體中文(台灣)](ci.zh-tw.md)**

## 📋 概述

CI/CD 流水线完全由 **commit 信息中的方括号标签** 驱动。推送到 `main` 分支时，只需在 commit message 中包含对应标签，GitHub Actions 会自动完成后续工作。

## 🔑 关键词

| Commit 信息中的关键词 | 构建（8 平台） | 测试 | Cargo.lock | GitHub Release | Scoop | Homebrew | AUR | npm | PyPI | crates.io | 基准测试 (Benchmark) |
|----------------------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `[build-artifact]` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `[build-release]` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `[build-publish]` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `[publish-from-release]` | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `[aur-publish]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `[npm-publish]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| `[pypi-publish]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| `[crates-publish]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| `[run-benchmark]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |

> **触发格式：** 只有完整的方括号标签（如 `[build-release]`）才会触发 CI。裸关键词、圆括号关键词和相近标签均不生效；组合任务请分别使用标签，例如 `[build-publish] [pypi-publish]`。

> **说明:** `[publish-from-release]` 从已有的 GitHub Release 发布到 Scoop、Homebrew、AUR 和 npm，不会重新构建。`[aur-publish]` 只更新 AUR；`[npm-publish]` 只发布到 npmjs 和 GitHub Packages。`[build-publish]` 会执行构建、Release、Scoop、Homebrew、AUR 和 npm 的完整流水线。

> **说明：** 构建类标签的 push 还会用 `cargo metadata --locked` 校验 `Cargo.lock`。若锁文件过期，`Verify Cargo.lock` 任务会刷新它并创建或更新 `ci/refresh-cargo-lock` PR，绝不会直接 push 到 `main`；Pull Request 只做校验，绝不写回。
> **漂移闭环：** 因此锁文件过期的完整流程是：CI 变红 + 自动刷新 PR → 合并 PR → 下次发布全绿。

> **说明:** Pull Request 会读取最新 head commit。只有 `[build-artifact]`、`[build-release]` 与 `[build-publish]` 会触发构建和测试；PR 永远不会创建 Release、发布包或运行基准测试。

> **发布前检查：** 修改 Rust 包版本或依赖后，请从包含 `winload` 仓库的目录运行以下命令，以更新并验证 `Cargo.lock`。

```bash
cd winload/rust

cargo metadata --format-version 1 > /dev/null
cargo check --locked --no-default-features
python ../scripts/update_readme_tree.py --dry-run
python ../scripts/update_readme_tree.py

cd ..
git status
git diff HEAD --stat
git diff HEAD -- rust/Cargo.lock
```

> **说明：** 请先检查锁文件差异，确认无误后再将 `rust/Cargo.lock` 与其他的变更一起暂存、提交并推送。若跳过此步骤，CI 会创建刷新 PR，而不是直接提交到 `main`。

> **CI 行为：** README 源码目录树过期只会产生警告，不会阻断构建或发布任务；生成器校验错误和意外修改文件仍会使 CI 失败。

## 🚀 用法示例

```bash
# ============================================================
# 单个标签
# ============================================================

# 构建并测试，验证所有平台的编译
git commit --allow-empty -m "ci: test cross-compile [build-artifact]"

# 仅运行基准测试
git commit --allow-empty -m "test: verify performance [run-benchmark]"

# 构建 + 测试 + 创建 GitHub Release（不发布到包管理器）
git commit -m "release: v0.2.0 [build-release]"

# 从已有的最新 GitHub Release 发布到 Scoop/Homebrew/AUR/npm（不重新构建）
git commit --allow-empty -m "ci: publish existing release [publish-from-release]"

# 仅从已有的最新 GitHub Release 发布到 AUR（不重新构建）
git commit --allow-empty -m "ci: update aur [aur-publish]"

# 仅从当前版本对应的已有 Release 发布到 npmjs 和 GitHub Packages
git commit --allow-empty -m "ci: publish existing release [npm-publish]"

# 仅发布到 crates.io（不构建，不发布 Release）
git commit --allow-empty -m "release: v0.2.0 [crates-publish]"

# 仅发布到 PyPI（不构建，不发布 Release）
git commit --allow-empty -m "release: v0.2.0 [pypi-publish]"

# 完整流水线：构建 + 测试 + Release + 发布到 Scoop/Homebrew/AUR/npm
git commit -m "release: v0.2.0 [build-publish]"

# ============================================================
# 两个标签组合
# ============================================================

# 构建 + Release + Scoop/Homebrew/AUR/npm + crates.io
git commit --allow-empty -m "release: v0.2.0 [build-publish] [crates-publish]"

# PyPI + crates.io（不构建，不发布 Release）
git commit --allow-empty -m "release: v0.2.0 [pypi-publish] [crates-publish]"

# 构建 + Release + Scoop/Homebrew/AUR/npm + PyPI
git commit --allow-empty -m "release: v0.2.0 [build-publish] [pypi-publish]"

# ============================================================
# 三个标签组合
# ============================================================

# 完整流水线：构建 + Release + Scoop/Homebrew/AUR/npm + PyPI + crates.io
git commit --allow-empty -m "release: v0.2.0 [build-publish] [pypi-publish] [crates-publish]"

# ============================================================
# 常规 commit（不需要构建和发布）
# ============================================================

# 仅更新文档
git commit -m "docs: update README"

# 修复 bug
git commit -m "fix: resolve network interface detection issue"

# 添加新功能
git commit -m "feat: add dark mode support"
```

## 🏗️ 构建目标 (Rust)

CI 通过 `RUST_VERSION` 将测试、锁文件校验、构建和 crates.io 发布所用的 Rust 固定为 `1.99.1`。
四个 Windows 构建均检查是否导入 `vertdll.dll`。两个 x64 版本还必须运行 `--version`、正常退出并输出预期版本号。x64 运行器只对 ARM64 产物做静态检查。

| 平台 | 架构 | Target | 说明 |
|------|:---:|--------|------|
| Windows | x64 (MSVC, npcap) | `x86_64-pc-windows-msvc` | 带 Npcap 抓包支持，原生 MSVC 编译，Windows 10+ |
| Windows | x64 (MSVC, no-npcap) | `x86_64-pc-windows-msvc` | 无 Npcap 独立二进制 (`--no-default-features`)，MSVC，Windows 10+ |
| Windows | ARM64 (MSVC, npcap) | `aarch64-pc-windows-msvc` | 带 Npcap 抓包，MSVC 交叉编译，Windows 10+（骁龙 X / Surface Pro X） |
| Windows | ARM64 (MSVC, no-npcap) | `aarch64-pc-windows-msvc` | 无 Npcap 独立二进制 (`--no-default-features`)，MSVC，Windows 10+ |
| Linux | x64 | `x86_64-unknown-linux-musl` | 在 Ubuntu runner 上用 musl 静态链接编译，主要用于所有 x64 Linux 发行版（大部分云服务器） |
| Linux | ARM64 | `aarch64-unknown-linux-gnu` | 在 ubuntu-22.04 上用 gcc-aarch64 交叉编译，主要用于 ARM64 服务器 / 单片机（树莓派等） |
| macOS | x64 | `x86_64-apple-darwin` | 在 Apple Silicon runner 上通过 Rosetta 编译，主要用于 Intel Mac（2020 年及更早的老款 Mac） |
| macOS | ARM64 | `aarch64-apple-darwin` | 在 Apple Silicon runner 上原生编译，主要用于 M 系列 Mac（2020 年末至今的所有新款 Mac） |
| Android | ARM64 | `aarch64-linux-android` | 在 Ubuntu runner 上用 NDK（API 24）交叉编译，主要用于 Termux（ARM 手机） |
| Android | x86_64 | `x86_64-linux-android` | 在 Ubuntu runner 上用 NDK（API 24）交叉编译，主要用于模拟器 / Chromebook |

> **说明：** Linux 目标（x64 和 ARM64）除了生成独立二进制文件外，还会额外生成 `.deb` 和 `.rpm` 包。

## 📦 流水线阶段 (Rust)

```
check ──┬─→ build ──┐
  │     ├─→ quality ├─→ release ──→ publish
  │     │           │             │
  │         │         │           ├─ Scoop: 从 Release 下载 Win 二进制
  │         │         │           │  生成 winload.json → 推送到 scoop-bucket
  │         │         │           │
  │         │         │           ├─ AUR: 从 Release 下载 Linux 二进制
  │         │         │           │  生成 PKGBUILD & .SRCINFO → 推送到 AUR
  │         │         │           │
  │         │         │           ├─ npm: 从 Release 下载 6 个平台二进制
  │         │         │           │  发布平台包 (os/cpu 限定)
  │         │         │           │  发布主包 (@vincentzyuapps/winload)
  │         │         │           │  同步到 GitHub Packages (npm.pkg.github.com)
  │         │         │           │
  │         │         │           └─ Gitee: 从 GitHub Release 下载附件
  │         │         │              通过 Gitee API 创建 Release
  │         │         │              上传附件到 Gitee
  │         │         │              然后更新 Gitee Scoop/Homebrew
  │         │         │
  │         │         └─ 下载构建产物
  │         │            删除旧的 release/tag
  │         │            生成 release notes
  │         │            创建 GitHub Release
  │         │
  │     └─ 编译 8 个平台目标
  │            上传构建产物
  │
  ├─→ sync-gitee-code（与 check 并行，每次 push 触发）
  │    通过 hub-mirror-action 镜像所有分支/标签到 Gitee
  │
  ├─→ lockfile（仅构建类标签触发）
  │    用 cargo metadata --locked 校验 Cargo.lock
  │    锁文件过期 → 创建/更新 ci/refresh-cargo-lock PR
  │
  ├─→ benchmark（独立运行，'[run-benchmark]' 触发）
  │    运行 benchmark/benchmark.sh
  │    提交并推送 docs/benchmark/benchmark.svg
  │
  ├─→ publish-crates-io（从 check 独立触发，'[crates-publish]'；无需多平台构建）
  │    cargo publish --locked --allow-dirty
  │
  └─→ publish-pypi（独立运行，不需要构建）
       uv build → uv publish
```

> **说明：** Release Notes 自动生成，包含下载表格（所有平台）、快速安装命令（pip/npm/cargo/scoop/AUR）以及来自 git commits 的变更日志。

> **发布渠道：** 只有 `alpha` 版本会在 GitHub 和 Gitee 标记为预发布，并使用 npm 的 `alpha` dist-tag。`beta`、`rc` 和稳定版均为普通 GitHub/Gitee Release，并使用 npm 的 `latest` dist-tag。

```mermaid
flowchart TB
    subgraph check["check"]
        C1[解析 commit 信息]
        C2[从 Cargo.toml 提取版本号]
    end
    
    subgraph syncCode["sync-gitee-code"]
        SC1[镜像到 Gitee]
    end
    
    subgraph build["build"]
        B1[编译 8 个平台]
        B2[上传构建产物]
    end

    subgraph quality["quality"]
        T1[运行 Python、README 与 Rust 测试]
    end

    subgraph lockfile["lockfile"]
        L1[校验 Cargo.lock]
        L2[创建/更新刷新 PR]
    end
    
    subgraph release["release"]
        R1[下载构建产物]
        R2[删除旧 release/tag]
        R3[生成 release notes]
        R4[创建 GitHub Release]
    end

    subgraph scoop["publish-scoop"]
        S1[下载 Win 二进制]
        S2[生成 winload.json]
        S3[推送到 scoop-bucket]
    end

    subgraph giteePackage["publish-scoop/homebrew-gitee"]
        G1[生成 Gitee manifest/formula]
        G2[推送到 Gitee bucket/tap]
    end
    
    subgraph aur["publish-aur-bin"]
        A1[下载 Linux 二进制]
        A2[生成 PKGBUILD & .SRCINFO]
        A3[推送到 AUR]
    end
    
    subgraph npm["publish-npm"]
        N1[下载 6 个平台二进制]
        N2[发布平台包]
        N3[发布主包]
        N4[同步到 GitHub Packages]
    end
    
    subgraph syncRelease["sync-gitee-release"]
        SR1[下载 GitHub Release]
        SR2[创建 Gitee Release]
        SR3[上传附件]
    end
    
    subgraph benchmark["benchmark"]
        BM1[运行 benchmark.sh]
        BM2[提交并推送 SVG]
    end
    
    subgraph crates["publish-crates-io"]
        CR1[cargo publish --locked --allow-dirty]
    end
    
    subgraph pypi["publish-pypi"]
        PY1[uv build]
        PY2[uv publish]
    end

    C1 --> C2
    C1 -."每次 push".-> SC1
    C2 --"构建类标签"--> B1
    C2 --"构建类标签"--> T1
    C2 --"构建类标签"--> L1
    L1 -.-> L2
    C2 --"[run-benchmark]"--> BM1
    C2 --> PY1
    BM1 --> BM2
    PY1 --> PY2
    B1 --> B2
    B2 --> R1
    T1 --> R1
    C2 --"[crates-publish]"--> CR1
    R1 --> R2 --> R3 --> R4
    R4 --> S1
    S1 --> S2 --> S3
    R4 --"[build-publish]"--> A1
    C2 --"[aur-publish] / [publish-from-release]：使用已有 GitHub Release"--> A1
    A1 --> A2 --> A3
    R4 --> N1
    C2 --"[npm-publish] / [publish-from-release]：使用已有 GitHub Release"--> N1
    N1 --> N2 --> N3 --> N4
    R4 --> SR1
    SR1 --> SR2 --> SR3
    SR3 --"[build-publish]"--> G1
    C2 --"[publish-from-release]：使用已有 Gitee Release"--> G1
    G1 --> G2
```

## 🍨 Scoop 发布 (Rust)

`[build-publish]` 和 `[publish-from-release]` 都会触发 [scoop-bucket](https://github.com/VincentZyuApps/scoop-bucket) 仓库的更新：

1. 从最新的 GitHub Release 下载 Windows x64 和 ARM64 二进制文件
2. 计算 SHA256 哈希值
3. 生成 `winload.json` 清单文件（包含 `64bit` 和 `arm64` 两种架构）
4. 推送到 `VincentZyuApps/scoop-bucket` 仓库

## 🐧 AUR 发布 (Rust)

`[build-publish]` 会在构建并创建新的 GitHub Release 后更新 AUR 包 [winload-rust-bin](https://aur.archlinux.org/packages/winload-rust-bin)。`[publish-from-release]` 和 `[aur-publish]` 都可以从已有的 GitHub Release 更新 AUR 且不会重新构建；`[aur-publish]` 是仅发布 AUR 的触发词。

1. 从最新的 GitHub Release 下载 Linux x64 和 ARM64 二进制文件
2. 计算 SHA256 哈希值
3. 生成 `PKGBUILD` 和 `.SRCINFO`
4. 通过 SSH 推送到 AUR
5. AUR 克隆和推送失败时最多按递增间隔重试 5 次；持续失败会保留原始 Git/SSH 错误并使任务失败

### 前置条件

需要在仓库的 **Settings → Secrets → Actions** 中设置 `AUR_SSH_KEY` 密钥，值为 AUR 用户的 SSH 私钥。

## 📦 npm 发布 (Rust)

`[build-publish]`、`[publish-from-release]` 和 `[npm-publish]` 都会触发将 Rust 预编译二进制发布到 npmjs 和 GitHub Packages：

1. 从最新的 GitHub Release 下载 6 个平台的二进制文件（Win/Linux/macOS × x64/ARM64）
2. 发布 6 个平台专属包，每个包带有 `os`/`cpu` 字段（npm 自动选择匹配的包）
3. 发布主包 `@vincentzyuapps/winload`，通过 `optionalDependencies` 引用各平台包
4. `alpha` 版本使用 npm 的 `alpha` dist-tag；`beta`、`rc` 和稳定版使用 `latest`
5. 将非 scoped 兼容入口 `winload-rust-bin` 发布到 npmjs；仅将 scoped 包同步到 [GitHub Packages](https://github.com/features/packages)（`npm.pkg.github.com`）

> 采用 [esbuild](https://github.com/evanw/esbuild) / [Biome](https://github.com/biomejs/biome) 模式：每个平台一个独立包，`optionalDependencies` 确保只下载匹配当前平台的二进制。

### 一次性配置：npm Trusted Publishing（OIDC）

**此工作流不再要求 `NPM_TOKEN`。** GitHub 托管的发布任务使用 Node.js 24 和 `id-token: write` 接入 [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/)。npm 优先走 OIDC；无法取得 OIDC 发布凭据时，才使用已配置的 `NPM_TOKEN` 兜底。

1. 使用能管理这些包且已启用账号级 2FA 的 npmjs 账号。若通过网页配置，打开每个包的 **Settings → Trusted Publisher**，选择 **GitHub Actions**，并保存相同的配置：

   | npmjs 字段 | 值 |
   |------------|----|
   | Organization or user | `VincentZyuApps`（GitHub 仓库所有者，不是 npm scope 或账号名） |
   | Repository | `winload` |
   | Workflow filename | `ci.yml`（只填文件名，包含扩展名） |
   | Environment | 留空；发布任务未使用 GitHub Environment |
   | Allowed actions | 开启 **`npm publish`** 直接发布；只允许 staging 不够。无需开启 `npm dist-tag`。 |

2. 对这 **8 个 npmjs 包**分别配置。也可以用支持 `npm trust` 的新版 npm 11，在没有旧 `.npmrc` 干扰的目录运行以下 PowerShell 脚本，无需逐页操作。请用网页登录并按提示完成 2FA；CI 兜底令牌不能管理 Trusted Publisher。历史上的六个非 scoped `winload-rust-bin-*` 平台包不在此工作流的发布范围内。

   ```powershell
   npm login --registry https://registry.npmjs.org --auth-type=web
   $packages = @(
       '@vincentzyuapps/winload',
       '@vincentzyuapps/winload-win32-x64',
       '@vincentzyuapps/winload-win32-arm64',
       '@vincentzyuapps/winload-linux-x64',
       '@vincentzyuapps/winload-linux-arm64',
       '@vincentzyuapps/winload-darwin-x64',
       '@vincentzyuapps/winload-darwin-arm64',
       'winload-rust-bin'
   )
   foreach ($package in $packages) {
       npm trust github $package --repo VincentZyuApps/winload --file ci.yml --allow-publish --yes
       if ($LASTEXITCODE -ne 0) { throw "npm trust failed: $package" }
       Start-Sleep -Seconds 2
   }
   npm trust list '@vincentzyuapps/winload'
   ```

3. 新工作流进入 `main` 后，推送带 `[npm-publish]` 的提交，从 `rust/Cargo.toml` 当前版本对应的已有 GitHub Release（例如 `v0.2.3`）补发。不重新构建或打 tag。不要重跑迁移前的旧运行：它仍用旧工作流快照。

4. `NPM_TOKEN` 仅作临时兜底。确认 OIDC 发布成功后，可以在 **Settings → Secrets and variables → Actions** 删除它，实现无静态令牌发布。npm 计划在 2027 年 1 月撤销允许免 2FA 直接发布的令牌。

> **注意：** GitHub Packages 是独立的注册表，仍使用内置的 `GITHUB_TOKEN`，不需要设置 npmjs Trusted Publisher。

## 🐍 PyPI 发布 (Python)

`[pypi-publish]` 关键词会触发将 Python 包发布到 PyPI：

1. 通过 [astral-sh/setup-uv](https://github.com/astral-sh/setup-uv) 安装 `uv`
2. 在 `python/` 目录下使用 `uv build` 构建包
3. 使用 `uv publish` 发布到 PyPI

### 前置条件

需要在仓库的 **Settings → Secrets → Actions** 中设置 `PYPI_TOKEN` 密钥，值为一个拥有 "Entire account" 权限的 PyPI API Token。

## 📦 crates.io 发布 (Rust)

`[crates-publish]` 关键词会触发将 Rust 包发布到 [crates.io](https://crates.io/crates/winload)：

1. 安装 `RUST_VERSION` 指定的 Rust 工具链
2. 运行 `cargo publish --locked --allow-dirty` 发布到 crates.io
3. 用户可以通过 `cargo install winload` 安装

### 前置条件

需要在仓库的 **Settings → Secrets → Actions** 中设置 `CARGO_REGISTRY_TOKEN` 密钥，值为 crates.io API Token。

> **注意：** 此任务由 `[crates-publish]` 从 `check` 独立触发，不会等待多平台构建或二进制 Release 任务。

## 🔄 Gitee 同步

自动将代码和 Release 镜像到 [Gitee](https://gitee.com/vincent-zyu/winload)（国内 GitHub 替代）。

### sync-gitee-code — 代码镜像

**每次 push 时运行**（与 `check` job 并行）：
- 使用 [Yikun/hub-mirror-action](https://github.com/Yikun/hub-mirror-action) 镜像所有分支、标签和提交
- 自动触发，无需关键词

### sync-gitee-release — Release 镜像

**在 `release` job 成功后运行**（与 GitHub 侧包发布并行）：
1. 下载 GitHub Release 的所有附件
2. 通过 API 在 Gitee 上创建对应的 Release
3. 上传所有二进制附件到 Gitee Release

当 `[build-publish]` 创建全新的 Release 时，Gitee Scoop 和 Gitee Homebrew 会等待此镜像任务成功后，再把 manifest/formula 指向 Gitee 附件。`[publish-from-release]` 会继续直接使用已有的 Gitee Release，不强制先运行此镜像任务。

### 前置条件

| 密钥 | 获取方式 | 用途 |
|------|----------|------|
| `GITEE_PRIVATE_KEY` | SSH 密钥对（参见 [配置指南](../../docs/dev/commit和release从github同步到gitee捏.md)） | 通过 hub-mirror-action 推送代码 |
| `GITEE_TOKEN` | [Gitee 个人访问令牌](https://gitee.com/profile/personal_access_tokens) | 通过 API 创建 Release 和上传附件 |

> **注意：** 详细配置步骤请参见 [commit和release从github同步到gitee捏.md](../../docs/dev/commit和release从github同步到gitee捏.md)。

## 📌 版本号

版本号自动从 `rust/Cargo.toml` (Rust) 或 `python/pyproject.toml` (Python) 中提取，用于：
- Release 标签名（如 `v0.1.5`）
- 产物文件名（如 `winload-windows-x86_64-msvc-npcap-v0.1.5.exe`）
- Scoop/AUR/npm/PyPI/crates.io 清单文件中的版本字段

> **注意：** npm 包的版本号同样来自 `rust/Cargo.toml`。CI 中 `publish-npm` 任务会在发布前将版本号动态注入 `package.json` —— 仓库中的 `0.0.0` 占位符不会被发布。

## ⚙️ 前置条件汇总

| 密钥 | 获取方式 | 用途 |
|------|----------|------|
| `SCOOP_BUCKET_TOKEN` | GitHub PAT（需 `repo` 权限） | 推送到 Scoop bucket |
| `AUR_SSH_KEY` | AUR 用户 SSH 私钥 | 推送到 AUR |
| `PYPI_TOKEN` | PyPI API Token（Scope: "Entire account"） | 推送到 PyPI |
| `CARGO_REGISTRY_TOKEN` | crates.io API Token | 发布到 crates.io |
| `GITEE_PRIVATE_KEY` | Gitee SSH 私钥 | 镜像代码到 Gitee |
| `GITEE_TOKEN` | Gitee 个人访问令牌 | 创建 Gitee releases |
| `BOT_PR_TOKEN` | 细粒度 PAT，需 `contents: write` 与 `pull-requests: write`（可选） | 创建 Cargo.lock 刷新 PR |

> **说明：** `Verify Cargo.lock` 任务优先使用 `secrets.BOT_PR_TOKEN`，未配置时回退到默认 `GITHUB_TOKEN`。回退方式需要先在仓库 Actions 设置中启用 **Allow GitHub Actions to create and approve pull requests**；用 `GITHUB_TOKEN` 创建的 PR 不会触发 `pull_request` 工作流。
