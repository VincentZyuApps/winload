# 终端标题支持与实测矩阵

> **[📖 English](terminal_title.md)**
> **[📖 简体中文(大陆)](terminal_title.zh-cn.md)**
> **[📖 繁體中文(台灣)](terminal_title.zh-tw.md)**

## ⚡ TL;DR

winload 可以把当前网卡和实时速率写进终端窗口 / 标签标题：

```bash
winload                     # 动态标题（默认）：网卡 + ↓/↑ 速率
winload --term-title static # winload <版本号> 或 --title 文本
winload --term-title off    # 完全不碰终端标题
```

- **Windows**：Python 通过 `SetConsoleTitleW`，Rust 通过 crossterm `SetTitle`（Windows 上回退到 `SetConsoleTitleW`），Windows Terminal 和 conhost 都可用。
- **Linux / macOS / SSH**：发送 OSC 0（`ESC ] 0 ; <标题> BEL`），GNOME Terminal、Konsole、xterm、Alacritty、kitty、WezTerm、Terminal.app、iTerm2 等主流终端都支持。
- 标题会先清洗（去掉控制字符、bidi / 不可见字符），截断到 160 字符，并且**最多每秒更新一次**。
- 检测到 GNU Screen（存在 `STY`）时自动降级为纯 ASCII 标题，避开 Screen 按字节截断 Unicode 的问题。
- POSIX 退出时清空标题；Windows 退出时保留最后标题。

## 🧠 实现方式

| 版本 | 模块 | Windows | 其他平台 |
|------|------|---------|----------|
| Python | `python/src/winload/terminal_title.py` | `ctypes` → `kernel32.SetConsoleTitleW` | `os.write(1, b"\x1b]0;…\x07")` |
| Rust | `rust/src/terminal_title.rs` | crossterm `SetTitle`（回退到 `SetConsoleTitleW`） | crossterm `SetTitle` → OSC 0 |

标题格式：

- **dynamic**（默认）：`winload · 以太网 (192.168.31.201) · ↓ 3.32 MBit/s · ↑ 9.12 MBit/s`
- **static**：优先使用 `--title` 文本，否则 `winload <版本号>`
- **off**：不写任何标题

非交互输出（`stdout` 不是 TTY）以及 `TERM=dumb` 会自动禁用标题更新。

## 🧪 实测矩阵

> `实测情况` 会随着真机测试逐步填写，当前全部为 `❌ 未测试`。

| 环境 | 终端 / 配置 | 机制 | 预期结果 | 实测情况 |
|------|-------------|------|----------|----------|
| Windows 11 | Windows Terminal（默认配置） | `SetConsoleTitleW` | 标签和窗口标题更新 | ❌ 未测试 |
| Windows 11 | Windows Terminal，`suppressApplicationTitle: true` | — | 标题会被配置档抑制，不更新 | ❌ 未测试 |
| Windows 11 | 传统控制台（conhost） | `SetConsoleTitleW` | 窗口标题更新 | ❌ 未测试 |
| Windows 11 | VS Code 集成终端 | 控制台标题 API | 除非 VS Code 固定标签名，否则更新 | ❌ 未测试 |
| Linux | GNOME Terminal / VTE | OSC 0 | 窗口 / 标签标题更新 | ❌ 未测试 |
| Linux | KDE Konsole | OSC 0 | 配置档允许程序改标题时更新 | ❌ 未测试 |
| Linux | xterm | OSC 0 | 窗口标题更新 | ❌ 未测试 |
| Linux | Alacritty / kitty / WezTerm / foot | OSC 0 | 窗口 / 标签标题更新 | ❌ 未测试 |
| Linux | tmux（`allow-rename on`） | OSC 0 | pane 标题更新；外层窗口需 `set-titles` | ❌ 未测试 |
| Linux | GNU Screen（存在 `STY`） | OSC 0 ASCII 降级 | 标题为 ASCII，输出不花屏 | ❌ 未测试 |
| macOS | Terminal.app | OSC 0 | 窗口 / 标签标题更新 | ❌ 未测试 |
| macOS | iTerm2 | OSC 0 | 窗口 / 标签标题更新 | ❌ 未测试 |
| SSH | Windows Terminal → Linux 主机 | OSC 0 经 SSH 传输 | 本地 Windows Terminal 标签更新 | ❌ 未测试 |
| SSH | Terminal.app / iTerm2 → Linux 主机 | OSC 0 经 SSH 传输 | 本地 macOS 标题更新 | ❌ 未测试 |
| SSH | tmux → 远端 winload | tmux 内 OSC 0 | 本地 pane 标题更新 | ❌ 未测试 |

## ✅ 手动测试步骤

1. 在流量较大的网卡上启动监控：

   ```bash
   winload --term-title dynamic
   ```

2. 用 `←` / `→` / `Tab` 切换网卡，标题应在约 1 秒内跟随当前网卡和速率。
3. 验证静态模式：

   ```bash
   winload --term-title static --title "winload lab"
   ```

4. 验证 `--term-title off` 完全不修改标题。
5. 退出后检查行为：POSIX 会清空标题，Windows 按设计保留最后标题。
6. 分别用 Rust 和 Python 版本重复测试，并把结果填进上面的表格。

## 🛠️ 常见问题

| 现象 | 可能原因 | 解决办法 |
|------|----------|----------|
| Windows Terminal 标签一直不变 | 配置档设置了 `suppressApplicationTitle: true` | 删除该配置或换一个允许程序改标题的配置档 |
| Konsole 标题一直不变 | 配置档禁止程序修改标题 | 在配置档里勾选“Allow programs to change title” |
| tmux 的 pane 标题变了但窗口标题不变 | tmux 默认只转发 pane 标题 | 配置 `set -g set-titles on` 和 `set-titles-string` |
| GNU Screen 下输出异常 | Screen 按字节截断 Unicode 标题 | winload 检测到 `STY` 会自动降级 ASCII；仍然异常请反馈 |
| 脚本 / CI 中标题不更新 | `stdout` 不是 TTY 或 `TERM=dumb` | 预期行为；请在交互式终端中运行 |
| 标题比速率变化慢 | 标题更新被限制为每秒一次 | 预期行为；避免过高频率刷新导致标签栏频繁重绘 |
