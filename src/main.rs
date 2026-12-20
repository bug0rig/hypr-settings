use std::{
    env, fs,
    path::{Path, PathBuf},
};

use eframe::egui::{self, Color32, RichText, Slider};

const ACCENT: Color32 = Color32::from_rgb(174, 142, 255);
const MUTED: Color32 = Color32::from_rgb(151, 158, 177);

fn main() -> eframe::Result<()> {
    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([1120.0, 760.0])
            .with_min_inner_size([900.0, 620.0]),
        ..Default::default()
    };

    eframe::run_native(
        "Hypr Settings",
        options,
        Box::new(|context| Ok(Box::new(HyprSettingsApp::new(context)))),
    )
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Page {
    General,
    Appearance,
    Input,
    Config,
}

impl Page {
    const ALL: [Self; 4] = [Self::General, Self::Appearance, Self::Input, Self::Config];

    fn title(self) -> &'static str {
        match self {
            Self::General => "General",
            Self::Appearance => "Appearance",
            Self::Input => "Input",
            Self::Config => "Config file",
        }
    }

    fn description(self) -> &'static str {
        match self {
            Self::General => "Tune window behavior, gaps, borders, and layout.",
            Self::Appearance => "Adjust corner shape, opacity, and blur effects.",
            Self::Input => "Set keyboard layout and pointer behavior.",
            Self::Config => "Review your config and keep custom directives intact.",
        }
    }

    fn icon(self) -> &'static str {
        match self {
            Self::General => "◈",
            Self::Appearance => "✳",
            Self::Input => "⌨",
            Self::Config => "≡",
        }
    }
}

#[derive(Clone)]
struct Settings {
    gaps_in: i32,
    gaps_out: i32,
    border_size: i32,
    resize_on_border: bool,
    layout: String,
    rounding: i32,
    active_opacity: f32,
    inactive_opacity: f32,
    blur_enabled: bool,
    blur_size: i32,
    blur_passes: i32,
    keyboard_layout: String,
    sensitivity: f32,
    follow_mouse: i32,
    numlock_by_default: bool,
}

impl Default for Settings {
    fn default() -> Self {
        Self {
            gaps_in: 5,
            gaps_out: 12,
            border_size: 2,
            resize_on_border: true,
            layout: "dwindle".to_owned(),
            rounding: 10,
            active_opacity: 1.0,
            inactive_opacity: 0.9,
            blur_enabled: true,
            blur_size: 8,
            blur_passes: 3,
            keyboard_layout: "us".to_owned(),
            sensitivity: 0.0,
            follow_mouse: 1,
            numlock_by_default: true,
        }
    }
}

impl Settings {
    fn from_config(config: &str) -> Self {
        let defaults = Self::default();
        Self {
            gaps_in: read_value(config, "general", "gaps_in")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.gaps_in),
            gaps_out: read_value(config, "general", "gaps_out")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.gaps_out),
            border_size: read_value(config, "general", "border_size")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.border_size),
            resize_on_border: read_bool(config, "general", "resize_on_border")
                .unwrap_or(defaults.resize_on_border),
            layout: read_value(config, "general", "layout")
                .unwrap_or(defaults.layout.as_str())
                .to_owned(),
            rounding: read_value(config, "decoration", "rounding")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.rounding),
            active_opacity: read_value(config, "decoration", "active_opacity")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.active_opacity),
            inactive_opacity: read_value(config, "decoration", "inactive_opacity")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.inactive_opacity),
            blur_enabled: read_bool(config, "decoration.blur", "enabled")
                .unwrap_or(defaults.blur_enabled),
            blur_size: read_value(config, "decoration.blur", "size")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.blur_size),
            blur_passes: read_value(config, "decoration.blur", "passes")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.blur_passes),
            keyboard_layout: read_value(config, "input", "kb_layout")
                .unwrap_or(defaults.keyboard_layout.as_str())
                .to_owned(),
            sensitivity: read_value(config, "input", "sensitivity")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.sensitivity),
            follow_mouse: read_value(config, "input", "follow_mouse")
                .and_then(|value| value.parse().ok())
                .unwrap_or(defaults.follow_mouse),
            numlock_by_default: read_bool(config, "input", "numlock_by_default")
                .unwrap_or(defaults.numlock_by_default),
        }
    }

    fn write_to(&self, config: &str) -> String {
        let mut result = config.to_owned();
        for (section, key, value) in [
            ("general", "gaps_in", self.gaps_in.to_string()),
            ("general", "gaps_out", self.gaps_out.to_string()),
            ("general", "border_size", self.border_size.to_string()),
            (
                "general",
                "resize_on_border",
                self.resize_on_border.to_string(),
            ),
            ("general", "layout", self.layout.clone()),
            ("decoration", "rounding", self.rounding.to_string()),
            (
                "decoration",
                "active_opacity",
                format!("{:.2}", self.active_opacity),
            ),
            (
                "decoration",
                "inactive_opacity",
                format!("{:.2}", self.inactive_opacity),
            ),
            ("decoration.blur", "enabled", self.blur_enabled.to_string()),
            ("decoration.blur", "size", self.blur_size.to_string()),
            ("decoration.blur", "passes", self.blur_passes.to_string()),
            ("input", "kb_layout", self.keyboard_layout.clone()),
            ("input", "sensitivity", format!("{:.2}", self.sensitivity)),
            ("input", "follow_mouse", self.follow_mouse.to_string()),
            (
                "input",
                "numlock_by_default",
                self.numlock_by_default.to_string(),
            ),
        ] {
            result = upsert_directive(&result, section, key, &value);
        }
        result
    }
}

