# Build & Release Workflow

> **[📖 English](ci.md)**
> **[📖 简体中文(大陆)](ci.zh-cn.md)**
> **[📖 繁體中文(台灣)](ci.zh-tw.md)**

## 📋 Overview

The CI/CD pipeline is driven entirely by **bracketed commit tags**. Push to `main` with the right tag and GitHub Actions takes care of the rest.

## 🔑 Keywords

| Keyword in commit message | Build (8 platforms) | Tests | Cargo.lock | GitHub Release | Scoop | Homebrew | AUR | npm | PyPI | crates.io | Benchmark |
|---------------------------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `[build-artifact]` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `[build-release]` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `[build-publish]` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `[publish-from-release]` | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `[aur-publish]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `[npm-publish]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| `[pypi-publish]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| `[crates-publish]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| `[run-benchmark]` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |

> **Trigger format:** Only complete bracketed tags such as `[build-release]` trigger CI. Bare keywords, parenthesized keywords, and lookalike tags do not trigger it; combine tasks as separate tags, for example `[build-publish] [pypi-publish]`.

> **Note:** `[publish-from-release]` publishes to Scoop, Homebrew, AUR, and npm from an existing GitHub Release without rebuilding. `[aur-publish]` only updates AUR; `[npm-publish]` only publishes to npmjs and GitHub Packages. `[build-publish]` runs the full build, Release, Scoop, Homebrew, AUR, and npm pipeline.

> **Note:** Build-tagged pushes also verify `Cargo.lock` with `cargo metadata --locked`. If it is stale, the `Verify Cargo.lock` job refreshes it and opens or updates the `ci/refresh-cargo-lock` PR; it never pushes to `main`. Pull Requests only verify, never write.
> **Drift loop:** a stale lockfile means red CI + an automatic refresh PR → merge the PR → the next release run is fully green.

> **Note:** Pull Requests read their latest head commit. Only `[build-artifact]`, `[build-release]`, and `[build-publish]` trigger the build and Tests; PRs never release, publish, or run benchmarks.

> **Release preparation:** After changing the Rust package version or dependencies, run the following commands from the directory containing the `winload` repository to update and verify `Cargo.lock`.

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

> **Note:** Review the lockfile diff first, then stage `rust/Cargo.lock` together with the other changes before committing and pushing. If this step is skipped, CI opens a refresh PR instead of committing to `main`.

> **CI behavior:** README source-tree drift creates a warning but does not block build or publish jobs; generator validation errors and unintended file changes still fail CI.

## 🚀 Usage Examples

```bash
# ============================================================
# Single tag
# ============================================================

# Build and test, verify compilation across all platforms
git commit --allow-empty -m "ci: test cross-compile [build-artifact]"

# Run benchmark only
git commit --allow-empty -m "test: verify performance [run-benchmark]"

# Build + test + create GitHub Release (no package manager publish)
git commit -m "release: v0.2.0 [build-release]"

# Publish to Scoop/Homebrew/AUR/npm from the latest existing GitHub Release (no rebuild)
git commit --allow-empty -m "ci: publish existing release [publish-from-release]"

# Publish to AUR only from the latest existing GitHub Release (no rebuild)
git commit --allow-empty -m "ci: update aur [aur-publish]"

# Publish to npmjs and GitHub Packages only from the existing release for the current version
git commit --allow-empty -m "ci: publish existing release [npm-publish]"

# Publish to crates.io only (no build, no release)
git commit --allow-empty -m "release: v0.2.0 [crates-publish]"

# Publish to PyPI only (no build, no release)
git commit --allow-empty -m "release: v0.2.0 [pypi-publish]"

# Full pipeline: build + test + release + publish to Scoop/Homebrew/AUR/npm
git commit -m "release: v0.2.0 [build-publish]"

# ============================================================
# Two tags
# ============================================================

# Build + release + Scoop/Homebrew/AUR/npm + crates.io
git commit --allow-empty -m "release: v0.2.0 [build-publish] [crates-publish]"

# PyPI + crates.io (no build, no release)
git commit --allow-empty -m "release: v0.2.0 [pypi-publish] [crates-publish]"

# Build + release + Scoop/Homebrew/AUR/npm + PyPI
git commit --allow-empty -m "release: v0.2.0 [build-publish] [pypi-publish]"

# ============================================================
# Three tags
# ============================================================

# Full pipeline: build + release + Scoop/Homebrew/AUR/npm + PyPI + crates.io
git commit --allow-empty -m "release: v0.2.0 [build-publish] [pypi-publish] [crates-publish]"

# ============================================================
# Regular commits (no build, no publish)
# ============================================================

# Just update documentation
git commit -m "docs: update README"

# Fix a bug
git commit -m "fix: resolve network interface detection issue"

# Add a new feature
git commit -m "feat: add dark mode support"
```

