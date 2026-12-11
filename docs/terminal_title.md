# Terminal Title Support & Test Matrix

> **[📖 English](terminal_title.md)**
> **[📖 简体中文(大陆)](terminal_title.zh-cn.md)**
> **[📖 繁體中文(台灣)](terminal_title.zh-tw.md)**

## ⚡ TL;DR

winload can write the current device and live traffic rates into the terminal window/tab title:

```bash
winload                     # dynamic title (default): device + ↓/↑ speeds
winload --term-title static # winload <version> or --title text
winload --term-title off    # never touch the terminal title
```

- **Windows**: uses `SetConsoleTitleW` (Python) / crossterm `SetTitle` (Rust), so Windows Terminal and conhost both work.
- **Linux / macOS / SSH**: emits OSC 0 (`ESC ] 0 ; <title> BEL`), supported by GNOME Terminal, Konsole, xterm, Alacritty, kitty, WezTerm, Terminal.app, iTerm2, and most other modern terminals.
- The title is sanitized (control characters, bidi/invisible characters removed), truncated to 160 characters, and updated **at most once per second**.
- GNU Screen (`STY` set) gets an ASCII-only title to avoid its byte-wise Unicode truncation bug.
- On POSIX the title is cleared on exit; on Windows the last title is kept.

## 🧠 How It Works

| Edition | Module | Windows | Other platforms |
|---------|--------|---------|-----------------|
| Python | `python/src/winload/terminal_title.py` | `ctypes` → `kernel32.SetConsoleTitleW` | `os.write(1, b"\x1b]0;…\x07")` |
| Rust | `rust/src/terminal_title.rs` | crossterm `SetTitle` command (falls back to `SetConsoleTitleW`) | crossterm `SetTitle` → OSC 0 |

Title formats:

- **dynamic** (default): `winload · Ethernet (192.168.31.201) · ↓ 3.32 MBit/s · ↑ 9.12 MBit/s`
- **static**: `--title` text if given, otherwise `winload <version>`
- **off**: no title writes at all

Non-interactive output (`stdout` is not a TTY) and `TERM=dumb` automatically disable title updates.

## 🧪 Test Matrix

> `实测情况` is filled in as real-device tests are completed. All entries start as `❌ 未测试`.

| Environment | Terminal / setup | Mechanism | Expected result | 实测情况 |
|-------------|------------------|-----------|-----------------|----------|
| Windows 11 | Windows Terminal (default profile) | `SetConsoleTitleW` | Tab and window title update | ❌ 未测试 |
| Windows 11 | Windows Terminal with `suppressApplicationTitle: true` | — | Title stays suppressed by the profile | ❌ 未测试 |
| Windows 11 | Legacy console host (conhost) | `SetConsoleTitleW` | Window title updates | ❌ 未测试 |
| Windows 11 | VS Code integrated terminal | Console title API | Title updates unless VS Code pins the tab title | ❌ 未测试 |
| Linux | GNOME Terminal / VTE | OSC 0 | Window/tab title updates | ❌ 未测试 |
| Linux | KDE Konsole | OSC 0 | Title updates if the profile allows program title changes | ❌ 未测试 |
| Linux | xterm | OSC 0 | Window title updates | ❌ 未测试 |
| Linux | Alacritty / kitty / WezTerm / foot | OSC 0 | Window/tab title updates | ❌ 未测试 |
| Linux | tmux (`allow-rename on`) | OSC 0 | Pane title updates; outer window title needs `set-titles` | ❌ 未测试 |
| Linux | GNU Screen (`STY` set) | OSC 0 ASCII fallback | ASCII-safe title, no broken output | ❌ 未测试 |
| macOS | Terminal.app | OSC 0 | Window/tab title updates | ❌ 未测试 |
| macOS | iTerm2 | OSC 0 | Window/tab title updates | ❌ 未测试 |
| SSH | Windows Terminal → Linux host | OSC 0 through SSH | Local Windows Terminal tab updates | ❌ 未测试 |
| SSH | Terminal.app / iTerm2 → Linux host | OSC 0 through SSH | Local macOS title updates | ❌ 未测试 |
| SSH | tmux → remote winload | OSC 0 inside tmux | Pane title updates locally | ❌ 未测试 |

## ✅ Manual Test Steps

1. Start a long-running monitor on a busy interface:

   ```bash
   winload --term-title dynamic
   ```

2. Switch devices with `←` / `→` / `Tab`; the title should follow the current device and speeds within ~1 second.
3. Check static mode:

   ```bash
   winload --term-title static --title "winload lab"
   ```

4. Check that `--term-title off` never changes the title.
5. Quit and verify the exit behavior: POSIX clears the title, Windows keeps the last title by design.
6. Repeat with the Rust and Python editions and record the result in the table above.

## 🛠️ Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Windows Terminal tab never changes | Profile has `suppressApplicationTitle: true` | Remove the setting or use a profile that allows app titles |
| Konsole title never changes | Profile disallows program title changes | Enable “Allow programs to change title” in the profile |
| tmux pane title changes but window title does not | tmux only forwards pane titles by default | Configure `set -g set-titles on` and `set-titles-string` |
| Output looks broken under GNU Screen | Screen truncates Unicode titles byte-wise | winload already falls back to ASCII when `STY` is set; report a bug if it still breaks |
| No title updates in scripts / CI | `stdout` is not a TTY or `TERM=dumb` | Expected; run in an interactive terminal |
| Title lags behind speed changes | Updates are throttled to once per second | Expected; avoid updating titles more often to prevent tab-bar redraw churn |
