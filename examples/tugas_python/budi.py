# Program rekap nilai
# dibuat oleh Budi

def ambil_input(jumlah):
    hasil = []
    for _ in range(jumlah):
        mhs, skor = input().split()
        hasil.append((mhs, int(skor)))
    return hasil


def tentukan_huruf(skor):
    if skor >= 85:
        return "A"
    elif skor >= 70:
        return "B"
    elif skor >= 55:
        return "C"
    elif skor >= 40:
        return "D"
    return "E"


def hitung_mean(hasil):
    jml = 0
    i = 0
    while i < len(hasil):
        jml = jml + hasil[i][1]
        i += 1
    return jml / len(hasil)


def main():
    jumlah = int(input())
    hasil = ambil_input(jumlah)
    mean = hitung_mean(hasil)
    paling_tinggi = max(hasil, key=lambda x: x[1])
    paling_rendah = min(hasil, key=lambda x: x[1])
    for mhs, skor in hasil:
        print(mhs, skor, tentukan_huruf(skor))
    print("Rata-rata: %.2f" % mean)
    print("Tertinggi:", paling_tinggi[0], paling_tinggi[1])
    print("Terendah:", paling_rendah[0], paling_rendah[1])


main()