## 🏗️ Build Targets (Rust)

CI pins Rust `1.99.1` in `RUST_VERSION` for tests, lockfile checks, builds and crates.io publishing.
All four Windows builds are checked for `vertdll.dll` imports. Both x64 builds must also exit successfully with the expected `--version` output. The x64 runner only inspects ARM64 binaries.

| Platform | Architecture | Target | Notes |
|----------|:---:|--------|-------|
| Windows | x64 (MSVC, npcap) | `x86_64-pc-windows-msvc` | With Npcap capture support, built natively with MSVC, Windows 10+ |
| Windows | x64 (MSVC, no-npcap) | `x86_64-pc-windows-msvc` | Standalone without Npcap (`--no-default-features`), MSVC, Windows 10+ |
| Windows | ARM64 (MSVC, npcap) | `aarch64-pc-windows-msvc` | With Npcap capture, cross-compiled with MSVC, Windows 10+ (Snapdragon X/ Surface Pro X) |
| Windows | ARM64 (MSVC, no-npcap) | `aarch64-pc-windows-msvc` | Standalone without Npcap (`--no-default-features`), MSVC, Windows 10+ |
| Linux | x64 | `x86_64-unknown-linux-musl` | Built on Ubuntu runner with musl static linking, mainly for all x64 Linux distros (most cloud servers) |
| Linux | ARM64 | `aarch64-unknown-linux-gnu` | Cross-compiled on ubuntu-22.04 with gcc-aarch64, mainly for ARM64 servers / SBCs (RPi etc.) |
| macOS | x64 | `x86_64-apple-darwin` | Built on Apple Silicon runner via Rosetta, mainly for Intel Macs (2020 and earlier) |
| macOS | ARM64 | `aarch64-apple-darwin` | Built natively on Apple Silicon runner, mainly for M-series Macs (all new Macs since late 2020) |
| Android | ARM64 | `aarch64-linux-android` | Cross-compiled on Ubuntu runner with NDK (API 24), mainly for Termux on ARM phones |
| Android | x86_64 | `x86_64-linux-android` | Cross-compiled on Ubuntu runner with NDK (API 24), mainly for emulators / Chromebooks |

> **Note:** Linux targets (x64 and ARM64) also generate `.deb` and `.rpm` packages in addition to the standalone binary.

## 📦 Pipeline Stages (Rust)

```
check ──┬─→ build ──┐
  │     ├─→ quality ├─→ release ──→ publish
  │     │           │             │
  │         │         │           ├─ Scoop: Download Win binaries
  │         │         │           │  Generate winload.json → Push to scoop-bucket
  │         │         │           │
  │         │         │           ├─ AUR: Download Linux binaries
  │         │         │           │  Generate PKGBUILD & .SRCINFO → Push to AUR
  │         │         │           │
  │         │         │           ├─ npm: Download 6 platform binaries
  │         │         │           │  Publish platform packages (os/cpu scoped)
  │         │         │           │  Publish main package (@vincentzyuapps/winload)
  │         │         │           │  Sync to GitHub Packages (npm.pkg.github.com)
  │         │         │           │
  │         │         │           └─ Gitee: Download GitHub Release assets
  │         │         │              Create Gitee Release via API
  │         │         │              Upload assets to Gitee
  │         │         │              Then update Gitee Scoop/Homebrew
  │         │         │
  │         │         └─ Download artifacts
  │         │            Delete old release/tag
  │         │            Generate release notes
  │         │            Create GitHub Release
  │         │
  │     └─ Compile for 8 platform targets
  │            Upload build artifacts
  │
  ├─→ sync-gitee-code (parallel with check, every push)
  │    Mirror all branches/tags to Gitee via hub-mirror-action
  │
  ├─→ lockfile (build tags only)
  │    Verify Cargo.lock with cargo metadata --locked
  │    Stale lockfile → open/update ci/refresh-cargo-lock PR
  │
  ├─→ benchmark (independent, triggered by '[run-benchmark]')
  │    Run benchmark/benchmark.sh
  │    Commit & Push docs/benchmark/benchmark.svg
  │
  ├─→ publish-crates-io (triggered independently from check by '[crates-publish]'; no multi-platform build)
  │    cargo publish --locked --allow-dirty
  │
  └─→ publish-pypi (independent, no build needed)
       uv build → uv publish
```

