# 終端標題支援與實測矩陣

> **[📖 English](terminal_title.md)**
> **[📖 简体中文(大陆)](terminal_title.zh-cn.md)**
> **[📖 繁體中文(台灣)](terminal_title.zh-tw.md)**

## ⚡ TL;DR

winload 可以把目前網路卡和即時速率寫進終端視窗 / 分頁標題：

```bash
winload                     # 動態標題（預設）：網路卡 + ↓/↑ 速率
winload --term-title static # winload <版本號> 或 --title 文字
winload --term-title off    # 完全不碰終端標題
```

- **Windows**：Python 透過 `SetConsoleTitleW`，Rust 透過 crossterm `SetTitle`（Windows 上回退到 `SetConsoleTitleW`），Windows Terminal 和 conhost 都可用。
- **Linux / macOS / SSH**：送出 OSC 0（`ESC ] 0 ; <標題> BEL`），GNOME Terminal、Konsole、xterm、Alacritty、kitty、WezTerm、Terminal.app、iTerm2 等主流終端都支援。
- 標題會先清洗（移除控制字元、bidi / 不可見字元），截斷到 160 字元，並且**最多每秒更新一次**。
- 偵測到 GNU Screen（存在 `STY`）時自動降級為純 ASCII 標題，避開 Screen 按位元組截斷 Unicode 的問題。
- POSIX 結束時清空標題；Windows 結束時保留最後標題。

## 🧠 實作方式

| 版本 | 模組 | Windows | 其他平台 |
|------|------|---------|----------|
| Python | `python/src/winload/terminal_title.py` | `ctypes` → `kernel32.SetConsoleTitleW` | `os.write(1, b"\x1b]0;…\x07")` |
| Rust | `rust/src/terminal_title.rs` | crossterm `SetTitle`（回退到 `SetConsoleTitleW`） | crossterm `SetTitle` → OSC 0 |

標題格式：

- **dynamic**（預設）：`winload · 乙太網路 (192.168.31.201) · ↓ 3.32 MBit/s · ↑ 9.12 MBit/s`
- **static**：優先使用 `--title` 文字，否則 `winload <版本號>`
- **off**：不寫任何標題

非互動輸出（`stdout` 不是 TTY）以及 `TERM=dumb` 會自動停用標題更新。

## 🧪 實測矩陣

> `實測情況` 會隨著真機測試逐步填寫，目前全部為 `❌ 未測試`。

| 環境 | 終端 / 設定 | 機制 | 預期結果 | 實測情況 |
|------|-------------|------|----------|----------|
| Windows 11 | Windows Terminal（預設設定） | `SetConsoleTitleW` | 分頁和視窗標題更新 | ❌ 未測試 |
| Windows 11 | Windows Terminal，`suppressApplicationTitle: true` | — | 標題會被設定檔抑制，不更新 | ❌ 未測試 |
| Windows 11 | 傳統主控台（conhost） | `SetConsoleTitleW` | 視窗標題更新 | ❌ 未測試 |
| Windows 11 | VS Code 整合終端 | 主控台標題 API | 除非 VS Code 固定分頁名稱，否則更新 | ❌ 未測試 |
| Linux | GNOME Terminal / VTE | OSC 0 | 視窗 / 分頁標題更新 | ❌ 未測試 |
| Linux | KDE Konsole | OSC 0 | 設定檔允許程式改標題時更新 | ❌ 未測試 |
| Linux | xterm | OSC 0 | 視窗標題更新 | ❌ 未測試 |
| Linux | Alacritty / kitty / WezTerm / foot | OSC 0 | 視窗 / 分頁標題更新 | ❌ 未測試 |
| Linux | tmux（`allow-rename on`） | OSC 0 | pane 標題更新；外層視窗需 `set-titles` | ❌ 未測試 |
| Linux | GNU Screen（存在 `STY`） | OSC 0 ASCII 降級 | 標題為 ASCII，輸出不花屏 | ❌ 未測試 |
| macOS | Terminal.app | OSC 0 | 視窗 / 分頁標題更新 | ❌ 未測試 |
| macOS | iTerm2 | OSC 0 | 視窗 / 分頁標題更新 | ❌ 未測試 |
| SSH | Windows Terminal → Linux 主機 | OSC 0 經 SSH 傳輸 | 本地 Windows Terminal 分頁更新 | ❌ 未測試 |
| SSH | Terminal.app / iTerm2 → Linux 主機 | OSC 0 經 SSH 傳輸 | 本地 macOS 標題更新 | ❌ 未測試 |
| SSH | tmux → 遠端 winload | tmux 內 OSC 0 | 本地 pane 標題更新 | ❌ 未測試 |

## ✅ 手動測試步驟

1. 在流量較大的網路卡上啟動監控：

   ```bash
   winload --term-title dynamic
   ```

2. 用 `←` / `→` / `Tab` 切換網路卡，標題應在約 1 秒內跟隨目前網路卡和速率。
3. 驗證靜態模式：

   ```bash
   winload --term-title static --title "winload lab"
   ```

4. 驗證 `--term-title off` 完全不修改標題。
5. 結束後檢查行為：POSIX 會清空標題，Windows 依設計保留最後標題。
6. 分別用 Rust 和 Python 版本重複測試，並把結果填進上面的表格。

## 🛠️ 常見問題

| 現象 | 可能原因 | 解決辦法 |
|------|----------|----------|
| Windows Terminal 分頁一直不變 | 設定檔設定了 `suppressApplicationTitle: true` | 移除該設定或改用允許程式改標題的設定檔 |
| Konsole 標題一直不變 | 設定檔禁止程式修改標題 | 在設定檔裡勾選「Allow programs to change title」 |
| tmux 的 pane 標題變了但視窗標題不變 | tmux 預設只轉發 pane 標題 | 設定 `set -g set-titles on` 和 `set-titles-string` |
| GNU Screen 下輸出異常 | Screen 按位元組截斷 Unicode 標題 | winload 偵測到 `STY` 會自動降級 ASCII；仍然異常請回報 |
| 腳本 / CI 中標題不更新 | `stdout` 不是 TTY 或 `TERM=dumb` | 預期行為；請在互動式終端中執行 |
| 標題比速率變化慢 | 標題更新被限制為每秒一次 | 預期行為；避免過高頻率刷新導致分頁列頻繁重繪 |
