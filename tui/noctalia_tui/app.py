"""TUI para configurar Noctalia e Umbriel sem editar TOML na mão."""

from __future__ import annotations

import os
import subprocess
from typing import Any, Callable, Iterable

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    ListItem,
    ListView,
    Select,
    Static,
    Switch,
)

from .backend import BackendError, Store

ChangeCallback = Callable[[Any], None]
PressCallback = Callable[[], None]


def _pick_float(value: Any, options: list[float]) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return options[0]
    return min(options, key=lambda item: abs(item - number))


def _format_value(value: Any) -> str:
    if isinstance(value, bool):
        return "sim" if value else "não"
    return str(value)


class Panel(VerticalScroll):
    TITLE = ""
    HELP = ""

    def __init__(self, store: Store) -> None:
        super().__init__()
        self.store = store

    # ------------------------------------------------------------- helpers
    def compose(self) -> ComposeResult:
        yield Static(self.TITLE, classes="panel-title")
        if self.HELP:
            yield Static(self.HELP, classes="panel-help")
        yield from self.build()

    def build(self) -> Iterable[Any]:
        return []

    def field(self, label: str, widget: Any, hint: str | None = None) -> Vertical:
        row = Horizontal(
            Label(label, classes="field-label"),
            widget,
            classes="row",
        )
        parts: list[Any] = [row]
        if hint:
            parts.append(Static(hint, classes="hint"))
        return Vertical(*parts, classes="field")

    def select(
        self,
        widget_id: str,
        label: str,
        options: list[tuple[str, Any]],
        value: Any,
        callback: ChangeCallback,
        hint: str | None = None,
    ) -> Vertical:
        values = [option_value for _, option_value in options]
        if value not in values:
            options = [(f"{value} (atual)", value), *options]
        widget = Select(options, value=value, allow_blank=False, id=widget_id)
        widget._tui_on_change = callback  # type: ignore[attr-defined]
        widget._tui_current = value  # type: ignore[attr-defined]
        return self.field(label, widget, hint)

    def switch(
        self,
        widget_id: str,
        label: str,
        value: bool,
        callback: ChangeCallback,
        hint: str | None = None,
        disabled: bool = False,
    ) -> Vertical:
        widget = Switch(value=bool(value), id=widget_id, disabled=disabled)
        widget._tui_on_change = callback  # type: ignore[attr-defined]
        widget._tui_current = bool(value)  # type: ignore[attr-defined]
        return self.field(label, widget, hint)

    def text(
        self,
        widget_id: str,
        label: str,
        value: str,
        callback: ChangeCallback,
        hint: str | None = None,
        button_label: str = "Aplicar",
    ) -> Vertical:
        widget = Input(value=value, id=widget_id)
        widget._tui_on_submit = callback  # type: ignore[attr-defined]

        def submit() -> None:
            callback(widget.value)

        button = Button(button_label, id=f"{widget_id}-apply")
        button._tui_on_press = submit  # type: ignore[attr-defined]
        row = Horizontal(
            Label(label, classes="field-label"),
            widget,
            button,
            classes="row",
        )
        parts: list[Any] = [row]
        if hint:
            parts.append(Static(hint, classes="hint"))
        return Vertical(*parts, classes="field")

    def button(
        self,
        widget_id: str,
        label: str,
        callback: PressCallback,
        variant: str = "default",
        disabled: bool = False,
    ) -> Button:
        button = Button(label, id=widget_id, variant=variant, disabled=disabled)
        button._tui_on_press = callback  # type: ignore[attr-defined]
        return button

    def buttons(self, *items: Button) -> Horizontal:
        return Horizontal(*items, classes="actions")

    # ---------------------------------------------------------------- apply
    def apply(self, action: Callable[[], Any], success: str) -> None:
        self.app.apply(action, success)

    def save_noctalia(self, path: str, value: Any, message: str | None = None) -> None:
        self.apply(
            lambda: self.store.noctalia_set(path, value),
            message or f"{path} atualizado",
        )

    def save_umbriel(
        self, relative: str, path: str, value: Any, message: str | None = None
    ) -> None:
        self.apply(
            lambda: self.store.umbriel_set(relative, path, value),
            message or f"{path} atualizado",
        )


