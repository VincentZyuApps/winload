// 🐞 Draws the F3 runtime diagnostics overlay.

use ratatui::{
    layout::{Constraint, Direction, Layout, Rect},
    style::{Color, Modifier, Style},
    text::{Line, Span},
    widgets::Paragraph,
    Frame,
};

use super::{color, pad, styled_icons};
use crate::app::App;
use crate::config::{MaxMode, XAxis};
use crate::i18n::{get_lang, t, Lang};
use crate::stats;

pub fn draw(frame: &mut Frame, area: Rect, app: &mut App) {
    let title = color(
        Style::default()
            .fg(Color::Cyan)
            .add_modifier(Modifier::BOLD),
        app.no_color,
    );
    let label = color(Style::default().fg(Color::Cyan).add_modifier(Modifier::BOLD), app.no_color);
    let section = color(Style::default().fg(Color::Yellow).add_modifier(Modifier::BOLD), app.no_color);
    let mut lines = vec![
        Line::from(Span::styled(t("f3_title"), title)),
        Line::from(""),
    ];
    if let Some(view) = app.current_view() {
        let incoming = &view.engine.incoming;
        let outgoing = &view.engine.outgoing;
        let rows = [
            ("stat_curr", "⚡", stats::format_speed_unit(incoming.current, app.unit), stats::format_speed_unit(outgoing.current, app.unit)),
            ("stat_avg", "📊", stats::format_speed_unit(incoming.average, app.unit), stats::format_speed_unit(outgoing.average, app.unit)),
            ("stat_min", "📏", stats::format_speed_unit(if incoming.minimum.is_finite() { incoming.minimum } else { 0.0 }, app.unit), stats::format_speed_unit(if outgoing.minimum.is_finite() { outgoing.minimum } else { 0.0 }, app.unit)),
            ("stat_max", "🚀", stats::format_speed_unit(incoming.maximum, app.unit), stats::format_speed_unit(outgoing.maximum, app.unit)),
            ("stat_ttl", "📦", stats::format_bytes(incoming.total), stats::format_bytes(outgoing.total)),
        ];
        lines.push(Line::from(format!("  {}", view.info.name)));
        for (key, icon, incoming, outgoing) in rows {
            let icon = if app.emoji { format!("{icon} ") } else { String::new() };
            let text = format!("  {icon}{}: ↓ {incoming} | ↑ {outgoing}", t(key));
            if super::display_width(&text) > area.width as usize {
                lines.push(styled_icons(&format!("  {icon}{}: ↓ {incoming}", t(key)), label));
                lines.push(styled_icons(&format!("    ↑ {outgoing}"), label));
            } else {
                lines.push(styled_icons(&text, label));
            }
        }
        lines.push(Line::from(""));
    }
    // Pad labels to 16 terminal cells (2 leading spaces + 14), counting
    // display width so CJK labels align the same as English ones.
    let kv_span = |name: &str, value: String| {
        let visible = 2 + super::display_width(name);
        let padding = " ".repeat(16usize.saturating_sub(visible));
        Line::from(vec![
            Span::styled(format!("  {name}{padding}"), label),
            Span::raw(value),
        ])
    };
    let mut row = |name: &str, value: String| lines.push(kv_span(name, value));
    row(
        t("debug_version"),
        format!("{} (Rust edition)", env!("CARGO_PKG_VERSION")),
    );
    row(
        t("debug_system"),
        format!(
            "{} | {}",
            std::env::consts::OS,
            std::env::consts::ARCH
        ),
    );
    row(t("debug_language"), match get_lang() { Lang::EnUs => "en-us", Lang::ZhCn => "zh-cn", Lang::ZhTw => "zh-tw" }.into());
    drop(row);
    lines.push(Line::from(""));
    lines.push(Line::from(Span::styled(t("debug_section_params"), section)));
    let mut row = |name: &str, value: String| lines.push(kv_span(name, value));
    row(t("debug_interval"), format!("{} ms", app.interval));
    row(t("debug_average"), format!("{} s", app.average));
    row(t("debug_unit"), format!("{:?}", app.unit).to_lowercase());
    row(t("debug_bar_style"), format!("{:?}", app.bar_style).to_lowercase());
    row(t("debug_emoji"), on_off(app.emoji).into());
    row(t("debug_unicode"), on_off(app.unicode).into());
    row(t("debug_no_graph"), on_off(app.no_graph).into());
    row(t("debug_no_color"), on_off(app.no_color).into());
    row(t("debug_hide_sep"), on_off(app.hide_separator).into());
    row(
        &format!("{}:", t("graph_style")),
        format!("{:?}", app.graph_style).to_lowercase(),
    );
    row(
        &format!("{}:", t("x_axis")),
        match app.x_axis { XAxis::None => "none".into(), XAxis::Seconds(n) => format!("{n}s") },
    );
    row(
        &format!("{}:", t("y_axis")),
        format!("{:?}", app.y_axis).to_lowercase(),
    );
    drop(row);
    lines.push(Line::from(""));
    lines.push(Line::from(Span::styled(t("debug_section_yaxis"), section)));
    let mut row = |name: &str, value: String| lines.push(kv_span(name, value));
    let mode = match app.max_mode {
        MaxMode::Smart => t("yaxis_smart").replace("{sec}", &format!("{}", app.max_half_life)),
        MaxMode::Fixed => t("yaxis_fixed").replace("{val}", &stats::format_speed_unit(app.max_y_value.unwrap_or(0.0), app.unit)),
        MaxMode::Legacy => t("yaxis_legacy").into(),
    };
    row(t("debug_yaxis_mode"), mode);
    let smooth = |incoming: bool| app.current_view().filter(|_| app.max_mode == MaxMode::Smart).map(|view| stats::format_speed_unit(if incoming { view.engine.incoming_smooth_peak } else { view.engine.outgoing_smooth_peak }, app.unit)).unwrap_or_else(|| "—".into());
    row(t("debug_in_smooth"), smooth(true));
    row(t("debug_out_smooth"), smooth(false));
    drop(row);
    lines.push(Line::from(""));
    lines.push(Line::from(Span::styled(t("debug_section_device"), section)));
    let mut row = |name: &str, value: String| lines.push(kv_span(name, value));
    if let Some(view) = app.current_view() {
        row(
            t("debug_device_name"),
            format!(
                "{} ({}/{})",
                view.info.name,
                app.current_idx + 1,
                app.views.len()
            ),
        );
        row(t("debug_device_addr"), view.info.addrs.first().cloned().unwrap_or_else(|| t("addr_none").into()));
    } else {
        row(t("debug_device_name"), "—".into());
        row(t("debug_device_addr"), t("addr_none").into());
    }
    drop(row);
    lines.push(Line::from(""));
    lines.push(Line::from(Span::styled(t("debug_section_colors"), section)));
    let mut row = |name: &str, value: String| lines.push(kv_span(name, value));
    row(t("debug_in_color"), format_color(app.in_color, Color::Rgb(0, 215, 255), "cyan"));
    row(t("debug_out_color"), format_color(app.out_color, Color::Rgb(255, 175, 0), "gold"));
    drop(row);
    let chunks = Layout::default()
        .direction(Direction::Vertical)
        .constraints([Constraint::Min(1), Constraint::Length(1)])
        .split(area);
    let max_scroll = lines.len().saturating_sub(chunks[0].height as usize) as u16;
    app.debug_max_scroll = max_scroll;
    app.debug_scroll = app.debug_scroll.min(max_scroll);
    frame.render_widget(Paragraph::new(lines).scroll((app.debug_scroll.min(max_scroll), 0)), chunks[0]);
    let help = if app.emoji {
        t("f3_help_bar_emoji")
    } else {
        t("f3_help_bar")
    };
    frame.render_widget(
        Paragraph::new(pad(&format!("{} | {help}", t("debug_scroll")), chunks[1].width as usize)),
        chunks[1],
    );
}

fn format_color(value: Color, default: Color, name: &str) -> String {
    if value == default { return format!("{} {}", name, t("default_tag")); }
    match value { Color::Rgb(r, g, b) => format!("#{r:02x}{g:02x}{b:02x}"), _ => format!("{value:?}").to_lowercase() }
}

fn on_off(value: bool) -> &'static str {
    if value {
        t("on")
    } else {
        t("off")
    }
}