struct HyprSettingsApp {
    page: Page,
    settings: Settings,
    config_text: String,
    config_path: PathBuf,
    dirty: bool,
    message: String,
    message_is_error: bool,
}

impl HyprSettingsApp {
    fn new(context: &eframe::CreationContext<'_>) -> Self {
        let mut style = (*context.egui_ctx.style()).clone();
        style.visuals = egui::Visuals::dark();
        style.visuals.window_fill = Color32::from_rgb(23, 25, 34);
        style.visuals.panel_fill = Color32::from_rgb(19, 21, 29);
        style.visuals.widgets.active.bg_fill = ACCENT;
        style.visuals.widgets.hovered.bg_fill = Color32::from_rgb(59, 54, 80);
        style.visuals.selection.bg_fill = ACCENT;
        context.egui_ctx.set_style(style);

        let config_path = config_path();
        let (config_text, message, message_is_error) = match fs::read_to_string(&config_path) {
            Ok(config) => (config, "Loaded your Hyprland config".to_owned(), false),
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => (
                String::new(),
                "No config found yet — defaults are ready to customize".to_owned(),
                false,
            ),
            Err(error) => (
                String::new(),
                format!("Could not read config: {error}"),
                true,
            ),
        };
        let settings = Settings::from_config(&config_text);
        Self {
            page: Page::General,
            settings,
            config_text,
            config_path,
            dirty: false,
            message,
            message_is_error,
        }
    }

    fn save(&mut self) {
        let updated = self.settings.write_to(&self.config_text);
        match atomic_write(&self.config_path, updated.as_bytes()) {
            Ok(()) => {
                self.config_text = updated;
                self.dirty = false;
                self.message = "Saved Hyprland configuration".to_owned();
                self.message_is_error = false;
            }
            Err(error) => {
                self.message = format!("Could not save config: {error}");
                self.message_is_error = true;
            }
        }
    }

    fn mark_changed(
        dirty: &mut bool,
        message: &mut String,
        message_is_error: &mut bool,
        changed: bool,
    ) {
        if changed {
            *dirty = true;
            *message = "Unsaved changes".to_owned();
            *message_is_error = false;
        }
    }

    fn draw_sidebar(&mut self, ui: &mut egui::Ui) {
        ui.vertical(|ui| {
            ui.add_space(12.0);
            ui.horizontal(|ui| {
                ui.add_space(6.0);
                ui.label(RichText::new("◈").size(30.0).color(ACCENT));
                ui.vertical(|ui| {
                    ui.label(RichText::new("HYPR").strong().size(17.0));
                    ui.label(RichText::new("SETTINGS").size(10.0).color(MUTED));
                });
            });
            ui.add_space(34.0);
            ui.label(RichText::new("WORKSPACE").size(10.0).color(MUTED));
            ui.add_space(8.0);

            for page in Page::ALL {
                let selected = self.page == page;
                let label = format!("{}   {}", page.icon(), page.title());
                let response = ui.add_sized(
                    [ui.available_width(), 42.0],
                    egui::Button::new(RichText::new(label).size(14.0).color(if selected {
                        ACCENT
                    } else {
                        Color32::WHITE
                    }))
                    .fill(if selected {
                        Color32::from_rgb(42, 38, 57)
                    } else {
                        Color32::TRANSPARENT
                    })
                    .stroke(egui::Stroke::NONE),
                );
                if response.clicked() {
                    self.page = page;
                }
                ui.add_space(4.0);
            }

            ui.with_layout(egui::Layout::bottom_up(egui::Align::LEFT), |ui| {
                ui.add_space(16.0);
                ui.label(RichText::new("Hyprland config").size(11.0).color(MUTED));
                ui.label(
                    RichText::new(self.config_path.display().to_string())
                        .size(10.0)
                        .color(MUTED),
                );
            });
        });
    }

