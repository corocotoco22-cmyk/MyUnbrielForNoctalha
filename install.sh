#!/usr/bin/env bash
# Instala o Umbriel + Noctalia (v5, repo extra) no CachyOS.
# O Plasma continua instalado: nada é removido.
set -euo pipefail

PKGS=(
  umbriel
  xdg-desktop-portal-umbriel
  noctalia
)

# Opcionais (descomente se quiser):
#   luciole  -> gerenciador de arquivos nativo da família Noctalia
#   swash    -> captura/edição de imagem usada pelo preset do CachyOS
# PKGS+=(luciole swash)

echo "Pacotes a instalar:"
printf '  %s\n' "${PKGS[@]}"
echo

sudo pacman -S --needed "${PKGS[@]}"

echo
echo "OK. Agora rode ./apply.sh para copiar os configs para ~/.config."
