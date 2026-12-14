#!/usr/bin/env bash
# Instala a Noctalia TUI no menu de aplicativos e em ~/.local/bin.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

chmod +x "$HERE/noctalia-tui"
mkdir -p "$BIN_DIR" "$APPS_DIR"

ln -sfn "$HERE/noctalia-tui" "$BIN_DIR/noctalia-tui"

cat > "$APPS_DIR/noctalia-tui.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Noctalia TUI
Comment=Configurar Noctalia e Umbriel no terminal
Exec=konsole -e $BIN_DIR/noctalia-tui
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