    fn draw_general(&mut self, ui: &mut egui::Ui) {
        self.section(
            ui,
            "Window layout",
            "Spacing and border behavior for your windows.",
        );
        egui::Grid::new("general_grid")
            .num_columns(2)
            .spacing([28.0, 20.0])
            .show(ui, |ui| {
                ui.label("Inner gaps");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(Slider::new(&mut self.settings.gaps_in, 0..=30).suffix(" px"))
                        .changed(),
                );
                ui.end_row();
                ui.label("Outer gaps");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(Slider::new(&mut self.settings.gaps_out, 0..=50).suffix(" px"))
                        .changed(),
                );
                ui.end_row();
                ui.label("Border size");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(Slider::new(&mut self.settings.border_size, 0..=10).suffix(" px"))
                        .changed(),
                );
                ui.end_row();
                ui.label("Layout");
                egui::ComboBox::from_id_salt("layout")
                    .selected_text(&self.settings.layout)
                    .show_ui(ui, |ui| {
                        for layout in ["dwindle", "master"] {
                            Self::mark_changed(
                                &mut self.dirty,
                                &mut self.message,
                                &mut self.message_is_error,
                                ui.selectable_value(
                                    &mut self.settings.layout,
                                    layout.to_owned(),
                                    layout,
                                )
                                .changed(),
                            );
                        }
                    });
                ui.end_row();
                ui.label("Resize on border");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.checkbox(
                        &mut self.settings.resize_on_border,
                        "Drag borders to resize",
                    )
                    .changed(),
                );
                ui.end_row();
            });
    }

    fn draw_appearance(&mut self, ui: &mut egui::Ui) {
        self.section(
            ui,
            "Window appearance",
            "Make your desktop feel like yours.",
        );
        egui::Grid::new("appearance_grid")
            .num_columns(2)
            .spacing([28.0, 20.0])
            .show(ui, |ui| {
                ui.label("Corner rounding");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(Slider::new(&mut self.settings.rounding, 0..=30).suffix(" px"))
                        .changed(),
                );
                ui.end_row();
                ui.label("Active opacity");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(Slider::new(&mut self.settings.active_opacity, 0.1..=1.0).step_by(0.01))
                        .changed(),
                );
                ui.end_row();
                ui.label("Inactive opacity");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(
                        Slider::new(&mut self.settings.inactive_opacity, 0.1..=1.0).step_by(0.01),
                    )
                    .changed(),
                );
                ui.end_row();
                ui.label("Background blur");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.checkbox(&mut self.settings.blur_enabled, "Enable blur")
                        .changed(),
                );
                ui.end_row();
                ui.label("Blur size");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(Slider::new(&mut self.settings.blur_size, 1..=20))
                        .changed(),
                );
                ui.end_row();
                ui.label("Blur passes");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(Slider::new(&mut self.settings.blur_passes, 1..=8))
                        .changed(),
                );
                ui.end_row();
            });
    }

    fn draw_input(&mut self, ui: &mut egui::Ui) {
        self.section(
            ui,
            "Keyboard & pointer",
            "Configure input defaults used by Hyprland.",
        );
        egui::Grid::new("input_grid")
            .num_columns(2)
            .spacing([28.0, 20.0])
            .show(ui, |ui| {
                ui.label("Keyboard layout");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add_sized(
                        [220.0, 28.0],
                        egui::TextEdit::singleline(&mut self.settings.keyboard_layout)
                            .hint_text("e.g. us, us,ru"),
                    )
                    .changed(),
                );
                ui.end_row();
                ui.label("Pointer sensitivity");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.add(Slider::new(&mut self.settings.sensitivity, -1.0..=1.0).step_by(0.05))
                        .changed(),
                );
                ui.end_row();
                ui.label("Focus follows mouse");
                egui::ComboBox::from_id_salt("follow_mouse")
                    .selected_text(match self.settings.follow_mouse {
                        0 => "Disabled",
                        2 => "Always",
                        _ => "When entering a window",
                    })
                    .show_ui(ui, |ui| {
                        for (value, label) in [
                            (0, "Disabled"),
                            (1, "When entering a window"),
                            (2, "Always"),
                        ] {
                            Self::mark_changed(
                                &mut self.dirty,
                                &mut self.message,
                                &mut self.message_is_error,
                                ui.selectable_value(&mut self.settings.follow_mouse, value, label)
                                    .changed(),
                            );
                        }
                    });
                ui.end_row();
                ui.label("Num Lock");
                Self::mark_changed(
                    &mut self.dirty,
                    &mut self.message,
                    &mut self.message_is_error,
                    ui.checkbox(&mut self.settings.numlock_by_default, "Enable on startup")
                        .changed(),
                );
                ui.end_row();
            });
    }

    fn draw_config(&mut self, ui: &mut egui::Ui) {
        ui.horizontal(|ui| {
            ui.label(RichText::new("hyprland.conf").strong());
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if ui.button("Load form values").clicked() {
                    self.settings = Settings::from_config(&self.config_text);
                    self.dirty = true;
                    self.message = "Loaded managed settings from the editor".to_owned();
                    self.message_is_error = false;
                }
            });
        });
        ui.add_space(6.0);
        ui.label(
            RichText::new("Your edits to other directives are preserved when you save.")
                .size(12.0)
                .color(MUTED),
        );
        ui.add_space(12.0);
        let editor = egui::TextEdit::multiline(&mut self.config_text)
            .font(egui::TextStyle::Monospace)
            .desired_width(f32::INFINITY)
            .desired_rows(25)
            .code_editor();
        Self::mark_changed(
            &mut self.dirty,
            &mut self.message,
            &mut self.message_is_error,
            ui.add(editor).changed(),
        );
    }

    fn section(&self, ui: &mut egui::Ui, title: &str, description: &str) {
        ui.label(RichText::new(title).size(18.0).strong());
        ui.add_space(4.0);
        ui.label(RichText::new(description).size(12.0).color(MUTED));
        ui.add_space(20.0);
    }
}

