import sys

GRADE = [(85, "A"), (70, "B"), (55, "C"), (40, "D"), (0, "E")]


def grade(x):
    for batas, huruf in GRADE:
        if x >= batas:
            return huruf


def proses(baris):
    mahasiswa = []
    for b in baris:
        b = b.strip()
        if not b:
            continue
        nama, nilai = b.rsplit(" ", 1)
        mahasiswa.append({"nama": nama, "nilai": int(nilai)})
    return mahasiswa


def ringkasan(mahasiswa):
    semua = [m["nilai"] for m in mahasiswa]
    atas = max(mahasiswa, key=lambda m: m["nilai"])
    bawah = min(mahasiswa, key=lambda m: m["nilai"])
    return sum(semua) / len(semua), atas, bawah


if __name__ == "__main__":
    n = int(sys.stdin.readline())
    mahasiswa = proses(sys.stdin.readlines()[:n])
    for m in mahasiswa:
        print(m["nama"], m["nilai"], grade(m["nilai"]))
    rata, atas, bawah = ringkasan(mahasiswa)
    print(f"Rata-rata: {rata:.2f}")
    print("Tertinggi:", atas["nama"], atas["nilai"])
    print("Terendah:", bawah["nama"], bawah["nilai"])
