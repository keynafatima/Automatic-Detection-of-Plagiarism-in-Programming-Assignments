import io
import os
import sys
import threading
import zipfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.model import CodeEncoder  # noqa: E402
from src.similarity import analyze  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
EXAMPLES = ROOT / "examples" / "tugas_python"
MAX_FILES = 300
MAX_FILE_BYTES = 200_000

DEFAULT_WEIGHTS = [
    ROOT / "models" / "siamese_codebert_python.safetensors",
    ROOT / "model (1).safetensors",
]


def _weights_path() -> Path:
    env = os.environ.get("PLAGIARISM_MODEL")
    if env:
        return Path(env)
    for p in DEFAULT_WEIGHTS:
        if p.exists():
            return p
    raise FileNotFoundError(
        "File model tidak ditemukan. Taruh bobot model Python di "
        "models/siamese_codebert_python.safetensors atau set PLAGIARISM_MODEL."
    )


print(f"Memuat model dari {_weights_path()} (biasanya 5-30 detik, tunggu sampai muncul 'Uvicorn running')...", flush=True)
encoder = CodeEncoder(str(_weights_path()))
print(f"Model siap ({encoder.device}).")
lock = threading.Lock()

app = FastAPI(title="Pemeriksa Kemiripan Kode")


def _decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _collect(name: str, data: bytes, out: list[tuple[str, str]]):
    lower = name.lower()
    if lower.endswith(".zip"):
        try:
            zf = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            raise HTTPException(400, f"{name} bukan file zip yang valid.")
        found = []
        for info in zf.infolist():
            inner = info.filename
            base = inner.rsplit("/", 1)[-1]
            if info.is_dir() or "__MACOSX" in inner or base.startswith("."):
                continue
            if inner.lower().endswith(".py") and info.file_size <= MAX_FILE_BYTES:
                found.append((inner, _decode(zf.read(info))))
        # Buang folder induk yang sama di semua file (mis. "tugas3/andi.py" -> "andi.py").
        dirs = [n.split("/")[:-1] for n, _ in found]
        common = 0
        while dirs and all(len(d) > common and d[common] == dirs[0][common] for d in dirs):
            common += 1
        out.extend(("/".join(n.split("/")[common:]), c) for n, c in found)
    elif lower.endswith(".py"):
        if len(data) > MAX_FILE_BYTES:
            raise HTTPException(400, f"{name} terlalu besar (maks 200 KB).")
        out.append((name, _decode(data)))


def _unique_names(files):
    seen, result = {}, []
    for name, code in files:
        key = name
        if key in seen:
            seen[key] += 1
            stem, dot, ext = name.rpartition(".")
            key = f"{stem} ({seen[name]}).{ext}" if dot else f"{name} ({seen[name]})"
        else:
            seen[key] = 1
        result.append((key, code))
    return result


def _run(files):
    files = sorted(((n, c) for n, c in files if c.strip()), key=lambda f: f[0].lower())
    if len(files) < 2:
        raise HTTPException(400, "Butuh minimal 2 file .py untuk dibandingkan.")
    if len(files) > MAX_FILES:
        raise HTTPException(400, f"Maksimal {MAX_FILES} file sekali periksa.")
    with lock:
        return analyze(_unique_names(files), encoder)


@app.post("/api/analyze")
def api_analyze(files: list[UploadFile] = File(...)):
    collected: list[tuple[str, str]] = []
    for f in files:
        _collect(f.filename or "tanpa_nama.py", f.file.read(), collected)
    return _run(collected)


@app.post("/api/example")
def api_example():
    files = [(p.name, p.read_text(encoding="utf-8")) for p in sorted(EXAMPLES.glob("*.py"))]
    return _run(files)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
