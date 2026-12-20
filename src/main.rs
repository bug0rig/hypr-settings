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
            Self::Config => "Lua modules",
        }
    }

    fn description(self) -> &'static str {
        match self {
            Self::General => "Tune window behavior, gaps, borders, and layout.",
            Self::Appearance => "Adjust corner shape, opacity, and blur effects.",
            Self::Input => "Set keyboard layout and pointer behavior.",
            Self::Config => "Browse and edit the Lua modules in your Hyprland config directory.",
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
    fn from_lua(config: &str) -> Self {
        let mut settings = Self::default();
        settings.overlay_lua(config);
        settings
    }

    fn overlay_lua(&mut self, config: &str) {
        if let Some(value) =
            read_lua_value(config, &["general"], "gaps_in").and_then(|value| value.parse().ok())
        {
            self.gaps_in = value;
        }
        if let Some(value) =
            read_lua_value(config, &["general"], "gaps_out").and_then(|value| value.parse().ok())
        {
            self.gaps_out = value;
        }
        if let Some(value) =
            read_lua_value(config, &["general"], "border_size").and_then(|value| value.parse().ok())
        {
            self.border_size = value;
        }
        if let Some(value) = read_lua_bool(config, &["general"], "resize_on_border") {
            self.resize_on_border = value;
        }
        if let Some(value) = read_lua_string(config, &["general"], "layout") {
            self.layout = value.to_owned();
        }
        if let Some(value) =
            read_lua_value(config, &["decoration"], "rounding").and_then(|value| value.parse().ok())
        {
            self.rounding = value;
        }
        if let Some(value) = read_lua_value(config, &["decoration"], "active_opacity")
            .and_then(|value| value.parse().ok())
        {
            self.active_opacity = value;
        }
        if let Some(value) = read_lua_value(config, &["decoration"], "inactive_opacity")
            .and_then(|value| value.parse().ok())
        {
            self.inactive_opacity = value;
        }
        if let Some(value) = read_lua_bool(config, &["decoration", "blur"], "enabled") {
            self.blur_enabled = value;
        }
        if let Some(value) = read_lua_value(config, &["decoration", "blur"], "size")
            .and_then(|value| value.parse().ok())
        {
            self.blur_size = value;
        }
        if let Some(value) = read_lua_value(config, &["decoration", "blur"], "passes")
            .and_then(|value| value.parse().ok())
        {
            self.blur_passes = value;
        }
        if let Some(value) = read_lua_string(config, &["input"], "kb_layout") {
            self.keyboard_layout = value.to_owned();
        }
        if let Some(value) =
            read_lua_value(config, &["input"], "sensitivity").and_then(|value| value.parse().ok())
        {
            self.sensitivity = value;
        }
        if let Some(value) =
            read_lua_value(config, &["input"], "follow_mouse").and_then(|value| value.parse().ok())
        {
            self.follow_mouse = value;
        }
        if let Some(value) = read_lua_bool(config, &["input"], "numlock_by_default") {
            self.numlock_by_default = value;
        }
    }

    fn to_lua(&self) -> String {
        format!(
            "-- Managed by Hypr Settings. Edit other modules for custom configuration.\n\
             hl.config({{\n\
             \x20   general = {{\n\
             \x20       gaps_in = {},\n\
             \x20       gaps_out = {},\n\
             \x20       border_size = {},\n\
             \x20       resize_on_border = {},\n\
             \x20       layout = {},\n\
             \x20   }},\n\
             \x20   decoration = {{\n\
             \x20       rounding = {},\n\
             \x20       active_opacity = {:.2},\n\
             \x20       inactive_opacity = {:.2},\n\
             \x20       blur = {{\n\
             \x20           enabled = {},\n\
             \x20           size = {},\n\
             \x20           passes = {},\n\
             \x20       }},\n\
             \x20   }},\n\
             \x20   input = {{\n\
             \x20       kb_layout = {},\n\
             \x20       sensitivity = {:.2},\n\
             \x20       follow_mouse = {},\n\
             \x20       numlock_by_default = {},\n\
             \x20   }},\n\
             }})\n",
            self.gaps_in,
            self.gaps_out,
            self.border_size,
            self.resize_on_border,
            lua_quote(&self.layout),
            self.rounding,
            self.active_opacity,
            self.inactive_opacity,
            self.blur_enabled,
            self.blur_size,
            self.blur_passes,
            lua_quote(&self.keyboard_layout),
            self.sensitivity,
            self.follow_mouse,
            self.numlock_by_default,
        )
    }
}