> **Note:** Release notes are auto-generated and include a download table (all platforms), quick install commands (pip/npm/cargo/scoop/AUR), and a changelog from git commits.

> **Release channels:** Only `alpha` versions are marked as pre-releases on GitHub and Gitee and published to npm with the `alpha` dist-tag. `beta`, `rc`, and stable versions are normal GitHub/Gitee Releases and use npm's `latest` dist-tag.

```mermaid
flowchart TB
    subgraph check["check"]
        C1[Parse commit message]
        C2[Extract version from Cargo.toml]
    end
    
    subgraph syncCode["sync-gitee-code"]
        SC1[Mirror to Gitee]
    end
    
    subgraph build["build"]
        B1[Compile 8 platforms]
        B2[Upload artifacts]
    end

    subgraph quality["quality"]
        T1[Run Python, README, and Rust tests]
    end

    subgraph lockfile["lockfile"]
        L1[Verify Cargo.lock]
        L2[Open/update refresh PR]
    end
    
    subgraph release["release"]
        R1[Download artifacts]
        R2[Delete old release/tag]
        R3[Generate release notes]
        R4[Create GitHub Release]
    end

    subgraph scoop["publish-scoop"]
        S1[Download Win binaries]
        S2[Generate winload.json]
        S3[Push to scoop-bucket]
    end

    subgraph giteePackage["publish-scoop/homebrew-gitee"]
        G1[Generate Gitee manifest/formula]
        G2[Push to Gitee bucket/tap]
    end
    
    subgraph aur["publish-aur-bin"]
        A1[Download Linux binaries]
        A2[Generate PKGBUILD & .SRCINFO]
        A3[Push to AUR]
    end
    
    subgraph npm["publish-npm"]
        N1[Download 6 platform binaries]
        N2[Publish platform packages]
        N3[Publish main package]
        N4[Sync to GitHub Packages]
    end
    
    subgraph syncRelease["sync-gitee-release"]
        SR1[Download GitHub Release]
        SR2[Create Gitee Release]
        SR3[Upload assets]
    end
    
    subgraph benchmark["benchmark"]
        BM1[Run benchmark.sh]
        BM2[Commit & Push SVG]
    end
    
    subgraph crates["publish-crates-io"]
        CR1[cargo publish --locked --allow-dirty]
    end
    
    subgraph pypi["publish-pypi"]
        PY1[uv build]
        PY2[uv publish]
    end

    C1 --> C2
    C1 -."every push".-> SC1
    C2 --"build tags"--> B1
    C2 --"build tags"--> T1
    C2 --"build tags"--> L1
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
    C2 --"[aur-publish] / [publish-from-release]: existing GitHub Release"--> A1
    A1 --> A2 --> A3
    R4 --> N1
    C2 --"[npm-publish] / [publish-from-release]: existing GitHub Release"--> N1
    N1 --> N2 --> N3 --> N4
    R4 --> SR1
    SR1 --> SR2 --> SR3
    SR3 --"[build-publish]"--> G1
    C2 --"[publish-from-release]: existing Gitee Release"--> G1
    G1 --> G2
```

## 🍨 Scoop Publish (Rust)

