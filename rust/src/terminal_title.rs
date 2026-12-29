// 🏷️ Emits sanitized window/tab titles through crossterm on every platform.
//! Terminal title support: render, sanitize, throttle, and restore.

use std::io::{self, IsTerminal, Write};
use std::time::{Duration, Instant};

use crossterm::execute;

use crate::app::App;
use crate::config::{RunConfig, TerminalTitleMode, Unit};
use crate::stats::format_speed_unit;

pub const MAX_TITLE_CHARS: usize = 160;
const UPDATE_INTERVAL: Duration = Duration::from_secs(1);

/// Owns title rendering, throttling, and platform-specific emission.
pub struct TerminalTitle {
    mode: TerminalTitleMode,
    static_title: String,
    unit: Unit,
    enabled: bool,
    last_title: Option<String>,
    last_emit: Option<Instant>,
}

impl TerminalTitle {
    pub fn new(config: &RunConfig) -> Self {
        let mode = config.terminal_title;
        let static_title = config
            .title
            .clone()
            .unwrap_or_else(|| format!("winload {}", env!("CARGO_PKG_VERSION")));
        let enabled = mode != TerminalTitleMode::Off && stdout_supported();
        Self {
            mode,
            static_title,
            unit: config.unit,
            enabled,
            last_title: None,
            last_emit: None,
        }
    }

    /// Emit the current title at most once per second when it changed.
    pub fn update(&mut self, app: &App) {
        if !self.enabled {
            return;
        }
        let now = Instant::now();
        if let Some(last) = self.last_emit {
            if now.duration_since(last) < UPDATE_INTERVAL {
                return;
            }
        }
        let title = sanitize_title(&self.render(app), screen_active());
        self.last_emit = Some(now);
        if title.is_empty() || self.last_title.as_deref() == Some(title.as_str()) {
            return;
        }
        if write_title(&title).is_ok() {
            self.last_title = Some(title);
        }
    }

    /// Clear the title on POSIX; Windows keeps the last title deliberately.
    pub fn restore(&self) {
        if !self.enabled {
            return;
        }
        #[cfg(not(windows))]
        {
            let _ = write_title("");
        }
    }

    fn render(&self, app: &App) -> String {
        match self.mode {
            TerminalTitleMode::Off => String::new(),
            TerminalTitleMode::Static => self.static_title.clone(),
            TerminalTitleMode::Dynamic => {
                let Some(view) = app.current_view() else {
                    return self.static_title.clone();
                };
                let name = view.info.name.trim();
                if name.is_empty() || name.starts_with('(') {
                    return self.static_title.clone();
                }
                format_dynamic_title(
                    name,
                    view.info.addrs.first().map(String::as_str).unwrap_or(""),
                    view.engine.incoming.current,
                    view.engine.outgoing.current,
                    self.unit,
                )
            }
        }
    }
}

/// Build the live device/speed title shown while monitoring.
pub fn format_dynamic_title(
    device_name: &str,
    address: &str,
    incoming_bytes_per_sec: f64,
    outgoing_bytes_per_sec: f64,
    unit: Unit,
) -> String {
    let device = if address.is_empty() {
        device_name.to_string()
    } else {
        format!("{device_name} ({address})")
    };
    format!(
        "winload · {device} · ↓ {} · ↑ {}",
        format_speed_unit(incoming_bytes_per_sec, unit),
        format_speed_unit(outgoing_bytes_per_sec, unit)
    )
}

/// Collapse untrusted title text into one bounded, control-free line.
pub fn sanitize_title(text: &str, ascii_only: bool) -> String {
    let mut output = String::new();
    let mut chars_written = 0;
    let mut pending_space = false;
    for ch in text.chars() {
        if ch.is_whitespace() {
            pending_space = !output.is_empty();
            continue;
        }
        if is_disallowed(ch) {
            continue;
        }
        let ch = if ascii_only { ascii_fallback(ch) } else { ch };
        if pending_space && chars_written + 1 < MAX_TITLE_CHARS {
            output.push(' ');
            chars_written += 1;
        }
        if chars_written >= MAX_TITLE_CHARS {
            break;
        }
        output.push(ch);
        chars_written += 1;
        pending_space = false;
    }
    output
}

fn screen_active() -> bool {
    std::env::var_os("STY").is_some()
}

fn stdout_supported() -> bool {
    io::stdout().is_terminal()
        && std::env::var("TERM")
            .map(|term| !term.eq_ignore_ascii_case("dumb"))
            .unwrap_or(true)
}

fn is_disallowed(ch: char) -> bool {
    let cp = ch as u32;
    if cp < 0x20 || (0x7F..=0x9F).contains(&cp) {
        return true;
    }
    matches!(
        ch,
        '\u{00AD}'
            | '\u{034F}'
            | '\u{061C}'
            | '\u{180E}'
            | '\u{200B}'..='\u{200F}'
            | '\u{202A}'..='\u{202E}'
            | '\u{2060}'..='\u{206F}'
            | '\u{FE00}'..='\u{FE0F}'
            | '\u{FEFF}'
            | '\u{FFF9}'..='\u{FFFB}'
            | '\u{1BCA0}'..='\u{1BCA3}'
            | '\u{E0100}'..='\u{E01EF}'
    )
}

fn ascii_fallback(ch: char) -> char {
    match ch {
        '↓' => 'v',
        '↑' => '^',
        '·' => '|',
        '—' | '–' => '-',
        '…' => '.',
        _ if ch.is_ascii() => ch,
        _ => '?',
    }
}

fn write_title(title: &str) -> io::Result<()> {
    execute!(io::stdout(), crossterm::terminal::SetTitle(title))
}

#[cfg(test)]
mod tests {
    use super::{format_dynamic_title, sanitize_title, MAX_TITLE_CHARS};
    use crate::config::Unit;

    #[test]
    fn sanitizes_control_and_invisible_characters() {
        let sanitized = sanitize_title(
            "  Project\t|\nWorking\x1b\x07\u{009d}\u{009c} |  Thread  ",
            false,
        );
        assert_eq!(sanitized, "Project | Working | Thread");
    }

    #[test]
    fn strips_bidi_format_characters() {
        let sanitized = sanitize_title(
            "Pro\u{202e}j\u{2066}e\u{200f}c\u{061c}t\u{200b} \u{feff}T\u{2060}itle",
            false,
        );
        assert_eq!(sanitized, "Project Title");
    }

    #[test]
    fn truncates_to_the_character_limit() {
        let input = "a".repeat(MAX_TITLE_CHARS + 10);
        assert_eq!(sanitize_title(&input, false).chars().count(), MAX_TITLE_CHARS);
    }

    #[test]
    fn screen_titles_stay_ascii() {
        let sanitized = sanitize_title("winload · eth0 · ↓ 3.32 Mbit/s", true);
        assert_eq!(sanitized, "winload | eth0 | v 3.32 Mbit/s");
    }

    #[test]
    fn formats_device_and_speeds() {
        let title = format_dynamic_title("eth0", "192.168.1.2", 415_000.0, 1_140_000.0, Unit::Bit);
        assert_eq!(
            title,
            "winload · eth0 (192.168.1.2) · ↓ 3.17 MBit/s · ↑ 8.70 MBit/s"
        );
    }
}