impl eframe::App for HyprSettingsApp {
    fn update(&mut self, context: &egui::Context, _frame: &mut eframe::Frame) {
        egui::SidePanel::left("sidebar")
            .resizable(false)
            .exact_width(228.0)
            .frame(
                egui::Frame::new()
                    .fill(Color32::from_rgb(19, 21, 29))
                    .inner_margin(18.0),
            )
            .show(context, |ui| self.draw_sidebar(ui));

        egui::TopBottomPanel::bottom("footer")
            .frame(
                egui::Frame::new()
                    .fill(Color32::from_rgb(19, 21, 29))
                    .inner_margin(egui::Margin::symmetric(22, 12)),
            )
            .show(context, |ui| {
                ui.horizontal(|ui| {
                    let status_color = if self.message_is_error {
                        Color32::from_rgb(255, 116, 116)
                    } else {
                        MUTED
                    };
                    ui.label(
                        RichText::new(if self.dirty {
                            "●  Unsaved changes"
                        } else {
                            "●  Up to date"
                        })
                        .size(12.0)
                        .color(if self.dirty {
                            ACCENT
                        } else {
                            status_color
                        }),
                    );
                    if self.message_is_error {
                        ui.label(RichText::new(&self.message).size(12.0).color(status_color));
                    }
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        let save = ui.add_enabled(
                            self.dirty || !self.config_path.exists(),
                            egui::Button::new(
                                RichText::new("Save changes")
                                    .strong()
                                    .color(Color32::from_rgb(24, 21, 32)),
                            )
                            .fill(ACCENT)
                            .min_size(egui::vec2(142.0, 36.0)),
                        );
                        if save.clicked() {
                            self.save();
                        }
                        if ui.button("Reload").clicked() {
                            match fs::read_to_string(&self.config_path) {
                                Ok(config) => {
                                    self.settings = Settings::from_config(&config);
                                    self.config_text = config;
                                    self.dirty = false;
                                    self.message = "Reloaded Hyprland config".to_owned();
                                    self.message_is_error = false;
                                }
                                Err(error) => {
                                    self.message = format!("Could not reload config: {error}");
                                    self.message_is_error = true;
                                }
                            }
                        }
                    });
                });
            });

        egui::CentralPanel::default()
            .frame(
                egui::Frame::central_panel(&context.style()).inner_margin(egui::Margin::same(28)),
            )
            .show(context, |ui| {
                ui.horizontal(|ui| {
                    ui.vertical(|ui| {
                        ui.label(RichText::new(self.page.title()).size(26.0).strong());
                        ui.add_space(3.0);
                        ui.label(
                            RichText::new(self.page.description())
                                .size(13.0)
                                .color(MUTED),
                        );
                    });
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        ui.label(
                            RichText::new("HYPRLAND  /  DESKTOP")
                                .size(10.0)
                                .color(MUTED),
                        );
                    });
                });
                ui.add_space(24.0);
                ui.separator();
                ui.add_space(24.0);

                egui::ScrollArea::vertical().show(ui, |ui| match self.page {
                    Page::General => self.draw_general(ui),
                    Page::Appearance => self.draw_appearance(ui),
                    Page::Input => self.draw_input(ui),
                    Page::Config => self.draw_config(ui),
                });
            });
    }
}

