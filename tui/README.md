# Noctalia TUI

TUI em Python/Textual para configurar o **Noctalia** e o **Umbriel** sem editar
TOML na mão. Funciona tanto dentro da sessão Umbriel (aplicando na hora) quanto
no Plasma ou em um TTY (gravando nos arquivos para o próximo login).

```bash
# da raiz do projeto
./tui/install-tui.sh      # cria ~/.local/bin/noctalia-tui + atalho no menu
~/.local/bin/noctalia-tui
```

Ou direto, sem instalar:

```bash
./tui/noctalia-tui
```

O lançador usa o `python-textual` do sistema se existir. Senão, cria um venv
isolado em `~/.local/share/noctalia-tui/venv` e instala o `textual` ali (sem
root). Para instalar pelo pacman: `sudo pacman -S python-textual`.

## Seções

| Seção | O que faz |
| --- | --- |
| **Tema** | modo escuro/claro/automático, paleta (custom/community/builtin), **tema compartilhado com os apps**, escala da UI, reaplicar templates Qt/GTK/KDE/Umbriel |
| **Barra** | posição, espessura, escala, auto-hide, blur, mostrar/ocultar |
| **Wallpaper** | escolher imagem da pasta, caminho manual, enquadramento, pasta |
| **Notificações** | não perturbe, dispensar ativas, limpar histórico |
| **Umbriel** | layout (stacking/scrolling/dwindle/master), snap, foco, touchpad, teclado, borda, cantos, title bar, blur, animações, cheatsheet |
| **Sistema** | versões, caminhos, validação, status, abrir pasta de config |
| **Ajuda** | atalhos do Noctalia/Umbriel e mapa dos arquivos |

## Como ele grava

- **Com o Noctalia rodando**: usa `noctalia msg config-set` / `theme-mode-set` /
  `color-scheme-set` / `wallpaper-set` — aplica na hora e persiste.
- **Com o Noctalia parado**: grava em
  `~/.local/state/noctalia/settings.toml`, que tem precedência sobre
  `~/.config/noctalia/config/*.toml`.
- **Umbriel**: edita o TOML preservando comentários, roda
  `umbriel config validate` e **restaura o arquivo** se a validação falhar.
  Depois chama `umbriel msg config-reload` quando o compositor está rodando.
- **Layout**: além do arquivo, aplica `workspace-set-layout` na área ativa.

Nenhuma alteração é feita até você mudar um campo — abrir a TUI só lê.

## Atalhos

| Tecla | Ação |
| --- | --- |
| `↑` `↓` | troca de seção (carrega na hora) |
| `Tab` / `Shift+Tab` | navega nos controles |
| `Enter` / `Espaço` | abre Select / aciona botão |
| `F5` | recarrega valores e status |
| `q` | sai |

## Segurança

- Validação de TOML antes de gravar (`tomllib`) e escrita atômica
  (arquivo temporário + `os.replace`).
- Alterações do Umbriel são validadas pelo binário real; em caso de erro, o
  conteúdo anterior é restaurado e a TUI mostra a mensagem.
- O botão **Ajuda** lista os caminhos dos logs para diagnóstico.

## Estrutura

```
tui/
├── noctalia-tui              lançador (bash)
├── install-tui.sh            instala comando + .desktop
└── noctalia_tui/
    ├── app.py                telas Textual
    ├── backend.py            IPC do Noctalia + TOML do Umbriel
    └── toml_edit.py          edição pontual de TOML preservando comentários
```
