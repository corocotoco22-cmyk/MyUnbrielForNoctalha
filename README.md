# MyUnbrielForNoctalha

Uma interface bonita para Linux, especialmente para Arch/CachyOS, combinando
**Umbriel** como compositor Wayland e **Noctalia** como shell.

## Instalar a partir do Git

```bash
cd ~/mydotfiles
./assistant/install-dotfiles.sh --git 'https://github.com/corocotoco22-cmyk/MyUnbrielForNoctalha.git'
```

Para instalar também os pacotes do sistema:

```bash
./assistant/install-dotfiles.sh --git 'https://github.com/corocotoco22-cmyk/MyUnbrielForNoctalha.git' --with-packages
```

O assistente cria um clone completo em `/tmp`, executa `apply.sh` e
`./tui/install-tui.sh`, remove o clone temporário e não deixa dados em `/tmp`.

# Migração KDE (Plasma) → Umbriel + Noctalia no CachyOS

Configurações e roteiro para trocar a sessão do Plasma pelo **Umbriel** (compositor
Wayland) com o **Noctalia v5** como shell, usando como base os presets do
CachyOS. O Plasma continua instalado — dá para voltar a qualquer momento.

## Máquina

| Item | Valor |
| --- | --- |
| Distro | CachyOS (Arch-like) |
| CPU/GPU | Intel Raptor Lake-P (UHD integrada) |
| Tela | eDP-1, 1920x1080, escala 1 |
| Teclado | `br` / pc105 (ABNT2) |
| Touchpad | Natural scroll ligado |
| Login | `plasmalogin` (Plasma Login Manager) |
| Shell atual | KDE Plasma 6.8 |

## O que é instalado

| Pacote | Repo | Função |
| --- | --- | --- |
| `umbriel` | extra | compositor |
| `xdg-desktop-portal-umbriel` | extra | portal (screencast, file picker) |
| `noctalia` | extra | shell v5 (barra, launcher, lock, notificações, OSD) |

Opcionais: `luciole` (gerenciador de arquivos), `swash` (anotação de print).

> `cachyos/noctalia-shell` **não** é usado: é o pacote antigo baseado em
> Quickshell (fork `noctalia-qs`). O Noctalia v5 (`extra/noctalia`) é o runtime
> nativo novo e é o que as configs de Umbriel do CachyOS esperam (`noctalia msg`).

## Aplicar localmente

```bash
cd ~/mydotfiles
./install.sh   # pede a senha do sudo
./apply.sh     # copia os configs (com backup) e valida
./tui/install-tui.sh
```

Depois: logout → na tela do `plasmalogin`, escolha a sessão **Umbriel**.

## TUI de configuração

Depois de entrar no Umbriel (ou no Plasma), ajuste tema, barra, wallpaper e o
compositor pela TUI sem editar TOML:

```bash
noctalia-tui
```

Ela conversa com o Noctalia rodando (`noctalia msg`) e, quando ele está parado,
grava em `~/.local/state/noctalia/settings.toml`. Mudanças no Umbriel passam
por `umbriel config validate` e são revertidas se forem inválidas.

## Reverter para o Plasma

Faça logout e escolha **Plasma** no login. Nada do KDE foi removido.

```bash
sudo pacman -Rns umbriel xdg-desktop-portal-umbriel noctalia
rm -rf ~/.config/umbriel ~/.config/noctalia
```

## Estrutura do projeto

```text
umbriel/config.toml              # includes + hot corner
umbriel/config/*.toml            # compositor
noctalia/config.toml             # includes
noctalia/config/*.toml           # shell
noctalia/palettes/apathy.json    # paleta do CachyOS
noctalia-plugins/shared-theme/   # plugin Super+S do tema compartilhado
xdg-desktop-portal/              # portal Wayland
assistant/install-dotfiles.sh    # instalador temporário via Git
home/                            # cópia dos arquivos na pasta pessoal
install.sh / apply.sh

tui/
├── noctalia-tui                 # lançador
├── install-tui.sh               # comando + atalho no menu
└── noctalia_tui/                # aplicação Textual
```

## Diagnóstico

```bash
umbriel config validate
umbriel msg config-reload
umbriel outputs
umbriel layers
tail -f ~/.cache/umbriel/umbriel.log
tail -f ~/.cache/noctalia/noctalia.log
```
