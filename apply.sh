#!/usr/bin/env bash
# Copia os configs deste projeto para ~/.config, com backup do que existir.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${XDG_CONFIG_HOME:-$HOME/.config}"
STAMP="$(date +%Y%m%d-%H%M%S)"

backup() {
  local target="$1"
  if [ -e "$target" ]; then
    local b="${target}.bak-${STAMP}"
    mv -- "$target" "$b"
    echo "backup: $b"
  fi
}

# --- umbriel ---------------------------------------------------------------
backup "$DEST/umbriel"
mkdir -p "$DEST/umbriel"
cp -a "$SRC/umbriel/." "$DEST/umbriel/"
echo "ok: $DEST/umbriel"

# --- noctalia --------------------------------------------------------------
backup "$DEST/noctalia"
mkdir -p "$DEST/noctalia"
cp -a "$SRC/noctalia/." "$DEST/noctalia/"
echo "ok: $DEST/noctalia"

# --- portal ----------------------------------------------------------------
mkdir -p "$DEST/xdg-desktop-portal"
backup "$DEST/xdg-desktop-portal/umbriel-portals.conf"
cp -a "$SRC/xdg-desktop-portal/umbriel-portals.conf" "$DEST/xdg-desktop-portal/"
echo "ok: $DEST/xdg-desktop-portal/umbriel-portals.conf"

# --- plugin do Noctalia: tema compartilhado com os apps --------------------
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
PLUGIN_DEST="$DATA/noctalia/plugins/shared-theme"
backup "$PLUGIN_DEST"
mkdir -p "$PLUGIN_DEST"
cp -a "$SRC/noctalia-plugins/shared-theme/." "$PLUGIN_DEST/"
echo "ok: $PLUGIN_DEST"

if command -v noctalia >/dev/null 2>&1 && noctalia msg config-get theme.mode >/dev/null 2>&1; then
  noctalia msg plugins enable ian/shared-theme >/dev/null 2>&1 || true
  noctalia msg config-reload >/dev/null 2>&1 || true
  echo "ok: plugin 'ian/shared-theme' habilitado na sessão atual"
else
  echo "aviso: Noctalia não está rodando; o botão 'Tema nos apps' aparece no próximo login."
fi

# --- validação -------------------------------------------------------------
if command -v umbriel >/dev/null 2>&1; then
  echo
  echo "Validando config do Umbriel:"
  umbriel config validate
else
  echo
  echo "Aviso: 'umbriel' não está instalado ainda; pulei a validação."
fi

cat <<'EOF'

Pronto. Próximos passos:
  1. Saia da sessão do Plasma (logout).
  2. Na tela do plasmalogin, escolha a sessão "Umbriel".
  3. No primeiro login, o cheatsheet de atalhos aparece (tecla qualquer fecha).

Para voltar ao Plasma: logout e escolha "Plasma" no login.
EOF