Both `[build-publish]` and `[publish-from-release]` trigger an update to the [scoop-bucket](https://github.com/VincentZyuApps/scoop-bucket) repository:

1. Downloads Windows x64 and ARM64 binaries from the latest GitHub Release
2. Computes SHA256 hashes
3. Generates `winload.json` manifest (with both `64bit` and `arm64` architecture support)
4. Pushes to `VincentZyuApps/scoop-bucket`

## 🐧 AUR Publish (Rust)

`[build-publish]` updates the AUR package [winload-rust-bin](https://aur.archlinux.org/packages/winload-rust-bin) after building and creating a new GitHub Release. Both `[publish-from-release]` and `[aur-publish]` can update AUR from an existing GitHub Release without rebuilding; `[aur-publish]` is the AUR-only trigger.

1. Downloads Linux x64 and ARM64 binaries from the latest GitHub Release
2. Computes SHA256 hashes
3. Generates `PKGBUILD` and `.SRCINFO`
4. Pushes to AUR via SSH
5. Retries AUR clone and push up to 5 times with increasing delays; persistent failures keep the original Git/SSH error and fail the job

### Prerequisite

A repository secret `AUR_SSH_KEY` must be set in **Settings → Secrets → Actions**, containing the private SSH key for the AUR user.

## 📦 npm Publish (Rust)

`[build-publish]`, `[publish-from-release]`, and `[npm-publish]` trigger the Rust binary distribution to npmjs and GitHub Packages:

1. Downloads 6 platform binaries (Win/Linux/macOS × x64/ARM64) from the latest GitHub Release
2. Publishes 6 platform-specific packages with `os`/`cpu` fields (npm auto-selects the matching one)
3. Publishes the main `@vincentzyuapps/winload` package with `optionalDependencies`
4. `alpha` versions use the npm `alpha` dist-tag; `beta`, `rc`, and stable versions use `latest`
5. Publishes the unscoped `winload-rust-bin` compatibility entry to npmjs; mirrors only the scoped packages to [GitHub Packages](https://github.com/features/packages) (`npm.pkg.github.com`)

> Uses the [esbuild](https://github.com/evanw/esbuild) / [Biome](https://github.com/biomejs/biome) pattern: each platform has its own scoped package, `optionalDependencies` ensures only the matching binary is downloaded.

### One-time setup: npm Trusted Publishing (OIDC)

**`NPM_TOKEN` is no longer required.** GitHub-hosted jobs use Node.js 24 and `id-token: write` for [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/). npm tries OIDC first and only uses `NPM_TOKEN`, if set, when it cannot obtain an OIDC publish credential.

1. Use an npmjs account that can manage these packages and has account-level 2FA enabled. For web setup, open each package's **Settings → Trusted Publisher**, select **GitHub Actions**, and save the same settings for each package:

   | npmjs field | Value |
   |-------------|-------|
   | Organization or user | `VincentZyuApps` (GitHub owner, not the npm scope or npm account) |
   | Repository | `winload` |
   | Workflow filename | `ci.yml` (filename only, including the extension) |
   | Environment | Leave blank; the publishing jobs do not use a GitHub environment |
   | Allowed actions | Enable **`npm publish`** for direct publishing; staging alone is not enough. `npm dist-tag` is not required. |

2. Configure these **eight npmjs packages**. Instead of opening each Settings page, use an up-to-date npm 11 CLI with `npm trust` and run this PowerShell script outside any directory with a stale `.npmrc`. Use a web login and complete any 2FA prompts; the CI fallback token cannot manage trusted publishers. The six historical unscoped `winload-rust-bin-*` platform packages are not published by this workflow.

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

3. Once this workflow is on `main`, push a commit containing `[npm-publish]` to backfill the existing GitHub Release matching the version in `rust/Cargo.toml` (for example, `v0.2.3`). No build or new tag is needed. Do not rerun a pre-migration workflow run: it still uses the old workflow snapshot.

4. Treat `NPM_TOKEN` as a temporary fallback. After confirming that OIDC works, delete it under **Settings → Secrets and variables → Actions** for token-free publishing. npm plans to revoke tokens that permit direct publishing without 2FA in January 2027.

> **Note:** GitHub Packages is a separate registry and still uses the built-in `GITHUB_TOKEN`; no npmjs Trusted Publisher setup is needed there.

## 🐍 PyPI Publish (Python)

The `[pypi-publish]` keyword triggers publishing the Python package to PyPI:

1. Installs `uv` via [astral-sh/setup-uv](https://github.com/astral-sh/setup-uv)
2. Builds the package using `uv build` in the `python/` directory
3. Publishes to PyPI using `uv publish`

### Prerequisite

A repository secret `PYPI_TOKEN` must be set in **Settings → Secrets → Actions**, containing a PyPI API token with "Entire account" scope.

## 📦 crates.io Publish (Rust)

The `[crates-publish]` keyword triggers publishing the Rust crate to [crates.io](https://crates.io/crates/winload):

1. Installs the Rust toolchain pinned by `RUST_VERSION`
2. Runs `cargo publish --locked --allow-dirty` to publish to crates.io
3. Users can install via `cargo install winload`

### Prerequisite

A repository secret `CARGO_REGISTRY_TOKEN` must be set in **Settings → Secrets → Actions**, containing a crates.io API token.

> **Note:** This job is independently triggered from `check` by `[crates-publish]`; it does not wait for the multi-platform build or binary Release jobs.

## 🔄 Gitee Sync

Automatically mirrors code and releases to [Gitee](https://gitee.com/vincent-zyu/winload) (Chinese GitHub alternative).

### sync-gitee-code — Code Mirror

Runs **on every push** (parallel with `check` job):
- Uses [Yikun/hub-mirror-action](https://github.com/Yikun/hub-mirror-action) to mirror all branches, tags, and commits
- Triggered automatically, no keyword needed

### sync-gitee-release — Release Mirror

Runs **after `release` job succeeds** (parallel with GitHub-side package publishing):
1. Downloads all assets from the GitHub Release
2. Creates a corresponding Release on Gitee via API
3. Uploads all binary assets to Gitee Release

When `[build-publish]` creates a fresh Release, Gitee Scoop and Gitee Homebrew wait for this mirror job to succeed before pointing manifests/formulae at Gitee assets. `[publish-from-release]` keeps using the existing Gitee Release directly and does not force this mirror job first.

### Prerequisites

| Secret | Where to get | Purpose |
|--------|--------------|---------|
| `GITEE_PRIVATE_KEY` | SSH key pair (see [setup guide](../../docs/dev/commit和release从github同步到gitee捏.md)) | Push code via hub-mirror-action |
| `GITEE_TOKEN` | [Gitee Personal Access Token](https://gitee.com/profile/personal_access_tokens) | Create Release & upload assets via API |

> **Note:** For detailed setup instructions, see [commit和release从github同步到gitee捏.md](../../docs/dev/commit和release从github同步到gitee捏.md).

## 📌 Version

The version is automatically extracted from `rust/Cargo.toml` (Rust) or `python/pyproject.toml` (Python) and used for:
- Release tag name (e.g. `v0.1.5`)
- Artifact filenames (e.g. `winload-windows-x86_64-msvc-npcap-v0.1.5.exe`)
- Scoop/AUR/npm/PyPI/crates.io manifest version field

> **Note:** The npm package version also comes from `rust/Cargo.toml`. During CI, the `publish-npm` job dynamically injects the version into `package.json` — the `0.0.0` placeholder in the repository is never published.

## ⚙️ Prerequisites Summary

| Secret | Where to get | Purpose |
|--------|--------------|---------|
| `SCOOP_BUCKET_TOKEN` | GitHub PAT with `repo` scope | Push to Scoop bucket |
| `AUR_SSH_KEY` | AUR user SSH private key | Push to AUR |
| `PYPI_TOKEN` | PyPI API token (Scope: "Entire account") | Push to PyPI |
| `CARGO_REGISTRY_TOKEN` | crates.io API token | Publish to crates.io |
| `GITEE_PRIVATE_KEY` | SSH private key for Gitee | Mirror code to Gitee |
| `GITEE_TOKEN` | Gitee Personal Access Token | Create Gitee releases |
| `BOT_PR_TOKEN` | Fine-grained PAT with `contents: write` and `pull-requests: write` (optional) | Open the Cargo.lock refresh PR |

> **Note:** The `Verify Cargo.lock` job uses `secrets.BOT_PR_TOKEN` when set and falls back to the default `GITHUB_TOKEN`. The fallback only works after enabling **Allow GitHub Actions to create and approve pull requests** in repository Actions settings; PRs created with `GITHUB_TOKEN` do not trigger `pull_request` workflows.
