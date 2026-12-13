class Mahasiswa:
    def __init__(self, nama, nilai):
        self.nama = nama
        self.nilai = nilai

    def grade(self):
        batas = {"A": 85, "B": 70, "C": 55, "D": 40}
        for huruf, minimum in batas.items():
            if self.nilai >= minimum:
                return huruf
        return "E"


class Kelas:
    def __init__(self):
        self.anggota = []

    def tambah(self, mhs):
        self.anggota.append(mhs)

    def rata(self):
        return sum(m.nilai for m in self.anggota) / len(self.anggota)

    def terbaik(self):
        return sorted(self.anggota, key=lambda m: -m.nilai)[0]

    def terburuk(self):
        return sorted(self.anggota, key=lambda m: m.nilai)[0]


kelas = Kelas()
for _ in range(int(input())):
    a, b = input().split()
    kelas.tambah(Mahasiswa(a, int(b)))

for m in kelas.anggota:
    print(m.nama, m.nilai, m.grade())
print("Rata-rata: %.2f" % kelas.rata())
t, r = kelas.terbaik(), kelas.terburuk()
print("Tertinggi:", t.nama, t.nilai)
print("Terendah:", r.nama, r.nilai)
