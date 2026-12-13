"""Skor kemiripan antar file, pencocokan potongan kode (highlight), dan pengelompokan."""
from itertools import combinations

import torch

from .cluster import find_groups
from .model import CodeEncoder
from .preprocess import normalize_python, split_chunks

# Threshold hasil tuning di data validasi (training_metadata.json model Python).
THRESHOLD = 0.88
# Di bawah threshold tapi masih cukup dekat: tampilkan sebagai "Perlu dicek".
REVIEW_THRESHOLD = 0.80
# Potongan kode (fungsi/blok) dianggap sama kalau skornya setidaknya segini.
# Lebih ketat dari threshold file karena potongan pendek cenderung mirip satu sama lain.
CHUNK_THRESHOLD = 0.95
# Coverage = porsi baris file yang punya pasangan potongan mirip di file lain.
# Menangkap plagiat yang urutan fungsinya diacak (skor file bisa turun drastis).
HIGH_COVERAGE = 0.70
REVIEW_COVERAGE = 0.40
# Potongan yang terlalu pendek (mis. hanya `n = int(input())`) tidak di-highlight.
MIN_CHUNK_CHARS = 40


def level_of(score: float, coverage: list[float]) -> str:
    if score >= THRESHOLD or min(coverage) >= HIGH_COVERAGE:
        return "high"
    if score >= REVIEW_THRESHOLD or max(coverage) >= REVIEW_COVERAGE:
        return "review"
    return "low"


def _nonblank_lines(code: str, start: int, end: int) -> set[int]:
    lines = code.splitlines()
    return {i for i in range(start, end + 1) if i - 1 < len(lines) and lines[i - 1].strip()}


def _match_blocks(chunks_a, chunks_b, emb_a, emb_b):
    if not chunks_a or not chunks_b:
        return []
    sims = emb_a @ emb_b.T
    cands = []
    for i, ca in enumerate(chunks_a):
        if len(ca.text) < MIN_CHUNK_CHARS:
            continue
        for j, cb in enumerate(chunks_b):
            if len(cb.text) < MIN_CHUNK_CHARS:
                continue
            s = float(sims[i, j])
            if s >= CHUNK_THRESHOLD:
                cands.append((s, i, j))
    cands.sort(reverse=True)
    used_a, used_b, blocks = set(), set(), []
    for s, i, j in cands:
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        blocks.append({
            "a": [chunks_a[i].start, chunks_a[i].end],
            "b": [chunks_b[j].start, chunks_b[j].end],
            "score": round(s, 4),
        })
    blocks.sort(key=lambda b: b["a"][0])
    return blocks


def _coverage(code: str, ranges) -> float:
    total = _nonblank_lines(code, 1, len(code.splitlines()))
    if not total:
        return 0.0
    covered = set()
    for s, e in ranges:
        covered |= _nonblank_lines(code, s, e)
    return round(len(covered & total) / len(total), 4)


def analyze(files: list[tuple[str, str]], encoder: CodeEncoder) -> dict:
    names = [n for n, _ in files]
    codes = [c for _, c in files]
    n = len(files)

    file_emb = encoder.embed([normalize_python(c) for c in codes])
    matrix = (file_emb @ file_emb.T).clamp(-1, 1)

    chunks = [split_chunks(c) for c in codes]
    flat = [ch.text for cs in chunks for ch in cs]
    flat_emb = encoder.embed(flat) if flat else torch.empty(0, 768)
    chunk_emb, k = [], 0
    for cs in chunks:
        chunk_emb.append(flat_emb[k:k + len(cs)])
        k += len(cs)

    pairs, edges = [], []
    for i, j in combinations(range(n), 2):
        score = float(matrix[i, j])
        blocks = _match_blocks(chunks[i], chunks[j], chunk_emb[i], chunk_emb[j])
        coverage = [
            _coverage(codes[i], [b["a"] for b in blocks]),
            _coverage(codes[j], [b["b"] for b in blocks]),
        ]
        lvl = level_of(score, coverage)
        if lvl == "high":
            edges.append((i, j))
        pairs.append({
            "a": i,
            "b": j,
            "score": round(score, 4),
            "level": lvl,
            "coverage": coverage,
            "blocks": blocks,
        })
    rank = {"high": 0, "review": 1, "low": 2}
    pairs.sort(key=lambda p: (rank[p["level"]], -max(p["score"], min(p["coverage"]))))

    return {
        "files": [{"name": nm, "code": c} for nm, c in zip(names, codes)],
        "matrix": [[round(float(v), 4) for v in row] for row in matrix],
        "pairs": pairs,
        "groups": find_groups(n, edges),
        "threshold": THRESHOLD,
        "review_threshold": REVIEW_THRESHOLD,
    }
