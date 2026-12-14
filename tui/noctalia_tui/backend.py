"""Backend da TUI: Noctalia (IPC + arquivos) e Umbriel (arquivos validados)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tomllib
from pathlib import Path
from typing import Any

from . import toml_edit

BUILTIN_PALETTES = [
    "Catppuccin",
    "Dracula",
    "Eldritch",
    "Gruvbox",
    "Kanagawa",
    "Nord",
    "Pine",
    "Tokyo-Night",
]

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif"}

PALETTE_KEY = {
    "builtin": "theme.builtin_palette",
    "community": "theme.community_palette",
    "custom": "theme.custom_palette",
    "wallpaper": "theme.wallpaper_palette",
}

# Templates que fazem os apps do sistema seguirem a paleta do Noctalia.
SHARED_TEMPLATE_IDS = ("qt", "kcolorscheme", "gtk3", "gtk4")


class BackendError(RuntimeError):
    pass


def _run(argv: list[str], timeout: float = 10.0) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            argv, capture_output=True, text=True, timeout=timeout, check=False
        )
    except FileNotFoundError as exc:
        raise BackendError(f"comando não encontrado: {argv[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise BackendError(f"tempo esgotado: {' '.join(argv)}") from exc


def config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))


def state_home() -> Path:
    return Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local/state"))


def _deep_merge(base: dict, extra: dict) -> dict:
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def _lookup(data: dict, dotted: str, default: Any = None) -> Any:
    node: Any = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


def _read_toml(path: Path) -> dict:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def _parse_cli_value(raw: str) -> Any:
    """config-get imprime um literal TOML; converte para Python."""
    raw = raw.strip()
    try:
        return tomllib.loads("v = " + raw)["v"]
    except tomllib.TOMLDecodeError:
        return raw


def _expand(path: str) -> Path:
    return Path(os.path.expandvars(path)).expanduser()


class Noctalia:
    """Fala com a instância viva via `noctalia msg` e cai para os arquivos."""

    def __init__(self) -> None:
        self._available: bool | None = None

    # ---------------------------------------------------------------- IPC
    def msg(self, *args: str, timeout: float = 10.0) -> str:
        proc = _run(["noctalia", "msg", *args], timeout=timeout)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            raise BackendError(detail or f"noctalia msg {args[0]} falhou")
        return proc.stdout.strip()

    def available(self) -> bool:
        if self._available is None:
            try:
                self.msg("config-get", "theme.mode")
                self._available = True
            except BackendError:
                self._available = False
        return self._available

    def refresh(self) -> bool:
        self._available = None
        return self.available()

    def action(self, *args: str) -> str:
        return self.msg(*args)

    # --------------------------------------------------------------- valores
    def get(self, path: str) -> Any:
        if self.available():
            return _parse_cli_value(self.msg("config-get", path))
        value = _lookup(self.load_files(), path, _MISSING)
        if value is _MISSING:
            raise BackendError(f"caminho não encontrado: {path}")
        return value

    def get_or(self, path: str, default: Any = None) -> Any:
        try:
            return self.get(path)
        except BackendError:
            return default

    def set(self, path: str, value: Any) -> None:
        if self.available():
            self.msg("config-set", path, toml_edit.toml_literal(value))
            return
        self.set_file(path, value)

    # ------------------------------------------------------------------ tema
    def set_theme_mode(self, mode: str) -> None:
        if self.available():
            self.msg("theme-mode-set", mode)
        else:
            self.set_file("theme.mode", mode)

    def theme_mode(self) -> str:
        return str(self.get_or("theme.mode", "dark"))

    def theme_resolved(self) -> str:
        if self.available():
            try:
                return self.msg("theme-mode-get")
            except BackendError:
                pass
        return self.theme_mode()

    def palettes(self) -> dict[str, list[str]]:
        """Lista paletas builtin, community (catálogo local) e custom."""
        community: list[str] = []
        catalog = (
            state_home() / "noctalia" / "community-palettes" / ".catalog" / "palettes.json"
        )
        if catalog.is_file():
            try:
                data = catalog.read_text(encoding="utf-8")
                import json

                for item in json.loads(data):
                    name = item.get("name")
                    if name:
                        community.append(str(name))
            except (OSError, ValueError):
                pass
        custom: list[str] = []
        custom_dir = self.config_dir / "palettes"
        if custom_dir.is_dir():
            custom = sorted(p.stem for p in custom_dir.glob("*.json"))
        return {
            "builtin": list(BUILTIN_PALETTES),
            "community": sorted(set(community)),
            "custom": custom,
        }

    def current_palette(self) -> tuple[str, str]:
        """Retorna (source, name) da paleta ativa."""
        if self.available():
            try:
                raw = self.msg("color-scheme-get").strip()
                parts = raw.split(None, 1)
                if len(parts) == 2 and parts[0] in PALETTE_KEY:
                    return parts[0], parts[1]
            except BackendError:
                pass
        source = str(self.get_or("theme.source", "custom"))
        key = PALETTE_KEY.get(source, "theme.custom_palette")
        name = str(self.get_or(key, self.get_or("theme.custom_palette", "apathy")))
        return source, name

    def set_palette(self, source: str, name: str) -> None:
        if source not in PALETTE_KEY:
            raise BackendError(f"origem de paleta desconhecida: {source}")
        if self.available():
            self.msg("color-scheme-set", source, name)
            # color-scheme-set nem sempre persiste a escolha; grava explícito.
            self.msg("config-set", "theme.source", toml_edit.toml_literal(source))
            self.msg(
                "config-set", PALETTE_KEY[source], toml_edit.toml_literal(name)
            )
            self.msg("templates-apply")
            return
        self.set_file("theme.source", source)
        self.set_file(PALETTE_KEY[source], name)

    # ------------------------------------------------- tema compartilhado
    def builtin_template_ids(self) -> list[str]:
        raw = self.get_or("theme.templates.builtin_ids", [])
        if not isinstance(raw, list):
            return []
        return [str(item) for item in raw]

    def shared_theme_missing(self) -> list[str]:
        ids = set(self.builtin_template_ids())
        return [item for item in SHARED_TEMPLATE_IDS if item not in ids]

    def shared_theme_enabled(self) -> bool:
        enabled = bool(
            self.get_or("theme.templates.enable_builtin_templates", True)
        )
        return enabled and not self.shared_theme_missing()

    def set_shared_theme(self, enabled: bool) -> None:
        ids = self.builtin_template_ids()
        if enabled:
            for item in SHARED_TEMPLATE_IDS:
                if item not in ids:
                    ids.append(item)
        else:
            ids = [item for item in ids if item not in SHARED_TEMPLATE_IDS]
        if self.available():
            self.msg(
                "config-set",
                "theme.templates.builtin_ids",
                toml_edit.toml_literal(ids),
            )
            if enabled:
                self.msg(
                    "config-set",
                    "theme.templates.enable_builtin_templates",
                    "true",
                )
            self.msg("templates-apply")
            return
        self.set_file("theme.templates.builtin_ids", ids)
        if enabled:
            self.set_file("theme.templates.enable_builtin_templates", True)

    # ------------------------------------------------------------- wallpaper
    def wallpaper_path(self) -> str:
        if self.available():
            try:
                return self.msg("wallpaper-get")
            except BackendError:
                pass
        return str(
            self.get_or("wallpaper.default.path", "")
            or self.get_or("wallpaper.path", "")
            or "—"
        )

    def set_wallpaper(self, path: str) -> None:
        target = _expand(path)
        if not target.is_file():
            raise BackendError(f"imagem não encontrada: {path}")
        if self.available():
            self.msg("wallpaper-set", str(target))
        else:
            self.set_file("wallpaper.default.path", str(target))

    def wallpaper_dir(self) -> str:
        return str(self.get_or("wallpaper.directory", "~/Imagens"))

    def wallpaper_images(self, limit: int = 300) -> list[Path]:
        directory = _expand(self.wallpaper_dir())
        if not directory.is_dir():
            return []
        images = [
            p
            for p in directory.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        ]
        return sorted(images, key=lambda p: p.name.lower())[:limit]

    # ------------------------------------------------------------- notificação
    def dnd_status(self) -> str:
        if not self.available():
            return "offline"
        try:
            return self.msg("notification-dnd-status").strip()
        except BackendError:
            return "?"

    def set_dnd(self, enabled: bool) -> None:
        if self.available():
            self.msg("notification-dnd-set", "on" if enabled else "off")

    # ---------------------------------------------------------------- arquivos
    @property
    def config_dir(self) -> Path:
        return config_home() / "noctalia"

    @property
    def settings_file(self) -> Path:
        return state_home() / "noctalia" / "settings.toml"

    def load_files(self) -> dict:
        merged: dict = {}
        cfg = self.config_dir
        if cfg.is_dir():
            for path in sorted(cfg.glob("*.toml")):
                merged = _deep_merge(merged, _read_toml(path))
            sub = cfg / "config"
            if sub.is_dir():
                for path in sorted(sub.glob("*.toml")):
                    merged = _deep_merge(merged, _read_toml(path))
        merged = _deep_merge(merged, _read_toml(self.settings_file))
        return merged

    def set_file(self, path: str, value: Any) -> None:
        current = ""
        if self.settings_file.exists():
            current = self.settings_file.read_text(encoding="utf-8")
        updated = toml_edit.set_value(current, path, toml_edit.toml_literal(value))
        # garante que o resultado ainda é TOML válido antes de gravar
        try:
            tomllib.loads(updated)
        except tomllib.TOMLDecodeError as exc:
            raise BackendError(f"edição gerou TOML inválido: {exc}") from exc
        toml_edit.atomic_write(self.settings_file, updated)


_MISSING = object()


class Umbriel:
    """Lê/escreve os TOML do Umbriel e valida com o próprio binário."""

    def __init__(self) -> None:
        self._available: bool | None = None

    @property
    def config_dir(self) -> Path:
        return config_home() / "umbriel"

    def available(self) -> bool:
        if self._available is None:
            if shutil.which("umbriel") is None:
                self._available = False
            else:
                self._available = _run(["umbriel", "workspaces"], 5).returncode == 0
        return self._available

    def refresh(self) -> bool:
        self._available = None
        return self.available()

    def _file(self, relative: str) -> Path:
        return self.config_dir / relative

    def get(self, relative: str, path: str) -> Any:
        return _lookup(_read_toml(self._file(relative)), path, None)

    def validate(self) -> str:
        if shutil.which("umbriel") is None:
            raise BackendError("umbriel não está instalado")
        proc = _run(["umbriel", "config", "validate"], 20)
        output = (proc.stdout + proc.stderr).strip()
        if proc.returncode != 0:
            raise BackendError(output or "config inválida")
        return output or "config ok"

    def set(self, relative: str, path: str, value: Any) -> None:
        target = self._file(relative)
        old = target.read_text(encoding="utf-8") if target.exists() else ""
        new = toml_edit.set_value(old, path, toml_edit.toml_literal(value))
        try:
            tomllib.loads(new)
        except tomllib.TOMLDecodeError as exc:
            raise BackendError(f"edição gerou TOML inválido: {exc}") from exc

        toml_edit.atomic_write(target, new)
        if shutil.which("umbriel") is None:
            return
        try:
            self.validate()
        except BackendError:
            toml_edit.atomic_write(target, old)
            raise

    def reload(self) -> None:
        if self.available():
            try:
                self.msg("config-reload")
            except BackendError:
                pass

    def set_live_layout(self, mode: str) -> None:
        if self.available():
            try:
                self.msg("workspace-set-layout", mode)
            except BackendError:
                pass

    def msg(self, *args: str) -> str:
        proc = _run(["umbriel", "msg", *args], 10)
        if proc.returncode != 0:
            raise BackendError((proc.stderr or proc.stdout).strip())
        return proc.stdout.strip()


class Store:
    """Fachada usada pela UI e pela CLI."""

    def __init__(self) -> None:
        self.noctalia = Noctalia()
        self.umbriel = Umbriel()

    # --------------------------------------------------------------- noctalia
    def noctalia_get(self, path: str, default: Any = None) -> Any:
        return self.noctalia.get_or(path, default)

    def noctalia_set(self, path: str, value: Any) -> str:
        self.noctalia.set(path, value)
        return "salvo"

    def noctalia_action(self, *args: str) -> str:
        return self.noctalia.action(*args)

    def set_theme_mode(self, mode: str) -> str:
        self.noctalia.set_theme_mode(mode)
        return f"tema: {mode}"

    def set_palette(self, source: str, name: str) -> str:
        self.noctalia.set_palette(source, name)
        return f"paleta: {source} · {name}"

    def set_shared_theme(self, enabled: bool) -> str:
        self.noctalia.set_shared_theme(enabled)
        return "tema compartilhado " + ("ligado" if enabled else "desligado")

    def set_wallpaper(self, path: str) -> str:
        self.noctalia.set_wallpaper(path)
        return "papel de parede atualizado"

    def random_wallpaper(self) -> str:
        import random

        images = self.noctalia.wallpaper_images()
        if not images:
            raise BackendError(
                f"nenhuma imagem em {self.noctalia.wallpaper_dir()}"
            )
        chosen = random.choice(images)
        self.set_wallpaper(str(chosen))
        return f"wallpaper: {chosen.name}"

    # --------------------------------------------------------------- umbriel
    def umbriel_get(self, relative: str, path: str, default: Any = None) -> Any:
        value = self.umbriel.get(relative, path)
        return default if value is None else value

    def umbriel_set(self, relative: str, path: str, value: Any) -> str:
        self.umbriel.set(relative, path, value)
        if path == "layout.mode":
            self.umbriel.set_live_layout(str(value))
        return "salvo · config validada"

    # ----------------------------------------------------------------- info
    def refresh(self) -> None:
        self.noctalia.refresh()
        self.umbriel.refresh()

    def status_line(self) -> str:
        noct = "Noctalia online" if self.noctalia.available() else "Noctalia offline (arquivos)"
        umb = "Umbriel rodando" if self.umbriel.available() else "Umbriel parado"
        return f"{noct}  ·  {umb}"

    def environment(self) -> list[tuple[str, str]]:
        def version(argv: list[str]) -> str:
            proc = _run(argv, 5)
            text = (proc.stdout or proc.stderr).strip().splitlines()
            return text[0] if text else "?"

        return [
            ("Sessão", os.environ.get("XDG_CURRENT_DESKTOP", "?")),
            ("Tipo", os.environ.get("XDG_SESSION_TYPE", "?")),
            ("Noctalia", version(["noctalia", "--version"])),
            ("Umbriel", version(["umbriel", "--version"])),
            ("Config Noctalia", str(self.noctalia.config_dir)),
            ("Estado Noctalia", str(self.noctalia.settings_file)),
            ("Config Umbriel", str(self.umbriel.config_dir)),
        ]
