# Tugas 3 - Rekap Nilai Mahasiswa
# Nama: Andi

def baca_data(n):
    data = []
    for _ in range(n):
        nama, nilai = input().split()
        data.append((nama, int(nilai)))
    return data


def hitung_grade(nilai):
    if nilai >= 85:
        return "A"
    elif nilai >= 70:
        return "B"
    elif nilai >= 55:
        return "C"
    elif nilai >= 40:
        return "D"
    return "E"


def rata_rata(data):
    total = 0
    for _, nilai in data:
        total += nilai
    return total / len(data)


def main():
    n = int(input())
    data = baca_data(n)
    rata = rata_rata(data)
    tertinggi = max(data, key=lambda x: x[1])
    terendah = min(data, key=lambda x: x[1])
    for nama, nilai in data:
        print(nama, nilai, hitung_grade(nilai))
    print("Rata-rata: %.2f" % rata)
    print("Tertinggi:", tertinggi[0], tertinggi[1])
    print("Terendah:", terendah[0], terendah[1])


main()
