#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Uso:
  ./assistant/install-dotfiles.sh --git URL [--with-packages]

Opções:
  --git URL        URL HTTPS/SSH do repositório completo
  --with-packages  instala também Umbriel, Noctalia e o portal
  --help           mostra esta ajuda

Exemplo:
  ./assistant/install-dotfiles.sh --git https://github.com/USUARIO/mydotfiles.git
EOF
}

REPO_URL="${DOTFILES_REPO:-}"
WITH_PACKAGES=0

while (($#)); do
  case "$1" in
    --git)
      [[ $# -ge 2 ]] || { echo "Erro: --git precisa de uma URL" >&2; exit 2; }
      REPO_URL="$2"
      shift 2
      ;;
    --with-packages)
      WITH_PACKAGES=1
      shift
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      echo "Opção desconhecida: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$REPO_URL" ]]; then
  echo "Informe o repositório: --git URL ou DOTFILES_REPO=URL" >&2
  exit 2
fi

TMP_DIR="$(mktemp -d /tmp/mydotfiles.XXXXXX)"
cleanup() { rm -rf -- "$TMP_DIR"; }
trap cleanup EXIT INT TERM

# Clone completo; --no-recurse-submodules não altera o histórico nem os arquivos.
if ! git clone --no-recurse-submodules "$REPO_URL" "$TMP_DIR/repo"; then
  echo "Falha ao clonar: $REPO_URL" >&2
  exit 1
fi

cd "$TMP_DIR/repo"

if [[ ! -x ./apply.sh || ! -x ./tui/install-tui.sh ]]; then
  echo "O repositório clonado não parece ser este projeto de dotfiles." >&2
  exit 1
fi

if (( WITH_PACKAGES )) && [[ -x ./install.sh ]]; then
  ./install.sh
fi

./apply.sh
./tui/install-tui.sh

echo "Instalação concluída. Nenhum repositório temporário ficou em /tmp."