struct HyprSettingsApp {
    page: Page,
    settings: Settings,
    config_text: String,
    config_path: PathBuf,
    config_dir: PathBuf,
    entry_path: PathBuf,
    config_files: Vec<PathBuf>,
    selected_file: PathBuf,
    editor_dirty: bool,
    new_file_name: String,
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

        let config_dir = config_dir();
        let config_path = config_dir.join("hypr-settings.lua");
        let entry_path = config_dir.join("hyprland.lua");
        let (settings_lua, settings_error) = match fs::read_to_string(&config_path) {
            Ok(lua) => (lua, None),
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => (String::new(), None),
            Err(error) => (
                String::new(),
                Some(format!("Could not read settings module: {error}")),
            ),
        };
        let (config_files, scan_error) = match discover_lua_files(&config_dir) {
            Ok(files) => (files, None),
            Err(error) => (
                Vec::new(),
                Some(format!("Could not list Lua modules: {error}")),
            ),
        };
        let (settings, module_error) = if settings_lua.is_empty() {
            match load_settings_from_modules(&config_files, &config_path) {
                Ok(settings) => (settings, None),
                Err(error) => (
                    Settings::default(),
                    Some(format!("Could not read Hyprland Lua modules: {error}")),
                ),
            }
        } else {
            (Settings::from_lua(&settings_lua), None)
        };
        let selected_file = config_files
            .iter()
            .find(|path| **path != config_path)
            .cloned()
            .unwrap_or_else(|| entry_path.clone());
        let (editor_text, mut message, mut message_is_error) =
            match fs::read_to_string(&selected_file) {
                Ok(text) => (text, "Loaded Hyprland Lua configuration".to_owned(), false),
                Err(error) if error.kind() == std::io::ErrorKind::NotFound => (
                    String::new(),
                    "Ready to create hyprland.lua and a settings module".to_owned(),
                    false,
                ),
                Err(error) => (
                    String::new(),
                    format!("Could not read Lua config: {error}"),
                    true,
                ),
            };
        if let Some(error) = settings_error.or(scan_error).or(module_error) {
            message = error;
            message_is_error = true;
        }
        Self {
            page: Page::General,
            settings,
            config_text: editor_text,
            config_path,
            config_dir,
            entry_path,
            config_files,
            selected_file,
            editor_dirty: false,
            new_file_name: String::new(),
            dirty: false,
            message,
            message_is_error,
        }
    }

    fn save(&mut self) {
        let settings_lua = self.settings.to_lua();
        let result = (|| {
            if self.editor_dirty && self.selected_file != self.config_path {
                atomic_write(&self.selected_file, self.config_text.as_bytes())?;
            }
            atomic_write(&self.config_path, settings_lua.as_bytes())?;
            ensure_module_loaded(&self.entry_path)?;
            Ok::<(), std::io::Error>(())
        })();
        match result {
            Ok(()) => {
                self.editor_dirty = false;
                self.dirty = false;
                for path in [&self.config_path, &self.entry_path] {
                    if !self.config_files.contains(path) {
                        self.config_files.push(path.clone());
                    }
                }
                self.config_files.sort();
                let refresh_error = if self.selected_file == self.entry_path {
                    match fs::read_to_string(&self.entry_path) {
                        Ok(text) => {
                            self.config_text = text;
                            None
                        }
                        Err(error) => Some(error),
                    }
                } else {
                    None
                };
                if let Some(error) = refresh_error {
                    self.message = format!("Saved, but could not reload entry config: {error}");
                    self.message_is_error = true;
                } else {
                    self.message = "Saved Lua settings and module".to_owned();
                    self.message_is_error = false;
                }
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
                ui.label(
                    RichText::new("Lua config directory")
                        .size(11.0)
                        .color(MUTED),
                );
                ui.label(
                    RichText::new(self.config_dir.display().to_string())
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
                        for layout in ["dwindle", "master", "scrolling", "monocle"] {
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
                        1 => "Always",
                        2 => "Detached from keyboard",
                        3 => "Fully separate focus",
                        _ => "Always",
                    })
                    .show_ui(ui, |ui| {
                        for (value, label) in [
                            (0, "Disabled"),
                            (1, "Always"),
                            (2, "Detached from keyboard"),
                            (3, "Fully separate focus"),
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
            ui.label(RichText::new("Lua modules").strong());
            egui::ComboBox::from_id_salt("config_file")
                .selected_text(
                    self.selected_file
                        .strip_prefix(&self.config_dir)
                        .unwrap_or(&self.selected_file)
                        .display()
                        .to_string(),
                )
                .show_ui(ui, |ui| {
                    for path in self
                        .config_files
                        .iter()
                        .filter(|path| **path != self.config_path)
                    {
                        let label = path
                            .strip_prefix(&self.config_dir)
                            .unwrap_or(path)
                            .display()
                            .to_string();
                        if ui
                            .selectable_label(*path == self.selected_file, label)
                            .clicked()
                        {
                            if self.editor_dirty {
                                self.message =
                                    "Save or reload this module before switching files".to_owned();
                                self.message_is_error = true;
                            } else {
                                self.selected_file = path.clone();
                                match fs::read_to_string(path) {
                                    Ok(text) => {
                                        self.config_text = text;
                                        self.editor_dirty = false;
                                    }
                                    Err(error) => {
                                        self.message =
                                            format!("Could not read Lua module: {error}");
                                        self.message_is_error = true;
                                    }
                                }
                            }
                        }
                    }
                });
            if ui.button("Load form values").clicked() {
                match fs::read_to_string(&self.config_path) {
                    Ok(lua) => {
                        self.settings = Settings::from_lua(&lua);
                        self.dirty = true;
                        self.message = "Loaded values from hypr-settings.lua".to_owned();
                        self.message_is_error = false;
                    }
                    Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                        self.message = "No saved settings module yet".to_owned();
                        self.message_is_error = true;
                    }
                    Err(error) => {
                        self.message = format!("Could not read settings module: {error}");
                        self.message_is_error = true;
                    }
                }
            }
        });
        ui.add_space(6.0);
        ui.label(
            RichText::new(
                "Edit any Lua module. Form settings are saved separately in hypr-settings.lua.",
            )
            .size(12.0)
            .color(MUTED),
        );
        ui.add_space(10.0);
        ui.horizontal(|ui| {
            ui.label("New module");
            ui.add(
                egui::TextEdit::singleline(&mut self.new_file_name)
                    .desired_width(200.0)
                    .hint_text("e.g. monitors.lua"),
            );
            if ui
                .add_enabled(!self.editor_dirty, egui::Button::new("Create"))
                .clicked()
            {
                match create_lua_module(&self.config_dir, &self.new_file_name) {
                    Ok(path) => {
                        self.config_files.push(path.clone());
                        self.config_files.sort();
                        self.selected_file = path;
                        self.config_text.clear();
                        self.new_file_name.clear();
                        self.editor_dirty = true;
                        self.dirty = true;
                        self.message =
                            "Created a Lua module; add require(...) to load it".to_owned();
                        self.message_is_error = false;
                    }
                    Err(error) => {
                        self.message = format!("Could not create Lua module: {error}");
                        self.message_is_error = true;
                    }
                }
            }
        });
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
            {
                let changed = ui.add(editor).changed();
                if changed {
                    self.editor_dirty = true;
                }
                changed
            },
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
                            self.dirty
                                || self.editor_dirty
                                || !self.config_path.exists()
                                || !self.entry_path.exists(),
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
                                Ok(lua) => self.settings = Settings::from_lua(&lua),
                                Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                                    self.settings = Settings::default()
                                }
                                Err(error) => {
                                    self.message =
                                        format!("Could not reload settings module: {error}");
                                    self.message_is_error = true;
                                }
                            }
                            match fs::read_to_string(&self.selected_file) {
                                Ok(text) => {
                                    self.config_text = text;
                                    self.editor_dirty = false;
                                    self.dirty = false;
                                    self.message = "Reloaded Lua configuration".to_owned();
                                    self.message_is_error = false;
                                }
                                Err(error) => {
                                    self.message = format!("Could not reload Lua module: {error}");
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

fn config_dir() -> PathBuf {
    env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .or_else(|| env::var_os("HOME").map(|home| PathBuf::from(home).join(".config")))
        .unwrap_or_else(|| PathBuf::from(".config"))
        .join("hypr")
}

fn lua_quote(value: &str) -> String {
    format!(
        "\"{}\"",
        value
            .replace('\\', "\\\\")
            .replace('"', "\\\"")
            .replace('\n', "\\n")
    )
}

fn read_lua_string<'a>(config: &'a str, section: &[&str], key: &str) -> Option<&'a str> {
    let value = read_lua_value(config, section, key)?;
    let quote = value.chars().next()?;
    if quote != '"' && quote != '\'' {
        return None;
    }
    value.strip_prefix(quote)?.strip_suffix(quote)
}

fn read_lua_bool(config: &str, section: &[&str], key: &str) -> Option<bool> {
    match read_lua_value(config, section, key)? {
        "true" => Some(true),
        "false" => Some(false),
        _ => None,
    }
}

fn read_lua_value<'a>(config: &'a str, section: &[&str], key: &str) -> Option<&'a str> {
    let lines: Vec<&str> = config.lines().collect();
    let mut bounds = None;
    for name in section {
        bounds = Some(lua_table_bounds(&lines, name, bounds)?);
    }
    let (start, end) = bounds?;
    let mut depth = 1_i32;
    for line in lines.iter().take(end).skip(start + 1) {
        let code = line.split("--").next()?.trim();
        if depth == 1
            && let Some((name, value)) = code.split_once('=')
            && name.trim() == key
        {
            return Some(value.trim().trim_end_matches(',').trim());
        }
        depth += lua_brace_delta(line);
    }
    None
}

