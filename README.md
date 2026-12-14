# Dotfiles Umbriel + Noctalia

Esta pasta contém os dotfiles necessários, uma cópia da configuração pessoal
em `home/` e um assistente que baixa o repositório inteiro do Git e limpa sua
cópia temporária de `/tmp` ao terminar.

## Instalar a partir do Git

```bash
cd ~/mydotfiles
./assistant/install-dotfiles.sh --git 'URL_DO_REPOSITORIO.git'
```

Para instalar também os pacotes do sistema:

```bash
./assistant/install-dotfiles.sh --git 'URL_DO_REPOSITORIO.git' --with-packages
```

A URL também pode ficar em `DOTFILES_REPO`:

```bash
DOTFILES_REPO='URL_DO_REPOSITORIO.git' ./assistant/install-dotfiles.sh
```

O assistente cria um clone completo em `/tmp`, executa `apply.sh` e
`./tui/install-tui.sh`, remove o clone temporário e não deixa dados em `/tmp`.

# Migração KDE (Plasma) → Umbriel + Noctalia no CachyOS

Configs e roteiro para trocar a sessão do Plasma pelo **Umbriel** (compositor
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

## Aplicar

```bash
cd "/home/ian/Documentos/Projeto Padrão"
./install.sh   # pede a senha do sudo
./apply.sh     # copia os configs (com backup) e valida
```

Depois: logout → na tela do `plasmalogin`, escolha a sessão **Umbriel**.

Já validei os configs com os binários reais dos pacotes (`umbriel config
validate` e `noctalia config validate`) e com uma sessão aninhada de teste:
a barra sobe, o wallpaper carrega e o tema é gerado sem erros.

### TUI de configuração

Depois de entrar no Umbriel (ou mesmo no Plasma), dá para ajustar tema, barra,
wallpaper e o compositor por uma TUI, sem editar TOML:

```bash
./tui/install-tui.sh      # comando ~/.local/bin/noctalia-tui + atalho no menu
noctalia-tui
```

Ela conversa com o Noctalia rodando (`noctalia msg`) e, quando ele está parado,
grava em `~/.local/state/noctalia/settings.toml`. Mudanças no Umbriel passam
por `umbriel config validate` e são revertidas se forem inválidas. Detalhes em
[`tui/README.md`](tui/README.md).

### Reverter para o Plasma

Logout e escolher **Plasma** no login. Nada do KDE foi removido. Para remover
os pacotes novos:

```bash
sudo pacman -Rns umbriel xdg-desktop-portal-umbriel noctalia
rm -rf ~/.config/umbriel ~/.config/noctalia
```

## O que foi migrado do KDE

| KDE | Umbriel / Noctalia |
| --- | --- |
| Painel do Plasma | Barra do Noctalia (preset CachyOS, no topo) |
| KRunner / launcher | Super (sozinho) |
| Alt+Tab | Alt+Tab (window switcher do Noctalia) |
| Meta+setas (snap) | Mod+Alt+setas (`window-set-region`) |
| Arrastar para borda | Drop zones do stacking |
| Meta+V (clipboard) | Mod+V |
| Print / Shift+Print | Print / Shift+Print (região com anotação) |
| Ctrl+F1..4 (desktops) | Mod+1..9 |
| Meta+L / Ctrl+Alt+L | Ctrl+Alt+L ou Mod+Alt+L |
| Configurações do sistema | Super+S ou Super+, |
| Touchpad natural scroll | migrado (`inputs.toml`) |
| Layout ABNT2 | migrado (`inputs.toml`) |
| KDE Connect | autostart do `kdeconnect-indicator` |
| Temas Qt/GTK | templates `qt`, `kcolorscheme`, `gtk3/4` do Noctalia |
| Spectacle | screenshots nativos do Noctalia |
| Plasmoïdes/widgets | widgets do Noctalia (não há 1:1) |
| Atividades, KWin effects, Baloo/KRunner | não têm equivalente |

## Estrutura do projeto

```
umbriel/config.toml              # includes + hot corner
umbriel/config/general.toml      # mod key, autostart (noctalia, kdeconnect)
umbriel/config/inputs.toml       # teclado br, touchpad, foco
umbriel/config/appearance.toml   # stacking + title bars + blur
umbriel/config/animations.toml   # preset CachyOS
umbriel/config/keybinds.toml     # atalhos adaptados do KDE
umbriel/config/layout.toml       # mode = "stacking", drop zones
umbriel/config/workspaces.toml
umbriel/config/overview.toml
umbriel/config/window-rules.toml
umbriel/config/layer-rules.toml  # blur das superfícies do Noctalia

noctalia/config.toml             # includes
noctalia/config/bar.toml         # preset CachyOS (barra no topo)
noctalia/config/shell.toml       # polkit, screenshots, sessão
noctalia/config/theme.toml       # paleta Apathy + templates
noctalia/config/widget.toml
noctalia/config/wallpaper.toml
noctalia/config/misc.toml        # ui_scale
noctalia/palettes/apathy.json    # paleta do CachyOS

xdg-desktop-portal/umbriel-portals.conf
install.sh / apply.sh

tui/                             # TUI de configuração (Textual)
tui/noctalia-tui                 # lançador
tui/install-tui.sh               # comando + atalho no menu
tui/noctalia_tui/app.py          # telas
tui/noctalia_tui/backend.py      # Noctalia IPC + Umbriel TOML
tui/noctalia_tui/toml_edit.py    # edição de TOML preservando comentários
```

## Decisões tomadas (e como desfazer)

1. **Layout `stacking`** — janelas soltas, como no KDE, com title bars do
   Umbriel e snap pelas bordas. Para tiling: troque `mode` em
   `umbriel/config/layout.toml` (ou use `Mod+Alt+Space`, que alterna
   stacking ↔ scrolling).
2. **Foco no clique** (`follows_mouse = "off"`) em vez de "focus follows mouse"
   do preset CachyOS. Para mudar: `inputs.toml`.
3. **Barra no topo** — o preset do CachyOS usa `position = "right"`; num
   1920x1080 o topo distribui melhor os widgets. Para voltar: `bar.toml`.
4. **Sem `swash`** — os prints usam o fluxo nativo do Noctalia (salva em
   `~/Imagens` e copia para o clipboard). Se instalar `swash`, dá para religar
   o pipe em `noctalia/config/shell.toml`.
5. **Sem UW​SM** — a sessão é iniciada por `start-umbriel` (sessão systemd).
   Os atalhos do preset que usavam `uwsm-app`/`uwsm stop` foram trocados por
   `konsole` e `session-quit`.
6. **Escala da UI do Noctalia em 1.20** (padrão CachyOS). Se achar grande no
   1080p, reduza em Settings → Accessibility.

## Efeitos colaterais no Plasma (importante)

Os templates de tema `kcolorscheme`, `qt`, `gtk3` e `gtk4` do Noctalia gravam
em arquivos **compartilhados** com o Plasma:

- `~/.config/kdeglobals` → `ColorScheme=noctalia` (Dolphin, Konsole, Kate e o
  próprio Plasma passam a usar a paleta Apathy);
- `~/.config/gtk-3.0/gtk.css` e `~/.config/gtk-4.0/gtk.css` → passam a
  importar o CSS do Noctalia;
- `~/.config/qt5ct` / `~/.config/qt6ct` → cores dos apps Qt.

Ao voltar para o Plasma, os apps KDE continuarão com o tema do Noctalia. Para
voltar ao visual anterior: **Configurações do Sistema → Cores** e escolha
Breeze (e rode `kde-gtk-config` de novo, se quiser o GTK de volta).

Se preferir que o Plasma fique intocado, remova `kcolorscheme`, `qt`, `gtk3`
e `gtk4` de `noctalia/config/theme.toml` (os apps KDE ficam com o tema padrão
dentro do Umbriel).

## Diagnóstico

```bash
umbriel config validate          # valida os TOML sem abrir sessão
umbriel msg config-reload        # recarrega a config na sessão
umbriel outputs                  # monitores/modos
umbriel layers                   # namespaces de layer (debug de blur)
tail -f ~/.cache/umbriel/umbriel.log      # logs do compositor
tail -f ~/.cache/noctalia/noctalia.log    # logs do shell
```

Se a sessão do Umbriel não subir: volte ao Plasma pelo login e confira os logs
acima. O `plasmalogin` não foi alterado, então o Plasma continua acessível.

## Atualizar os presets do CachyOS

Os presets vêm de:

- <https://github.com/CachyOS/cachyos-umbriel-settings>
- <https://github.com/CachyOS/cachyos-noctalia-settings>

Quando os pacotes `cachyos-umbriel-settings` / `cachyos-noctalia-settings`
forem publicados no repo `cachyos`, dá para trocar por eles — mas atenção:
o pacote instala em `/etc/skel` (só afeta usuários novos) e sobrescreveria as
adaptações feitas aqui.
