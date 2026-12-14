#!/usr/bin/env bash
# Instala a Noctalia TUI no menu de aplicativos e em ~/.local/bin.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}"
APPS_DIR="$DATA_DIR/applications"
APP_DIR="$DATA_DIR/noctalia-tui/app"

chmod +x "$HERE/noctalia-tui"
mkdir -p "$BIN_DIR" "$APPS_DIR" "$APP_DIR"

# Copia uma instalação permanente. Não use symlinks para um clone temporário,
# pois o diretório /tmp pode ser removido ao terminar o instalador pelo Git.
install -m 0755 "$HERE/noctalia-tui" "$APP_DIR/noctalia-tui"
cp -a "$HERE/noctalia_tui" "$APP_DIR/"
ln -sfn "$APP_DIR/noctalia-tui" "$BIN_DIR/noctalia-tui"

# Garante que ~/.local/bin esteja no PATH do Fish, mesmo em instalações novas.
if command -v fish >/dev/null 2>&1; then
    mkdir -p "$HOME/.config/fish"
    touch "$HOME/.config/fish/config.fish"
    if ! grep -qxF 'fish_add_path "$HOME/.local/bin"' "$HOME/.config/fish/config.fish" \
       && ! grep -qxF 'fish_add_path ~/.local/bin' "$HOME/.config/fish/config.fish"; then
        printf '\n# Programas instalados pelo usuário\nfish_add_path ~/.local/bin\n' >> "$HOME/.config/fish/config.fish"
    fi
fi

cat > "$APPS_DIR/noctalia-tui.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Noctalia TUI
Comment=Configurar Noctalia e Umbriel no terminal
Exec=konsole -e $APP_DIR/noctalia-tui
Terminal=false
Icon=utilities-terminal
Categories=Settings;System;
Keywords=noctalia;umbriel;tema;barra;config;
EOF

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi

echo "Instalado:"
echo "  comando  ~/.local/bin/noctalia-tui"
echo "  atalho   $APPS_DIR/noctalia-tui.desktop (abre no Konsole)"
echo
echo "Se ~/.local/bin não estiver no PATH, rode: $HERE/noctalia-tui"