fn lua_table_bounds(
    lines: &[&str],
    name: &str,
    parent: Option<(usize, usize)>,
) -> Option<(usize, usize)> {
    let (first, last, target_depth) = match parent {
        Some((start, end)) => (start + 1, end, 1),
        None => (0, lines.len(), -1),
    };
    let mut depth = target_depth;
    let mut index = first;
    let mut found = None;
    while index < last {
        let code = lines[index].split("--").next()?.trim();
        if (target_depth < 0 || depth == target_depth)
            && code
                .strip_prefix(name)
                .is_some_and(|remainder| remainder.trim_start().starts_with("= {"))
        {
            let start = index;
            let mut table_depth = lua_brace_delta(lines[index]);
            index += 1;
            while index < last && table_depth > 0 {
                table_depth += lua_brace_delta(lines[index]);
                index += 1;
            }
            if table_depth == 0 {
                found = Some((start, index - 1));
                continue;
            }
            return found;
        }
        depth += lua_brace_delta(lines[index]);
        index += 1;
    }
    found
}

fn lua_brace_delta(line: &str) -> i32 {
    let mut depth = 0;
    let mut quote = None;
    let mut escaped = false;
    for character in line.chars() {
        if let Some(active_quote) = quote {
            if escaped {
                escaped = false;
            } else if character == '\\' {
                escaped = true;
            } else if character == active_quote {
                quote = None;
            }
            continue;
        }
        if character == '-' {
            break;
        }
        match character {
            '"' | '\'' => quote = Some(character),
            '{' => depth += 1,
            '}' => depth -= 1,
            _ => {}
        }
    }
    depth
}