fn config_path() -> PathBuf {
    env::var_os("HOME")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."))
        .join(".config/hypr/hyprland.conf")
}

fn read_value<'a>(config: &'a str, section: &str, key: &str) -> Option<&'a str> {
    let (start, end) = section_bounds_path(config, section)?;
    let lines: Vec<&str> = config.lines().collect();
    let mut depth = 1_i32;
    for line in lines.iter().take(end).skip(start + 1) {
        if depth == 1
            && let Some((name, value)) = directive(line)
            && name == key
        {
            return Some(value);
        }
        depth += brace_delta(line);
    }
    None
}

fn read_bool(config: &str, section: &str, key: &str) -> Option<bool> {
    match read_value(config, section, key)?
        .to_ascii_lowercase()
        .as_str()
    {
        "true" | "1" | "yes" => Some(true),
        "false" | "0" | "no" => Some(false),
        _ => None,
    }
}

fn directive(line: &str) -> Option<(&str, &str)> {
    let content = line.split('#').next()?.trim();
    let (key, value) = content.split_once('=')?;
    Some((key.trim(), value.trim()))
}

fn section_bounds_path(config: &str, path: &str) -> Option<(usize, usize)> {
    let lines: Vec<String> = config.lines().map(str::to_owned).collect();
    let mut bounds = None;
    for section in path.split('.') {
        bounds = Some(find_section_bounds(&lines, section, bounds)?);
    }
    bounds
}

fn find_section_bounds(
    lines: &[String],
    section: &str,
    parent: Option<(usize, usize)>,
) -> Option<(usize, usize)> {
    let (first, last, target_depth) = match parent {
        Some((start, end)) => (start + 1, end, 1),
        None => (0, lines.len(), 0),
    };
    let mut depth = target_depth;
    let mut index = first;
    let mut found = None;
    while index < last {
        if depth == target_depth && section_header(&lines[index]) == Some(section) {
            let start = index;
            let mut block_depth = brace_delta(&lines[index]);
            index += 1;
            while index < last && block_depth > 0 {
                block_depth += brace_delta(&lines[index]);
                index += 1;
            }
            if block_depth == 0 {
                found = Some((start, index - 1));
            }
        } else {
            depth += brace_delta(&lines[index]);
            index += 1;
        }
    }
    found
}

fn section_header(line: &str) -> Option<&str> {
    line.split('#')
        .next()?
        .trim()
        .strip_suffix('{')
        .map(str::trim)
}

fn brace_delta(line: &str) -> i32 {
    let code = line.split('#').next().unwrap_or_default();
    code.chars().fold(0, |depth, character| match character {
        '{' => depth + 1,
        '}' => depth - 1,
        _ => depth,
    })
}

