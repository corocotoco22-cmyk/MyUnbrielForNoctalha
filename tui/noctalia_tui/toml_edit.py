"""Edição pontual de arquivos TOML preservando comentários e formatação.

Só mexe em valores escalares de tabelas simples (nada de arrays de tabelas).
É usado para gravar em settings.toml do Noctalia e nos arquivos do Umbriel,
mantendo o resto do arquivo exatamente como estava.
"""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
from pathlib import Path

_BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+$")


def format_key(key: str) -> str:
    return key if _BARE_KEY.match(key) else json.dumps(key, ensure_ascii=False)


def toml_literal(value: object) -> str:
    """Serializa um valor Python como literal TOML."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("TOML não aceita NaN nem infinito")
        # repr() é o menor literal que volta ao mesmo float (1.2, 0.75, 2.0)
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(toml_literal(v) for v in value) + "]"
    raise TypeError(f"tipo não suportado para TOML: {type(value)!r}")


def _split_dotted(header: str) -> list[str]:
    """Divide 'a."b.c".d' em ['a', 'b.c', 'd'] (fora de strings)."""
    parts: list[str] = []
    buf: list[str] = []
    quote = ""
    i = 0
    while i < len(header):
        ch = header[i]
        if quote:
            if ch == "\\" and quote == '"' and i + 1 < len(header):
                buf.append(header[i : i + 2])
                i += 2
                continue
            if ch == quote:
                quote = ""
            else:
                buf.append(ch)
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            i += 1
            continue
        if ch == ".":
            parts.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    parts.append("".join(buf).strip())
    return parts


def header_segments(line: str) -> list[str] | None:
    """Retorna os segmentos de um cabeçalho [a.b] ou None se não for tabela."""
    s = line.strip()
    if s.startswith("[[") or not (s.startswith("[") and s.endswith("]")):
        return None
    return _split_dotted(s[1:-1])


def _find_section(lines: list[str], wanted: list[str]) -> tuple[int, int] | None:
    """Retorna (início, fim) do bloco da tabela wanted, sem o cabeçalho."""
    for i, line in enumerate(lines):
        segs = header_segments(line)
        if segs is not None and segs == wanted:
            end = len(lines)
            for j in range(i + 1, len(lines)):
                if header_segments(lines[j]) is not None or lines[j].strip().startswith("[["):
                    end = j
                    break
            return i, end
    return None


def set_value(text: str, dotted_path: str, literal: str) -> str:
    """Define `dotted_path = literal` no texto TOML, preservando o resto."""
    segments = [seg for seg in dotted_path.split(".") if seg]
    if not segments:
        raise ValueError("caminho vazio")
    key = segments[-1]
    table = segments[:-1]

    lines = text.splitlines()
    found = _find_section(lines, table)

    if found is None:
        # cria a tabela no fim do arquivo
        while lines and not lines[-1].strip():
            lines.pop()
        if lines:
            lines.append("")
        lines.append("[" + ".".join(format_key(s) for s in table) + "]")
        lines.append(f"{format_key(key)} = {literal}")
        return "\n".join(lines) + "\n"

    start, end = found
    pattern = re.compile(r"^(\s*)" + re.escape(key) + r"\s*=")
    for i in range(start + 1, end):
        if pattern.match(lines[i]):
            indent = pattern.match(lines[i]).group(1)  # type: ignore[union-attr]
            lines[i] = f"{indent}{format_key(key)} = {literal}"
            return "\n".join(lines) + "\n"

    # insere logo após o cabeçalho, antes de linhas em branco/comentários
    insert_at = start + 1
    lines.insert(insert_at, f"{format_key(key)} = {literal}")
    return "\n".join(lines) + "\n"


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