# ---------------------------------------------------------------------------
# Tema
# ---------------------------------------------------------------------------
class ThemePanel(Panel):
    TITLE = "Tema & aparência"
    HELP = (
        "Modo claro/escuro, paleta de cores, tema compartilhado com os apps "
        "e escala da interface. Com o Noctalia rodando, as mudanças aparecem "
        "na hora."
    )

    def build(self) -> Iterable[Any]:
        store = self.store
        online = store.noctalia.available()
        mode = str(store.noctalia_get("theme.mode", "dark"))
        resolved = store.noctalia.theme_resolved()
        source, palette = store.noctalia.current_palette()
        palettes = store.noctalia.palettes()

        mode_options = [
            ("Escuro", "dark"),
            ("Claro", "light"),
            ("Automático (pelo horário)", "auto"),
        ]
        yield self.select(
            "theme-mode",
            "Modo do tema",
            mode_options,
            mode if mode in {"dark", "light", "auto"} else "dark",
            lambda value: self.apply(
                lambda: store.set_theme_mode(str(value)), f"tema: {value}"
            ),
            hint=f"Modo resolvido agora: {resolved}",
        )

        palette_options: list[tuple[str, Any]] = []
        for group in ("custom", "community", "builtin"):
            for name in palettes[group]:
                palette_options.append((f"{group} · {name}", f"{group}:{name}"))
        current = f"{source}:{palette}"
        yield self.select(
            "theme-palette",
            "Paleta",
            palette_options,
            current,
            lambda value: self.apply(
                lambda: store.set_palette(*str(value).split(":", 1)),
                f"paleta: {value}",
            ),
            hint="custom = suas paletas · community = baixadas · builtin = embutidas",
        )

        shared = store.noctalia.shared_theme_enabled()
        missing = store.noctalia.shared_theme_missing()
        if shared:
            shared_hint = (
                "Qt, KDE (KColorScheme) e GTK 3/4 seguem a paleta do Noctalia."
            )
        elif missing:
            shared_hint = (
                "Parcial: faltam "
                + ", ".join(missing)
                + " em theme.templates.builtin_ids."
            )
        else:
            shared_hint = (
                "Desligado: a paleta vale só para o shell; os apps mantêm o tema "
                "próprio."
            )
        yield self.switch(
            "theme-shared",
            "Tema compartilhado (apps)",
            shared,
            lambda value: self.apply(
                lambda: store.set_shared_theme(bool(value)),
                "tema compartilhado " + ("ligado" if value else "desligado"),
            ),
            hint=shared_hint,
        )

        scale_options = [0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.75, 2.0]
        scale = _pick_float(store.noctalia_get("accessibility.ui_scale", 1.0), scale_options)
        yield self.select(
            "theme-scale",
            "Escala da interface",
            [(f"{item:g}×", item) for item in scale_options],
            scale,
            lambda value: self.save_noctalia(
                "accessibility.ui_scale", float(value), f"escala: {value:g}×"
            ),
            hint="Aumenta barra, painéis e OSD do Noctalia (não muda fontes dos apps).",
        )

        templates = self.button(
            "theme-templates",
            "Reaplicar tema em Qt/GTK/KDE/Umbriel",
            lambda: self.apply(
                lambda: store.noctalia_action("templates-apply"),
                "templates reaplicados",
            ),
            variant="primary",
            disabled=not online,
        )
        reload_button = self.button(
            "theme-reload",
            "Recarregar config",
            lambda: self.apply(
                lambda: store.noctalia_action("config-reload"),
                "config do Noctalia recarregada",
            ),
            disabled=not online,
        )
        yield self.buttons(templates, reload_button)

        if not online:
            yield Static(
                "Noctalia não está rodando: as alterações vão para "
                f"{store.noctalia.settings_file} e valem no próximo login.",
                classes="note",
            )


