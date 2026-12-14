#!/usr/bin/env bash
# Remove os componentes instalados pelo projeto.
set -euo pipefail

PURGE=0
REMOVE_PACKAGES=0

usage() {
  cat <<'EOF'
Uso:
  ./uninstall.sh [opções]

Opções:
  --purge            Remove também ~/.config/umbriel, ~/.config/noctalia,
                     ~/.config/xdg-desktop-portal e overrides do Noctalia.
  --remove-packages   Remove Umbriel, portal e Noctalia com pacman.
  --all              Equivale a --purge --remove-packages.
  -h, --help         Mostra esta ajuda.

Por padrão, remove apenas a TUI instalada e o plugin, preservando configurações
pessoais. --purge não remove pacotes nem outros arquivos do sistema.
EOF
}

while (($#)); do
  case "$1" in
    --purge) PURGE=1; shift ;;
    --remove-packages) REMOVE_PACKAGES=1; shift ;;
    --all) PURGE=1; REMOVE_PACKAGES=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Opção desconhecida: $1" >&2; usage >&2; exit 2 ;;
  esac
done

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
STATE_HOME="${XDG_STATE_HOME:-$HOME/.local/state}"

rm -f -- "$HOME/.local/bin/noctalia-tui"
rm -f -- "$DATA_HOME/applications/noctalia-tui.desktop"
rm -rf -- "$DATA_HOME/noctalia-tui"
rm -rf -- "$DATA_HOME/noctalia/plugins/shared-theme"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
fi

if (( PURGE )); then
  rm -rf -- "$CONFIG_HOME/umbriel" "$CONFIG_HOME/noctalia"
  rm -f -- "$CONFIG_HOME/xdg-desktop-portal/umbriel-portals.conf"
  rm -rf -- "$STATE_HOME/noctalia"
  echo "Configurações pessoais removidas."
fi

if (( REMOVE_PACKAGES )) && command -v sudo >/dev/null 2>&1 && command -v pacman >/dev/null 2>&1; then
  sudo pacman -Rns --noconfirm umbriel xdg-desktop-portal-umbriel noctalia
fi

echo "Desinstalação concluída."
