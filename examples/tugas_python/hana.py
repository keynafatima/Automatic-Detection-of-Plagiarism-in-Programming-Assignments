def konversi(nilai):
    return ("A" if nilai >= 85 else
            "B" if nilai >= 70 else
            "C" if nilai >= 55 else
            "D" if nilai >= 40 else "E")


jumlah = int(input())
rekap = {}
for _ in range(jumlah):
    nama, skor = input().split()
    rekap[nama] = int(skor)

for nama, skor in rekap.items():
    print(nama, skor, konversi(skor))

urut = sorted(rekap.items(), key=lambda kv: kv[1])
print("Rata-rata: %.2f" % (sum(rekap.values()) / jumlah))
print("Tertinggi:", *urut[-1])
print("Terendah:", *urut[0])