fn discover_lua_files(root: &Path) -> std::io::Result<Vec<PathBuf>> {
    fn visit(directory: &Path, files: &mut Vec<PathBuf>) -> std::io::Result<()> {
        if !directory.exists() {
            return Ok(());
        }
        for entry in fs::read_dir(directory)? {
            let entry = entry?;
            let file_type = entry.file_type()?;
            if file_type.is_dir() {
                visit(&entry.path(), files)?;
            } else if file_type.is_file()
                && entry
                    .path()
                    .extension()
                    .is_some_and(|extension| extension == "lua")
            {
                files.push(entry.path());
            }
        }
        Ok(())
    }

    let mut files = Vec::new();
    visit(root, &mut files)?;
    files.sort();
    Ok(files)
}

fn load_settings_from_modules(files: &[PathBuf], managed_path: &Path) -> std::io::Result<Settings> {
    let mut settings = Settings::default();
    for path in files.iter().filter(|path| **path != managed_path) {
        settings.overlay_lua(&fs::read_to_string(path)?);
    }
    Ok(settings)
}

fn ensure_module_loaded(entry_path: &Path) -> std::io::Result<()> {
    let mut config = match fs::read_to_string(entry_path) {
        Ok(config) => config,
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => String::new(),
        Err(error) => return Err(error),
    };
    if config.lines().any(|line| {
        let line = line.trim();
        !line.starts_with("--")
            && (line.contains("require(\"hypr-settings\")")
                || line.contains("require('hypr-settings')"))
    }) {
        return Ok(());
    }
    if !config.is_empty() && !config.ends_with('\n') {
        config.push('\n');
    }
    config.push_str("\n-- Hypr Settings managed module\nrequire(\"hypr-settings\")\n");
    atomic_write(entry_path, config.as_bytes())
}