fn upsert_directive(config: &str, section: &str, key: &str, value: &str) -> String {
    let mut lines: Vec<String> = config.lines().map(str::to_owned).collect();
    let mut parent = None;
    let mut bounds = None;
    let path: Vec<&str> = section.split('.').collect();
    for (depth, part) in path.iter().enumerate() {
        bounds = find_section_bounds(&lines, part, parent);
        if bounds.is_none() {
            match parent {
                Some((parent_start, parent_end)) => {
                    let indent = lines[parent_start]
                        .chars()
                        .take_while(|character| character.is_whitespace())
                        .collect::<String>()
                        + "    ";
                    lines.splice(
                        parent_end..parent_end,
                        [format!("{indent}{part} {{"), format!("{indent}}}")],
                    );
                    bounds = Some((parent_end, parent_end + 1));
                }
                None => {
                    if !lines.is_empty() && !lines.last().is_some_and(String::is_empty) {
                        lines.push(String::new());
                    }
                    let start = lines.len();
                    lines.extend([format!("{part} {{"), "}".to_owned()]);
                    bounds = Some((start, start + 1));
                }
            }
        }
        parent = bounds;
        if depth + 1 == path.len() {
            break;
        }
    }

    let (start, end) = bounds.expect("section path always has at least one component");
    let mut nesting_depth = 1_i32;
    let mut found = None;
    for (index, line) in lines.iter().enumerate().take(end).skip(start + 1) {
        if nesting_depth == 1 && directive(line).is_some_and(|(name, _)| name == key) {
            found = Some(index);
        }
        nesting_depth += brace_delta(line);
    }
    if let Some(index) = found {
        let old = &lines[index];
        let indent = &old[..old.len() - old.trim_start().len()];
        let comment = old.find('#').map(|position| {
            let spacing = old[..position]
                .chars()
                .rev()
                .take_while(|character| character.is_whitespace())
                .collect::<String>()
                .chars()
                .rev()
                .collect::<String>();
            format!("{spacing}{}", &old[position..])
        });
        lines[index] = format!("{indent}{key} = {value}{}", comment.unwrap_or_default());
    } else {
        let indent = lines[start]
            .chars()
            .take_while(|character| character.is_whitespace())
            .collect::<String>()
            + "    ";
        lines.insert(end, format!("{indent}{key} = {value}"));
    }

    let mut output = lines.join("\n");
    if config.ends_with('\n') || config.is_empty() {
        output.push('\n');
    }
    output
}

fn atomic_write(path: &Path, contents: &[u8]) -> std::io::Result<()> {
    let parent = path.parent().expect("config path always has a parent");
    fs::create_dir_all(parent)?;
    let temporary_path = path.with_extension("conf.tmp");
    fs::write(&temporary_path, contents)?;
    fs::rename(temporary_path, path)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn managed_directives_are_updated_without_losing_custom_config() {
        let config = "# personal config\n\nsource = ~/.config/hypr/theme.conf\n\ngeneral {\n    gaps_in = 3 # keep this note\n    border_size = 1\n}\n\nbind = SUPER, Q, killactive\n";
        let mut settings = Settings::from_config(config);
        settings.gaps_in = 9;
        settings.gaps_out = 14;
        let updated = settings.write_to(config);

        assert!(updated.contains("gaps_in = 9 # keep this note"));
        assert!(updated.contains("source = ~/.config/hypr/theme.conf"));
        assert!(updated.contains("bind = SUPER, Q, killactive"));
        assert!(updated.contains("gaps_out = 14"));
    }

    #[test]
    fn values_inside_nested_sections_are_not_mistaken_for_directives() {
        let config = "decoration {\n  blur {\n    enabled = false\n  }\n  rounding = 7\n}\n";
        assert_eq!(read_value(config, "decoration", "rounding"), Some("7"));
        assert_eq!(read_bool(config, "decoration.blur", "enabled"), Some(false));
    }

    #[test]
    fn missing_sections_are_appended_without_dropping_existing_content() {
        let config = "source = ./local.conf";
        let updated = upsert_directive(config, "input", "kb_layout", "us");
        assert!(updated.starts_with("source = ./local.conf\n"));
        assert!(updated.contains("input {\n    kb_layout = us\n}"));
    }

    #[test]
    fn missing_nested_sections_are_created_inside_the_parent() {
        let config = "decoration {\n  rounding = 6\n}\n";
        let updated = upsert_directive(config, "decoration.blur", "enabled", "true");
        assert!(updated.contains(
            "decoration {\n  rounding = 6\n    blur {\n        enabled = true\n    }\n}\n"
        ));
        assert!(!updated.contains("\nblur {\n"));
    }
}