# ---------------------------------------------------------------------------
# Barra
# ---------------------------------------------------------------------------
class BarPanel(Panel):
    TITLE = "Barra"
    HELP = (
        "Posição, tamanho e comportamento da barra do Noctalia. "
        "Para 1920×1080, topo com 35 px é o ajuste recomendado."
    )

    def build(self) -> Iterable[Any]:
        store = self.store
        online = store.noctalia.available()
        get = store.noctalia_get

        position = str(get("bar.default.position", "top"))
        yield self.select(
            "bar-position",
            "Posição",
            [
                ("Topo", "top"),
                ("Rodapé", "bottom"),
                ("Esquerda", "left"),
                ("Direita", "right"),
            ],
            position,
            lambda value: self.save_noctalia(
                "bar.default.position", value, f"barra: {value}"
            ),
        )

        thickness_options = [25, 30, 35, 40, 45, 50, 60, 70]
        thickness = int(get("bar.default.thickness", 35))
        if thickness not in thickness_options:
            thickness_options.append(thickness)
            thickness_options.sort()
        yield self.select(
            "bar-thickness",
            "Espessura",
            [(f"{item} px", item) for item in thickness_options],
            thickness,
            lambda value: self.save_noctalia(
                "bar.default.thickness", int(value), f"espessura: {value} px"
            ),
        )

        scale_options = [0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
        scale = _pick_float(get("bar.default.scale", 1.1), scale_options)
        yield self.select(
            "bar-scale",
            "Escala dos widgets",
            [(f"{item:g}×", item) for item in scale_options],
            scale,
            lambda value: self.save_noctalia(
                "bar.default.scale", float(value), f"escala da barra: {value:g}×"
            ),
        )

        yield self.switch(
            "bar-enabled",
            "Barra visível",
            bool(get("bar.default.enabled", True)),
            lambda value: self.save_noctalia(
                "bar.default.enabled", bool(value), "barra " + ("ligada" if value else "desligada")
            ),
        )
        yield self.switch(
            "bar-autohide",
            "Esconder automaticamente",
            bool(get("bar.default.auto_hide", False)),
            lambda value: self.save_noctalia(
                "bar.default.auto_hide", bool(value), "auto-hide atualizado"
            ),
        )
        yield self.switch(
            "bar-blur",
            "Blur atrás da barra",
            bool(get("bar.default.compositor_blur", True)),
            lambda value: self.save_noctalia(
                "bar.default.compositor_blur", bool(value), "blur da barra atualizado"
            ),
            hint="Blur usa a GPU; em Intel integrada, desligue se pesar.",
        )

        toggle = self.button(
            "bar-toggle-now",
            "Mostrar/ocultar agora",
            lambda: self.apply(
                lambda: store.noctalia_action("bar-toggle"), "visibilidade alternada"
            ),
            disabled=not online,
        )
        reload_button = self.button(
            "bar-reload",
            "Recarregar config",
            lambda: self.apply(
                lambda: store.noctalia_action("config-reload"), "config recarregada"
            ),
            disabled=not online,
        )
        yield self.buttons(toggle, reload_button)


# ---------------------------------------------------------------------------
# Papel de parede
# ---------------------------------------------------------------------------
class WallpaperPanel(Panel):
    TITLE = "Papel de parede"
    HELP = (
        "Escolha uma imagem da pasta, digite um caminho ou ajuste o "
        "enquadramento (crop, fit, stretch...)."
    )

    def build(self) -> Iterable[Any]:
        store = self.store
        online = store.noctalia.available()
        current = store.noctalia.wallpaper_path()
        yield Static(f"Atual: {current}", classes="note current-path")

        images = store.noctalia.wallpaper_images()
        options: list[tuple[str, Any]] = [(p.name, str(p)) for p in images]
        if current and current not in {value for _, value in options}:
            options.insert(0, (f"{os.path.basename(current)} (atual)", current))
        if options:
            yield self.select(
                "wp-image",
                "Imagem da pasta",
                options,
                current if current in {value for _, value in options} else options[0][1],
                lambda value: self.apply(
                    lambda: store.set_wallpaper(str(value)),
                    "papel de parede aplicado",
                ),
                hint=f"{len(images)} imagem(ns) em {store.noctalia.wallpaper_dir()}",
            )
        else:
            yield Static(
                "Nenhuma imagem encontrada na pasta configurada.",
                classes="note",
            )

        yield self.text(
            "wp-path",
            "Caminho da imagem",
            current if current != "—" else "",
            lambda value: self.apply(
                lambda: store.set_wallpaper(value.strip()),
                "papel de parede aplicado",
            ),
            hint="Aceita ~ e variáveis de ambiente. O arquivo precisa existir.",
        )

        fill = str(store.noctalia_get("wallpaper.fill_mode", "crop"))
        yield self.select(
            "wp-fill",
            "Enquadramento",
            [
                ("crop — preenche e corta", "crop"),
                ("fit — cabe inteira (barras)", "fit"),
                ("stretch — estica", "stretch"),
                ("center — tamanho original", "center"),
                ("repeat — repetir", "repeat"),
                ("span — uma por monitor", "span"),
            ],
            fill,
            lambda value: self.save_noctalia(
                "wallpaper.fill_mode", value, f"enquadramento: {value}"
            ),
        )

        directory = store.noctalia.wallpaper_dir()
        yield self.text(
            "wp-dir",
            "Pasta de imagens",
            directory,
            lambda value: self.apply(
                lambda: store.noctalia_set("wallpaper.directory", value.strip()),
                "pasta de wallpapers atualizada",
            ),
            button_label="Salvar pasta",
            hint="Usada pelo seletor de wallpapers do Noctalia e por esta TUI.",
        )

        yield self.buttons(
            self.button(
                "wp-refresh",
                "Recarregar lista",
                lambda: self.app.reload_current(),
            ),
            self.button(
                "wp-random",
                "Imagem aleatória",
                lambda: self.apply(store.random_wallpaper, "papel de parede sorteado"),
                disabled=not online,
            ),
        )

        if not online:
            yield Static(
                "Offline: a imagem e o enquadramento são gravados na config e "
                "aplicados quando o Noctalia iniciar.",
                classes="note",
            )


# ---------------------------------------------------------------------------
# Notificações
# ---------------------------------------------------------------------------
class NotificationsPanel(Panel):
    TITLE = "Notificações"
    HELP = "Não perturbe e limpeza do histórico de notificações do Noctalia."

    def build(self) -> Iterable[Any]:
        store = self.store
        online = store.noctalia.available()
        status = store.noctalia.dnd_status()
        yield Static(f"Estado do Não perturbe: {status}", classes="note")

        yield self.switch(
            "notif-dnd",
            "Não perturbe",
            status == "on",
            lambda value: self.apply(
                lambda: store.noctalia.set_dnd(bool(value)),
                "não perturbe " + ("ligado" if value else "desligado"),
            ),
            hint="Bloqueia notificações e o OSD até ser desligado.",
            disabled=not online,
        )

        yield self.buttons(
            self.button(
                "notif-clear-active",
                "Dispensar ativas",
                lambda: self.apply(
                    lambda: store.noctalia_action("notification-clear-active"),
                    "notificações ativas dispensadas",
                ),
                disabled=not online,
            ),
            self.button(
                "notif-clear-history",
                "Limpar histórico",
                lambda: self.apply(
                    lambda: store.noctalia_action("notification-clear-history"),
                    "histórico limpo",
                ),
                variant="warning",
                disabled=not online,
            ),
            self.button(
                "notif-refresh",
                "Atualizar",
                lambda: self.app.reload_current(),
            ),
        )

        if not online:
            yield Static(
                "Essas ações precisam do Noctalia rodando.", classes="note"
            )


# ---------------------------------------------------------------------------
# Umbriel
# ---------------------------------------------------------------------------
UMBRIEL_FIELDS: list[dict[str, Any]] = [
    {
        "key": "layout.mode",
        "file": "config/layout.toml",
        "label": "Layout das janelas",
        "kind": "enum",
        "options": [
            ("stacking — janelas soltas (KDE-like)", "stacking"),
            ("scrolling — tiling em faixa", "scrolling"),
            ("dwindle — tiling binário", "dwindle"),
            ("master — mestre + pilha", "master"),
        ],
        "hint": "Também aplica na área ativa agora; futuras áreas usam o arquivo.",
    },
    {
        "key": "layout.stacking.drop_zones",
        "file": "config/layout.toml",
        "label": "Snap nas bordas",
        "kind": "bool",
        "hint": "Arrastar para borda/canto encaixa a janela (como no KWin).",
    },
    {
        "key": "input.focus.follows_mouse",
        "file": "config/inputs.toml",
        "label": "Foco segue o mouse",
        "kind": "enum",
        "options": [
            ("off — foco no clique (KDE)", "off"),
            ("sloppy — foco ao passar", "sloppy"),
            ("always — foco e levantamento", "always"),
        ],
    },
    {
        "key": "input.touchpad.natural_scroll",
        "file": "config/inputs.toml",
        "label": "Touchpad: scroll natural",
        "kind": "bool",
    },
    {
        "key": "input.keyboard.layout",
        "file": "config/inputs.toml",
        "label": "Layout do teclado",
        "kind": "text",
        "hint": "Ex.: br, us, br,us (lista) — modelos e variantes ficam nos arquivos.",
    },
    {
        "key": "general.mod_key",
        "file": "config/general.toml",
        "label": "Tecla modificadora",
        "kind": "enum",
        "options": [
            ("Super (Windows)", "Super"),
            ("Alt", "Alt"),
            ("Ctrl", "Ctrl"),
            ("Shift", "Shift"),
        ],
    },
    {
        "key": "appearance.border_width",
        "file": "config/appearance.toml",
        "label": "Largura da borda",
        "kind": "enum",
        "options": [(f"{item} px", item) for item in [0, 1, 2, 3, 4, 5, 6]],
    },
    {
        "key": "appearance.corner_radius",
        "file": "config/appearance.toml",
        "label": "Cantos arredondados",
        "kind": "enum",
        "options": [(f"{item} px", item) for item in [0, 2, 4, 6, 8, 10, 12, 16]],
    },
    {
        "key": "appearance.title_bar.mode",
        "file": "config/appearance.toml",
        "label": "Barra de título",
        "kind": "enum",
        "options": [
            ("on — sempre", "on"),
            ("off — nunca", "off"),
            ("forced — força decorção", "forced"),
            ("negotiated — combina com o app", "negotiated"),
        ],
    },
    {
        "key": "appearance.blur.enabled",
        "file": "config/appearance.toml",
        "label": "Blur das janelas",
        "kind": "bool",
        "hint": "Desligue se a GPU integrada engasgar com muitos vidros.",
    },
    {
        "key": "appearance.blur.passes",
        "file": "config/appearance.toml",
        "label": "Passes do blur",
        "kind": "enum",
        "options": [(str(item), item) for item in [0, 1, 2, 3, 4]],
    },
    {
        "key": "animation.enabled",
        "file": "config/animations.toml",
        "label": "Animações",
        "kind": "bool",
    },
    {
        "key": "general.show_cheatsheet",
        "file": "config/general.toml",
        "label": "Cheatsheet no login",
        "kind": "bool",
        "hint": "A tela de atalhos que aparece no primeiro login.",
    },
]


class UmbrielPanel(Panel):
    TITLE = "Umbriel (compositor)"
    HELP = (
        "Ajustes do compositor. Cada mudança é validada por "
        "`umbriel config validate`; se der erro, o arquivo é restaurado."
    )

    def build(self) -> Iterable[Any]:
        store = self.store
        for spec in UMBRIEL_FIELDS:
            key = spec["key"]
            relative = spec["file"]
            current = store.umbriel_get(relative, key, spec.get("default"))
            if spec["kind"] == "bool":
                if current is None:
                    current = False
                yield self.switch(
                    f"umb-{key.replace('.', '-')}",
                    spec["label"],
                    bool(current),
                    lambda value, k=key, f=relative: self.save_umbriel(
                        f, k, bool(value)
                    ),
                    hint=spec.get("hint"),
                )
            elif spec["kind"] == "enum":
                options = spec["options"]
                values = [value for _, value in options]
                if current not in values:
                    current = values[0]
                yield self.select(
                    f"umb-{key.replace('.', '-')}",
                    spec["label"],
                    options,
                    current,
                    lambda value, k=key, f=relative: self.save_umbriel(
                        f, k, value, f"{k} = {_format_value(value)}"
                    ),
                    hint=spec.get("hint"),
                )
            else:
                yield self.text(
                    f"umb-{key.replace('.', '-')}",
                    spec["label"],
                    str(current or ""),
                    lambda value, k=key, f=relative: self.save_umbriel(
                        f, k, value.strip(), f"{k} atualizado"
                    ),
                    hint=spec.get("hint"),
                )

        yield self.buttons(
            self.button(
                "umb-validate",
                "Validar config",
                self.validate_config,
                variant="primary",
            ),
            self.button(
                "umb-reload",
                "Recarregar config",
                lambda: self.apply(
                    lambda: store.umbriel.msg("config-reload"),
                    "config do Umbriel recarregada",
                ),
            ),
            self.button(
                "umb-refresh",
                "Atualizar valores",
                lambda: self.app.reload_current(),
            ),
        )

    def validate_config(self) -> None:
        try:
            output = self.store.umbriel.validate()
        except BackendError as exc:
            self.notify(str(exc), title="Config inválida", severity="error", timeout=8)
            return
        self.notify(output, title="Umbriel", timeout=4)


# ---------------------------------------------------------------------------
# Sistema
# ---------------------------------------------------------------------------
class SystemPanel(Panel):
    TITLE = "Sistema"
    HELP = "Versões, caminhos, validação e ações de manutenção."

    def build(self) -> Iterable[Any]:
        store = self.store
        lines = [f"{label:<18} {value}" for label, value in store.environment()]
        yield Static("\n".join(lines), classes="mono", id="sys-info")
        yield Static(store.status_line(), classes="note", id="sys-status")

        yield self.buttons(
            self.button(
                "sys-refresh",
                "Atualizar status",
                lambda: self.app.refresh_status(),
                variant="primary",
            ),
            self.button(
                "sys-validate",
                "Validar Umbriel",
                lambda: self.validate_umbriel(),
            ),
            self.button(
                "sys-templates",
                "Reaplicar templates",
                lambda: self.apply(
                    lambda: store.noctalia_action("templates-apply"),
                    "templates reaplicados",
                ),
            ),
            self.button(
                "sys-config-dir",
                "Abrir pasta do Noctalia",
                lambda: self.open_path(store.noctalia.config_dir),
            ),
        )

        yield Static("", classes="mono", id="sys-output")

    def validate_umbriel(self) -> None:
        try:
            output = self.store.umbriel.validate()
        except BackendError as exc:
            self.query_one("#sys-output", Static).update(f"[red]{exc}[/red]")
            self.notify(str(exc), severity="error", timeout=8)
            return
        self.query_one("#sys-output", Static).update(f"[green]{output}[/green]")
        self.notify(output, timeout=3)

    def open_path(self, path: Any) -> None:
        try:
            subprocess.Popen(
                ["xdg-open", str(path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            self.notify(f"não consegui abrir: {exc}", severity="error")


# ---------------------------------------------------------------------------
# Ajuda
# ---------------------------------------------------------------------------
HELP_TEXT = """\
[b]Navegação[/b]
  ↑ ↓ / clique     escolhe a seção
  Tab / Shift+Tab  anda entre os controles
  Enter / Espaço   abre um Select ou aciona um botão
  q                sai da TUI
  F5               recarrega valores e status
  Ctrl+P           paleta de comandos do Textual (avançado)

[b]Tema[/b]
  Modo             escuro, claro ou automático
  Paleta           builtin, community ou custom (ex.: Apathy)
  Tema compartilhado  apps Qt/KDE/GTK seguem a paleta do Noctalia
  Escala           tamanho da barra, painéis e OSD do Noctalia

[b]Atalhos do Umbriel (na sessão)[/b]
  Super            launcher do Noctalia
  Super+S          control center
  Super+,          Settings do Noctalia
  Alt+Tab          troca de janelas
  Super+Alt+setas  snap da janela
  Super+1..9       áreas de trabalho
  Super+Alt+Space  alternate stacking ↔ scrolling
  Print            screenshot da tela
  Shift+Print      região + anotação
  Super+Print      janela ativa
  Ctrl+Alt+L       bloqueia a sessão

[b]Arquivos[/b]
  ~/.config/umbriel/config.toml      compositor
  ~/.config/umbriel/config/*.toml    ajustes por área
  ~/.config/noctalia/config.toml     shell (inclui config/*.toml)
  ~/.local/state/noctalia/settings.toml  overrides salvos pela GUI/TUI
  ~/.cache/umbriel/umbriel.log       log do compositor
  ~/.cache/noctalia/noctalia.log     log do shell

[b]Dica[/b]
  O que a GUI ou esta TUI gravam em settings.toml tem precedência sobre os
  arquivos do projeto em ~/.config/noctalia/config/.
"""


class HelpPanel(Panel):
    TITLE = "Ajuda & atalhos"

    def build(self) -> Iterable[Any]:
        yield Static(HELP_TEXT, classes="help-text")


SECTIONS: list[tuple[str, type[Panel]]] = [
    ("Tema", ThemePanel),
    ("Barra", BarPanel),
    ("Wallpaper", WallpaperPanel),
    ("Notificações", NotificationsPanel),
    ("Umbriel", UmbrielPanel),
    ("Sistema", SystemPanel),
    ("Ajuda", HelpPanel),
]


class NoctaliaTui(App):
    TITLE = "Noctalia TUI"
    SUB_TITLE = "configuração do Noctalia + Umbriel"
    CSS = """
    Screen {
        layout: vertical;
    }

    #main {
        height: 1fr;
    }

    #sidebar {
        width: 24;
        border-right: solid $primary;
        background: $surface;
    }

    #nav {
        height: 1fr;
        background: $surface;
    }

    #nav > ListItem {
        padding: 0 1;
    }

    #nav > ListItem.-highlight {
        background: $primary 30%;
    }

    #content {
        width: 1fr;
        height: 1fr;
        padding: 1 2;
        overflow-y: auto;
    }

    .panel-title {
        text-style: bold;
        color: $accent;
        padding-bottom: 1;
    }

    .panel-help {
        color: $text-muted;
        padding-bottom: 1;
    }

    .field {
        height: auto;
        margin-bottom: 1;
    }

    .row {
        height: auto;
    }

    .field-label {
        width: 26;
        height: 3;
        content-align: left middle;
        padding-right: 1;
    }

    Select {
        width: 58;
    }

    Input {
        width: 58;
    }

    .hint {
        color: $text-muted;
        margin-left: 27;
    }

    .note {
        color: $text-muted;
        margin: 1 0;
    }

    .current-path {
        text-wrap: wrap;
    }

    .actions {
        height: auto;
        margin: 1 0;
    }

    .actions Button {
        margin-right: 1;
    }

    .mono {
        padding: 1;
        border: round $primary 40%;
        margin-bottom: 1;
    }

    .help-text {
        padding: 0 1;
    }

    #status {
        height: 1;
        background: $panel;
        color: $text-muted;
        padding: 0 1;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Sair"),
        Binding("f5", "refresh", "Atualizar"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.store = Store()
        self._current = -1
        self._status_message = ""

    # ------------------------------------------------------------- lifecycle
    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="main"):
            with Vertical(id="sidebar"):
                yield ListView(
                    *[
                        ListItem(Label(f"{index + 1}  {name}"), id=f"nav-{index}")
                        for index, (name, _) in enumerate(SECTIONS)
                    ],
                    id="nav",
                )
            yield Container(id="content")
        yield Static("iniciando…", id="status")
        yield Footer()

    async def on_mount(self) -> None:
        self.store.refresh()
        self.update_status()
        nav = self.query_one("#nav", ListView)
        nav.index = 0
        self.select_section(0, force=True)

    def select_section(self, index: int, force: bool = False) -> None:
        if index < 0 or index >= len(SECTIONS):
            return
        if not force and index == self._current:
            return
        self._current = index
        self.run_worker(self._render(index), exclusive=True, group="section")

    async def _render(self, index: int) -> None:
        _, panel_class = SECTIONS[index]
        content = self.query_one("#content", Container)
        await content.remove_children()
        await content.mount(panel_class(self.store))

    def reload_current(self) -> None:
        index = self._current
        if index < 0:
            return
        self.select_section(index, force=True)

    def refresh_status(self) -> None:
        self.store.refresh()
        self._status_message = ""
        self.update_status()
        self.reload_current()

    def update_status(self) -> None:
        try:
            base = self.store.status_line()
        except Exception:  # nunca derruba a UI por causa do status
            base = "status indisponível"
        text = base
        if self._status_message:
            text = f"{base}  ·  {self._status_message}"
        self.query_one("#status", Static).update(text)

    # ---------------------------------------------------------------- eventos
    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        index = event.list_view.index
        if index is not None:
            self.select_section(index)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        self.select_section(event.index)

    def on_select_changed(self, event: Select.Changed) -> None:
        widget = event.select
        current = getattr(widget, "_tui_current", object())
        if current == event.value:
            return
        widget._tui_current = event.value  # type: ignore[attr-defined]
        callback = getattr(widget, "_tui_on_change", None)
        if callback:
            callback(event.value)

    def on_switch_changed(self, event: Switch.Changed) -> None:
        widget = event.switch
        current = getattr(widget, "_tui_current", object())
        if current == event.value:
            return
        widget._tui_current = event.value  # type: ignore[attr-defined]
        callback = getattr(widget, "_tui_on_change", None)
        if callback:
            callback(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        callback = getattr(event.input, "_tui_on_submit", None)
        if callback:
            callback(event.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        callback = getattr(event.button, "_tui_on_press", None)
        if callback:
            callback()

    # ------------------------------------------------------------------ ações
    def apply(self, action: Callable[[], Any], success: str | None) -> None:
        try:
            action()
        except BackendError as exc:
            self.notify(str(exc), title="Erro", severity="error", timeout=8)
            self._status_message = "erro — veja a notificação"
            self.update_status()
        except Exception as exc:  # salvaguarda da UI
            self.notify(f"{type(exc).__name__}: {exc}", severity="error", timeout=8)
            self._status_message = "erro inesperado"
            self.update_status()
        else:
            if success:
                self.notify(success, timeout=3)
                self._status_message = success
            else:
                self._status_message = ""
            self.update_status()

    def action_refresh(self) -> None:
        self.refresh_status()


def run() -> None:
    NoctaliaTui().run()
