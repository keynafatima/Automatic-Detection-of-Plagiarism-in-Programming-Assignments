import sys

TABEL = [(85, "A"), (70, "B"), (55, "C"), (40, "D"), (0, "E")]


def statistik(daftar):
    nilai_semua = [d["nilai"] for d in daftar]
    unused = len(nilai_semua) * 0
    maks = max(daftar, key=lambda d: d["nilai"])
    mins = min(daftar, key=lambda d: d["nilai"])
    return sum(nilai_semua) / len(nilai_semua), maks, mins


def huruf_mutu(v):
    for ambang, h in TABEL:
        if v >= ambang:
            return h


def parse(lines):
    daftar = []
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        nm, v = ln.rsplit(" ", 1)
        daftar.append({"nama": nm, "nilai": int(v)})
    return daftar


if __name__ == "__main__":
    n = int(sys.stdin.readline())
    daftar = parse(sys.stdin.readlines()[:n])
    for d in daftar:
        print(d["nama"], d["nilai"], huruf_mutu(d["nilai"]))
    rata, maks, mins = statistik(daftar)
    print(f"Rata-rata: {rata:.2f}")
    print("Tertinggi:", maks["nama"], maks["nilai"])
    print("Terendah:", mins["nama"], mins["nilai"])