fn create_lua_module(root: &Path, name: &str) -> std::io::Result<PathBuf> {
    let name = name.trim();
    let file_name = Path::new(name);
    if name.is_empty()
        || file_name.components().count() != 1
        || file_name.file_name().and_then(|name| name.to_str()) != Some(name)
        || file_name
            .extension()
            .is_none_or(|extension| extension != "lua")
        || name == "hypr-settings.lua"
    {
        return Err(std::io::Error::new(
            std::io::ErrorKind::InvalidInput,
            "enter a simple .lua filename (hypr-settings.lua is reserved)",
        ));
    }
    fs::create_dir_all(root)?;
    let path = root.join(name);
    fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&path)?;
    Ok(path)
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
    fn settings_round_trip_through_native_hyprland_lua() {
        let settings = Settings {
            gaps_in: 9,
            gaps_out: 14,
            blur_enabled: false,
            keyboard_layout: "us,ru".to_owned(),
            ..Settings::default()
        };

        let lua = settings.to_lua();
        let parsed = Settings::from_lua(&lua);

        assert_eq!(parsed.gaps_in, 9);
        assert_eq!(parsed.gaps_out, 14);
        assert!(!parsed.blur_enabled);
        assert_eq!(parsed.keyboard_layout, "us,ru");
    }

    #[test]
    fn lua_settings_are_read_from_nested_tables_and_ignore_comments() {
        let lua = r#"
hl.config({
    decoration = {
        rounding = 7,
        blur = {
            enabled = false, -- keep disabled
        },
    },
})
"#;
        assert_eq!(read_lua_value(lua, &["decoration"], "rounding"), Some("7"));
        assert_eq!(
            read_lua_bool(lua, &["decoration", "blur"], "enabled"),
            Some(false)
        );
    }

    #[test]
    fn last_config_invocation_and_module_override_are_used() {
        let earlier = "hl.config({\n    general = {\n        gaps_in = 3,\n    },\n})\nhl.config({\n    general = {\n        gaps_in = 11,\n    },\n})\n";
        assert_eq!(read_lua_value(earlier, &["general"], "gaps_in"), Some("11"));

        let dir =
            std::env::temp_dir().join(format!("hypr-settings-overlay-{}", std::process::id()));
        fs::create_dir_all(&dir).unwrap();
        let main = dir.join("hyprland.lua");
        let module = dir.join("settings.lua");
        fs::write(&main, earlier).unwrap();
        fs::write(
            &module,
            "hl.config({\n    general = {\n        gaps_in = 15,\n    },\n})\n",
        )
        .unwrap();
        let settings =
            load_settings_from_modules(&[main, module], &dir.join("managed.lua")).unwrap();
        assert_eq!(settings.gaps_in, 15);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn module_loading_is_added_once_and_existing_configuration_is_preserved() {
        let dir = std::env::temp_dir().join(format!(
            "hypr-settings-test-{}-{}",
            std::process::id(),
            std::thread::current().name().unwrap_or("test")
        ));
        fs::create_dir_all(&dir).unwrap();
        let entry = dir.join("hyprland.lua");
        fs::write(&entry, "hl.config({ general = { gaps_in = 6 } })\n").unwrap();

        ensure_module_loaded(&entry).unwrap();
        ensure_module_loaded(&entry).unwrap();
        let contents = fs::read_to_string(&entry).unwrap();
        assert_eq!(contents.matches("require(\"hypr-settings\")").count(), 1);
        assert!(contents.starts_with("hl.config"));
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn discovers_multiple_lua_modules_recursively() {
        let dir =
            std::env::temp_dir().join(format!("hypr-settings-modules-{}", std::process::id()));
        fs::create_dir_all(dir.join("devices")).unwrap();
        fs::write(dir.join("hyprland.lua"), "").unwrap();
        fs::write(dir.join("devices/input.lua"), "").unwrap();
        fs::write(dir.join("ignored.conf"), "").unwrap();

        let files = discover_lua_files(&dir).unwrap();
        assert_eq!(files.len(), 2);
        assert!(files.iter().any(|path| path.ends_with("hyprland.lua")));
        assert!(files.iter().any(|path| path.ends_with("input.lua")));
        fs::remove_dir_all(dir).unwrap();
    }
}
