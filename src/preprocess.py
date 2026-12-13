"""Normalisasi & pemecahan kode Python.

normalize_python() sama dengan yang dipakai di notebook training/evaluasi:
hapus komentar & docstring, lalu seragamkan format lewat ast.unparse.
"""
import ast
import re
import textwrap
from dataclasses import dataclass


def _strip_docstrings(tree: ast.AST) -> ast.AST:
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                node.body = body[1:] or [ast.Pass()]
    return tree


def normalize_python(code: str) -> str:
    try:
        return ast.unparse(_strip_docstrings(ast.parse(code))).strip()
    except Exception:
        lines = [re.sub(r"#.*$", "", ln).rstrip() for ln in code.splitlines()]
        return "\n".join(ln for ln in lines if ln.strip())


@dataclass
class Chunk:
    start: int  # baris pertama (1-based, inklusif) di kode asli
    end: int    # baris terakhir (inklusif)
    text: str   # kode yang sudah dinormalisasi


MAX_BLOCK_LINES = 12


def _segments_from_ast(code: str):
    """Potong kode per fungsi/method; statement level modul dikelompokkan per blok."""
    tree = ast.parse(code)
    segs = []

    def add_stmt_run(stmts):
        run = []
        for st in stmts:
            if run and (st.end_lineno - run[0].lineno + 1) > MAX_BLOCK_LINES:
                segs.append((run[0].lineno, run[-1].end_lineno))
                run = []
            run.append(st)
        if run:
            segs.append((run[0].lineno, run[-1].end_lineno))

    def visit_body(stmts):
        pending = []
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                add_stmt_run(pending)
                pending = []
                start = min([d.lineno for d in st.decorator_list] + [st.lineno])
                segs.append((start, st.end_lineno))
            elif isinstance(st, ast.ClassDef):
                add_stmt_run(pending)
                pending = []
                visit_body(st.body)
            else:
                pending.append(st)
        add_stmt_run(pending)

    visit_body(tree.body)
    return segs


def _segments_by_lines(code: str):
    lines = code.splitlines()
    segs, start = [], None
    for i, ln in enumerate(lines, 1):
        if ln.strip():
            if start is None:
                start = i
            if i - start + 1 >= MAX_BLOCK_LINES:
                segs.append((start, i))
                start = None
        elif start is not None:
            segs.append((start, i - 1))
            start = None
    if start is not None:
        segs.append((start, len(lines)))
    return segs


def split_chunks(code: str) -> list[Chunk]:
    try:
        segs = _segments_from_ast(code)
    except Exception:
        segs = _segments_by_lines(code)
    lines = code.splitlines()
    chunks = []
    for start, end in sorted(segs):
        raw = "\n".join(lines[start - 1:end])
        text = normalize_python(textwrap.dedent(raw))
        if len([ln for ln in text.splitlines() if ln.strip()]) == 0:
            continue
        chunks.append(Chunk(start, end, text))
    return chunks

