n = int(input())
nama_list = []
nilai_list = []
for i in range(n):
    s = input().split()
    nama_list.append(s[0])
    nilai_list.append(int(s[1]))

for i in range(n):
    v = nilai_list[i]
    g = "E"
    if v >= 85:
        g = "A"
    elif v >= 70:
        g = "B"
    elif v >= 55:
        g = "C"
    elif v >= 40:
        g = "D"
    print(nama_list[i], v, g)

print("Rata-rata: {:.2f}".format(sum(nilai_list) / n))
idx_max = nilai_list.index(max(nilai_list))
idx_min = nilai_list.index(min(nilai_list))
print("Tertinggi:", nama_list[idx_max], nilai_list[idx_max])
print("Terendah:", nama_list[idx_min], nilai_list[idx_min])
