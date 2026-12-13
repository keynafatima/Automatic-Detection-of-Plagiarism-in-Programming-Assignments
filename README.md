# Deteksi Plagiarisme Kode Antar File (Python/Java) dengan Siamese CodeBERT

> UAS Machine Learning: proyek kelompok
> Status: **Langkah 1 (dataset Python) selesai** · **Langkah 2 (baseline CodeBERT tanpa fine-tune) selesai** · berikutnya: training Siamese CodeBERT

---
## Gdrive: https://drive.google.com/drive/folders/1L6m9-GdlJqs_SxMNWpFIWS_-K41tWrOZ?usp=sharing
## 1. Latar Belakang

Dosen harus memeriksa banyak source code mahasiswa untuk menemukan tugas yang disalin. Pemeriksaan manual sulit karena plagiator biasanya mengganti nama variabel, mengubah format, atau menyusun ulang kode.

Proyek ini membangun aplikasi yang **membandingkan sekumpulan file kode yang di-upload** (misalnya 20 tugas mahasiswa), lalu menunjukkan **pasangan file mana yang mirip** beserta **bagian kode yang sama**.

**Impact:** mempercepat pemeriksaan kemiripan tugas pemrograman dalam jumlah besar.

---

## 2. Ruang Lingkup

| Aspek | Keputusan |
|---|---|
| Bahasa yang didukung | **Python** dan **Java** |
| Mode perbandingan | **Satu bahasa per sesi upload** (Python dengan Python, Java dengan Java). Tidak lintas bahasa. |
| Sumber pembanding | **Hanya antar file yang di-upload.** Tidak dibandingkan dengan kode di internet. |
| Model | **Siamese Network + CodeBERT** (sesuai proposal yang di-ACC) |
| Jenis metode | **Deep learning** (bagian dari machine learning) |
| Compute | Google Colab / Kaggle (GPU gratis) |
| Starter code dosen | Fitur opsional untuk mengecualikan template, karena biasanya tidak ada starter code |

### Deliverable yang dikumpulkan
- [ ] Source code
- [ ] Dataset
- [ ] UI (aplikasi)
- [ ] Paper

---

## 3. Alur Aplikasi

```
Upload N file (.py atau .java)
        │
        ▼
Preprocessing (hapus komentar, rapikan spasi, tokenisasi)
        │
        ▼
Encode tiap file → embedding (Siamese CodeBERT), cukup 1x per file
        │
        ▼
Bandingkan semua pasangan → N·(N-1)/2 pasangan (20 file = 190 pasangan)
        │
        ▼
Output:
  1. Daftar pasangan + skor kemiripan (diurutkan dari tertinggi)
  2. Heatmap matriks kemiripan semua file
  3. Cluster: kelompok file yang saling mirip (misal A–B–C)
  4. Tampilan side-by-side dengan highlight bagian yang mirip
```

---

## 4. Dataset


### Sumber: Project CodeNet (IBM)
Dipakai dua subset benchmark-nya:
- **Python800**: 800 soal × 300 solusi Python (±240.000 kode)
- **Java250**: 250 soal × 300 solusi Java (±75.000 kode)

Isinya solusi asli dari situs competitive programming (AtCoder/AIZU), jadi kondisinya mirip tugas mahasiswa: banyak orang mengerjakan soal yang sama.

| Link | Keterangan |
|---|---|
| https://huggingface.co/datasets/qiankunmu/Project_CodeNet_Python800_and_Java250 | **Dipakai untuk download.** Mirror kecil (Python800 ±30,6 MB, Java250 ±14,6 MB). Unggahan pihak ketiga, bukan IBM. |
| https://github.com/IBM/Project_CodeNet | Repo resmi IBM: dokumentasi. Dataset lengkapnya 7,8 GB, tidak perlu. |
| https://arxiv.org/abs/2105.12655 | Paper CodeNet, **wajib disitasi** di paper kita. |

### ⚠️ Catatan penting: kenapa dataset pasangan dibuat sendiri
Di CodeNet/POJ-104, dua kode dianggap "mirip" kalau **menyelesaikan soal yang sama**. Itu **bukan plagiarisme**. Di tugas kuliah semua mahasiswa mengerjakan soal yang sama, jadi kalau model dilatih dengan label itu, semua mahasiswa bisa ditandai plagiat.

Karena itu kita **membangun dataset pasangan sendiri** dari CodeNet:

| Jenis pasangan | Cara buat | Label |
|---|---|---|
| **Plagiat** | 1 kode asli + versi yang diubah otomatis (lihat transformasi di bawah) | `1` |
| **Tidak plagiat (sulit)** | 2 solusi berbeda untuk **soal yang sama** | `0` |
| **Tidak plagiat (mudah)** | 2 solusi dari **soal berbeda** | `0` |

**Transformasi plagiat otomatis** (meniru trik mahasiswa):
- Ganti nama variabel/fungsi
- Hapus, tambah, atau ubah komentar
- Ubah format (spasi, indentasi, baris kosong)
- Ubah urutan fungsi/statement yang tidak saling bergantung
- `for` ↔ `while`
- Tambah kode yang tidak dipakai (dead code), misalnya `print` debug atau variabel tidak terpakai

Tidak perlu memakai semua kode. Cukup **sampel puluhan ribu pasangan** supaya training di Colab/Kaggle tidak terlalu lama. Default di notebook: train 20.000, val 2.500, test 2.500 pasangan, dengan komposisi 50% positif, 30% negatif sulit, 20% negatif mudah.

**Pengaman kualitas dataset** (sudah diterapkan di `01_dataset.ipynb`):
- **Filter kode:** kode yang tidak bisa di-parse (syntax error/Python 2), terlalu pendek (< 3 baris), atau terlalu panjang (> 4000 karakter) dibuang.
- **Hapus duplikat:** kode yang identik setelah dinormalisasi dibuang, baik di soal yang sama maupun lintas soal.
- **Filter near-duplicate:** pasangan "soal sama" yang strukturnya hampir identik (`struct_sim ≥ 0,85`) tidak dijadikan negatif, karena di CodeNet sendiri bisa jadi memang hasil menyalin.
- **Anti-shortcut:** 50% pasangan negatif juga diberi transformasi di satu sisi, supaya model tidak sekadar belajar "ada bekas transformasi = plagiat".
- **Normalisasi kedua sisi:** di notebook training, `normalize_python()` (hapus komentar/docstring + seragamkan format) **wajib** diterapkan ke kedua kode sebelum masuk model, supaya model tidak belajar gaya format sebagai tanda plagiat.
- **Validasi transformasi:** semua transformasi sudah diuji; kode hasil transformasi tetap bisa dijalankan dan outputnya sama dengan kode asli.

**Format output** (`pairs/train.jsonl`, `val.jsonl`, `test.jsonl`, satu baris = satu pasangan):

| Kolom | Isi |
|---|---|
| `pair_id` | ID pasangan, misal `train_000123` |
| `label` | 1 = plagiat, 0 = bukan |
| `pair_type` | `positive` / `hard_negative` / `easy_negative` |
| `clone_type` | `type1` / `type2` / `type3` (hanya untuk positif) |
| `transforms_a`, `transforms_b` | daftar transformasi yang diterapkan ke tiap sisi |
| `problem_a/b`, `sub_a/b` | ID soal & submission asal |
| `struct_sim` | kemiripan struktur token 0–1 (untuk analisis, **bukan** label) |
| `code_a`, `code_b` | kode mentah (belum dinormalisasi) |

Pembagian: **train / validation / test berdasarkan soal**, supaya soal di test set tidak pernah dilihat saat training. Tambahan opsional: test set kecil buatan sendiri (kode yang sengaja diplagiat manual) untuk demo.

---

## 5. Definisi & Indikator Plagiarisme

### Taksonomi code clone (Roy & Cordy, 2007)

| Tipe | Ciri | Contoh | Plagiat? |
|---|---|---|---|
| **Type-1** | Identik, hanya beda spasi/indentasi/komentar | Copy-paste lalu rapikan format | ✅ Ya |
| **Type-2** | Struktur sama, nama variabel/fungsi/literal diganti | `total` → `jumlah` | ✅ Ya |
| **Type-3** | Ada baris yang ditambah, dihapus, atau diubah | Tambah `print`, ubah urutan, `for` → `while` | ✅ Ya |
| **Type-4** | Fungsi sama, cara nulis beda total | Dua mahasiswa mengerjakan soal yang sama secara mandiri | ❌ Tidak |

**Definisi di proyek ini: Type-1 sampai Type-3 = plagiat, Type-4 = bukan plagiat.**

### Sinyal yang dipakai sistem
1. **Skor kemiripan Siamese CodeBERT (indikator utama):** cosine similarity antara embedding dua file (0–1).
2. **Coverage:** persentase blok/fungsi di file A yang punya pasangan mirip di file B (misal "78% kode A mirip B"), dihitung dari embedding CodeBERT per potongan kode. Ini juga jadi dasar highlight.

### Cara memutuskan
- **Threshold** ditentukan dari data validasi (misal yang menghasilkan F1 terbaik), bukan dipilih asal.
- **Level hasil:** 🔴 Tinggi, 🟡 Perlu dicek, 🟢 Aman.
- **(Opsional)** Bandingkan dengan rata-rata batch: tandai pasangan yang skornya jauh di atas rata-rata (outlier). Ini berguna kalau soalnya sederhana dan semua file cenderung mirip.

> Sistem memberi **indikasi**. Keputusan akhir tetap di dosen, dan highlight disediakan sebagai bukti.

---

## 6. Arsitektur Model

```
   Kode A                    Kode B
     │                         │
 Preprocessing             Preprocessing
     │                         │
 ┌────────┐  bobot sama   ┌────────┐
 │CodeBERT│◄─────────────►│CodeBERT│     ← Siamese (shared weights)
 └────────┘               └────────┘
     │ mean pooling            │ mean pooling
     ▼                         ▼
 embedding A              embedding B
          \               /
         cosine similarity  → skor 0–1
```

- **Encoder:** `microsoft/codebert-base` (sudah dilatih awal dengan Python & Java, jadi cocok)
- **Loss:** contrastive loss / cosine embedding loss
- **Fine-tuning:** di GPU Colab/Kaggle
- **Batas input:** 512 token. File yang lebih panjang dipecah per potongan (chunk).

### Highlight bagian yang mirip
CodeBERT hanya memberi **satu skor per pasangan file**. Untuk highlight:
1. Pecah kode per **fungsi** (Python: modul `ast`; Java: `javalang`) atau per **blok beberapa baris**.
2. Buat embedding tiap potongan, lalu bandingkan antar file.
3. Potongan yang skornya di atas threshold di-highlight berdampingan.

### Clustering
File dihubungkan kalau skornya di atas threshold, lalu dicari kelompoknya (connected components / agglomerative clustering). Contoh hasil: "Grup 1: A, B, C saling mirip".

---

## 7. Evaluasi (untuk paper)

Fokus: **model yang disetujui (Siamese Network / CodeBERT)**. Pembanding utama adalah CodeBERT sebelum dan sesudah fine-tuning Siamese.

| # | Model | Peran |
|---|---|---|
| 1 | CodeBERT **tanpa** fine-tuning (embedding + cosine) | Pembanding (titik awal) |
| 2 | **Siamese CodeBERT fine-tuned** | **Model utama** |

**Pertanyaan paper:** seberapa besar fine-tuning Siamese meningkatkan kemampuan CodeBERT mendeteksi plagiat kode?

**Metrik:** Precision, Recall, F1-score, ROC-AUC, PR-AUC

**Analisis tambahan:**
- Recall per tipe clone (Type-1/2/3) & per jenis transformasi
- **False positive rate di hard_negative**: solusi mandiri soal yang sama yang salah dituduh plagiat
- **Uji realistis:** 10–20 plagiat manual buatan kelompok (bukan dari generator otomatis)
- **Simulasi kelas:** 20–30 solusi satu soal + beberapa plagiat disisipkan, lalu dicek apakah plagiat muncul di urutan teratas (precision@k). Ini sesuai cara aplikasi dipakai.

---

## 8. Tech Stack

| Bagian | Tools |
|---|---|
| Bahasa | Python |
| Deep learning | PyTorch, Hugging Face `transformers` |
| Parsing kode | `ast` (Python), `javalang` (Java) |
| Metrik | `scikit-learn` |
| Visualisasi | `matplotlib` / `plotly` (heatmap) |
| UI | **Gradio** (bisa jalan langsung dari Colab dengan link share) atau Streamlit, *belum diputuskan* |
| Compute | Google Colab / Kaggle |

---

## 9. Usulan Struktur Repo

```
.
├── README.md
├── data/
│   ├── raw/                # CodeNet Python800 & Java250 (tidak di-commit, terlalu besar)
│   └── pairs/              # dataset pasangan hasil generate (train/val/test)
├── notebooks/
│   ├── 01_dataset.ipynb    # download, eksplorasi, generate pasangan plagiat
│   ├── 02_baseline.ipynb   # CodeBERT tanpa fine-tune (pembanding; saat ini ada di bagian 2 notebook 01)
│   ├── 03_training.ipynb   # fine-tuning Siamese CodeBERT
│   └── 04_evaluation.ipynb # metrik, perbandingan, analisis
├── src/
│   ├── preprocess.py       # hapus komentar, normalisasi
│   ├── transforms.py       # transformasi plagiat otomatis + normalize_python (dihasilkan oleh 01_dataset.ipynb)
│   ├── transforms_java.py  # transformasi plagiat Java + normalize_java (bagian 3 notebook)
│   ├── model.py            # Siamese CodeBERT
│   ├── similarity.py       # skor pasangan, chunk matching (highlight)
│   └── cluster.py          # clustering file
├── app/
│   └── app.py              # UI (Gradio/Streamlit)
└── paper/
```

---

## 10. Langkah Pengerjaan (Step by Step)

Tiap langkah menghasilkan sesuatu yang dipakai langkah berikutnya.

### Langkah 0: Persiapan (sekali saja)
- Buat **repo GitHub** kelompok, taruh README.md ini di root, undang semua anggota.
- Siapkan akun **Kaggle**, disarankan untuk training: ada kuota GPU mingguan dan sesinya lebih stabil daripada Colab gratis yang sering terputus.
- Kesepakatan: **kerjakan Python dulu sampai seluruh alur jalan, baru tambah Java.** Langkahnya sama, hanya ganti dataset dan aturan transformasinya.

### Langkah 1: Dataset (`notebooks/01_dataset.ipynb`)
1. Download Python800 dari Hugging Face, lalu ekstrak.
2. Eksplorasi: jumlah soal, jumlah solusi, distribusi panjang kode dalam token (cek berapa yang lebih dari 512 token).
3. Tulis **fungsi transformasi plagiat**: rename variabel, hapus/ubah komentar, ubah format, `for`→`while`, tambah dead code, ubah urutan fungsi.
4. Generate pasangan: positif (asli vs hasil transformasi), negatif sulit (soal sama), negatif mudah (soal beda).
5. Split **per soal** jadi train/val/test, simpan sebagai CSV/JSONL.

**Hasil:** file dataset pasangan (sekaligus deliverable "dataset").

**Cara menjalankan `01_dataset.ipynb`:**
1. Upload notebook ke Kaggle (atau Colab).
2. Kaggle: nyalakan *Settings → Internet → On*. **GPU tidak perlu** untuk notebook ini.
3. *Run All*. Kalau mau uji cepat dulu, kecilkan `N_PAIRS` di sel konfigurasi.
4. Hasilnya: folder `pairs/`, file `transforms.py`, dan `dataset_pairs_python.zip`.
5. Kaggle: klik **Save Version**, lalu di notebook berikutnya pasang lewat *Add Input → Notebook Output*. Colab: sel terakhir otomatis menyalin zip ke Google Drive `MyDrive/UAS_ML/` (izinkan akses Drive saat diminta).
6. Cek bagian "Cek Kualitas Dataset": `struct_sim` pasangan positif harus jelas lebih tinggi daripada negatif.

**Dataset Java** (bagian 3 notebook, cell ditempel setelah bagian Python):
- Sumber: **Project CodeNet Java250** (250 soal × 300 solusi) dari mirror Hugging Face yang sama.
- Alur sama dengan Python: filter → hapus duplikat → split per soal → pasangan 50/30/20 → simpan `pairs_java/` + `dataset_pairs_java.zip` (otomatis disalin ke Drive).
- Filter: kode harus bisa di-parse `javalang`, minimal 5 baris (Java lebih panjang karena import/class/main), maksimal 6000 karakter.
- Transformasi Java (`transforms_java.py`):

| Transformasi | Tipe | Contoh |
|---|---|---|
| `comments` | Type-1 | hapus komentar asli, tambah komentar acak |
| `format` | Type-1 | gaya kurung `{` sebaris ↔ baris baru, baris kosong, spasi |
| `rename` | Type-2 | ganti nama variabel/parameter/method (kecuali `main`, method override, nama class) |
| `for_to_while` | Type-3 | `for(init;cond;upd){...}` → `{ init; while(cond){... upd;} }` |
| `increment` | Type-3 | `i++;` ↔ `i += 1;`, `x = x + e;` → `x += e;` |
| `if_swap` | Type-3 | `if (c) {A} else {B}` → `if (!(c)) {B} else {A}` |
| `dead_code` | Type-3 | sisipkan variabel tak terpakai / `if (false)` di awal method |
| `reorder_methods` | Type-3 | acak urutan method di dalam class |

- `normalize_java()`: hapus komentar & seragamkan format, wajib dipakai ke kedua sisi pasangan sebelum masuk model (sama seperti `normalize_python`).
- **Validasi:** semua transformasi diuji dengan meng-compile dan menjalankan kode hasil transformasi. Output 100% sama dengan kode asli, tidak ada yang gagal compile.

**Hasil run dataset Python (Colab):**

| | Hasil |
|---|---|
| Data mentah | 800 soal × 300 submission = 240.000 kode |
| Dibuang | 8.773 terlalu pendek · 4.098 tidak bisa di-parse · 2.296 duplikat · 277 terlalu panjang |
| Tersisa | 800 soal, 224.556 kode (94%) |
| Panjang token CodeBERT | median 141, **5,3% > 512 token** |
| Split per soal | train 640 · val 80 · test 80 soal |
| Pasangan | train 20.000 · val 2.500 · test 2.500 (50% positif / 30% negatif sulit / 20% negatif mudah) |
| Tipe clone (positif) | type1 ±18% · type2 ±29% · type3 ±53% |
| `struct_sim` rata-rata | positive **0,964** · hard_negative 0,514 · easy_negative 0,318 |

Dataset ini dipakai apa adanya untuk training Siamese CodeBERT.

> SyntaxWarning (`invalid escape sequence`, `invalid decimal literal`) yang muncul saat filtering itu normal: kode CodeNet ditulis dengan gaya lama. Bukan error, dan sudah disembunyikan di versi notebook terbaru.

### Langkah 2: Baseline CodeBERT tanpa fine-tune
Ukur kemampuan CodeBERT **apa adanya** (embedding mean pooling + cosine similarity, threshold dipilih di val) sebagai titik awal sebelum fine-tuning.
Kodenya ada di **bagian 2 notebook `01_dataset.ipynb`** (cell setelah bagian dataset).

**Hasil di test set:**

| Metrik | CodeBERT tanpa fine-tune |
|---|---|
| Precision | 0,941 |
| Recall | 0,926 |
| **F1** | **0,933** |
| ROC-AUC | 0,984 |

**Yang harus diperbaiki oleh fine-tuning Siamese:**
- **9,5%** solusi mandiri (hard_negative) salah dituduh plagiat
- Recall Type-2 baru **91,4%**, dan recall plagiat ganti nama variabel (`rename`) baru **88,5%**
- Recall Type-3 **90,3%**

**Baseline Java** (bagian 4 notebook): cara yang sama (CodeBERT pretrained, mean pooling + cosine, threshold dari val) di test set Java. Hasil disimpan ke `results_baseline_java/` + zip (disalin ke Drive).

**Hasil run dataset Java (Colab):**

| | Hasil |
|---|---|
| Data mentah | 250 soal × 300 submission = 75.000 kode |
| Dibuang | 240 terlalu panjang · 54 terlalu pendek · 28 tidak bisa di-parse · 2 duplikat |
| Tersisa | 250 soal, 74.676 kode (99,6%) |
| Panjang token CodeBERT | median 265, **15,0% > 512 token** (Python hanya 5,3%) |
| Split per soal | train 200 · val 25 · test 25 soal |
| Pasangan | train 20.000 · val 2.500 · test 2.500 (50/30/20) |
| `struct_sim` rata-rata | positive **0,964** · hard_negative 0,531 · easy_negative 0,435 |

**Hasil baseline CodeBERT tanpa fine-tune (test set):**

| Metrik | Python | Java |
|---|---|---|
| Precision | 0,941 | 0,931 |
| Recall | 0,926 | 0,873 |
| **F1** | **0,933** | **0,901** |
| ROC-AUC | 0,984 | 0,976 |
| FPR hard_negative | 9,5% | 10,5% |
| Recall Type-3 | 90,3% | **78,6%** |
| Threshold terbaik | 0,995 | 0,997 |

Temuan Java: recall paling rendah di `for_to_while` (**46,8%**) dan `increment` (69,7%), jadi perubahan struktur loop paling sering lolos. Threshold yang sangat tinggi (0,995–0,997) menunjukkan skor kemiripan CodeBERT pretrained berkumpul di dekat 1, belum terkalibrasi untuk tugas ini. Ini alasan fine-tuning Siamese.

> Catatan: notebook bagian 2 juga sempat menghitung TF-IDF dan winnowing. Hasil itu **tidak dipakai**: fokus proyek adalah model yang disetujui (Siamese Network / CodeBERT).

### Langkah 3: Training (`notebooks/03_training.ipynb`)
Fine-tune Siamese CodeBERT di GPU Kaggle, cari threshold terbaik di data validasi, simpan model (ke Kaggle Dataset/Google Drive/Hugging Face Hub).
**Hasil:** model yang sudah dilatih dan nilai threshold.

### Langkah 4: Evaluasi (`notebooks/04_evaluation.ipynb`)
Bandingkan CodeBERT tanpa fine-tune vs Siamese CodeBERT fine-tuned, analisis per tipe clone & transformasi, uji plagiat manual & simulasi kelas, buat grafik dan tabel.
**Hasil:** bahan bagian Hasil & Pembahasan di paper.

### Langkah 5: Mesin deteksi (`src/`)
Fungsi untuk: embedding semua file, matriks kemiripan, pecah per fungsi/blok untuk highlight (embedding CodeBERT per potongan), clustering.

### Langkah 6: UI (`app/app.py`)
Halaman upload banyak file, tabel pasangan dan skor, heatmap, cluster, dan tampilan side-by-side dengan highlight.

**Cara menjalankan (lokal):**
```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
# taruh bobot model Python di models/siamese_codebert_python.safetensors
# (atau set PLAGIARISM_MODEL=/path/ke/model.safetensors)
.venv/bin/python -m uvicorn app.app:app --port 8000
```
Buka http://localhost:8000. Saat pertama jalan, config & tokenizer `microsoft/codebert-base` diunduh dari Hugging Face (butuh internet sekali).

- Aplikasi memakai **model Python** (threshold 0.88 dari `training_metadata.json`). Model Python tidak bisa membedakan kode Java, jadi file Java tidak didukung di versi ini.
- Input: beberapa file `.py`, satu folder, atau `.zip` berisi `.py`.
- Status **Tinggi** kalau skor file ≥ 0.88 **atau** ≥ 70% baris di kedua file punya potongan kembar (skor potongan ≥ 0.95). Aturan kedua menangkap plagiat yang urutan fungsinya diacak, karena skor file-nya bisa turun jauh (lihat `reorder_funcs` di hasil evaluasi). **Perlu dicek** kalau skor ≥ 0.80 atau ≥ 40% baris di salah satu file kembar.
- File contoh untuk demo ada di `examples/tugas_python/` (plagiat: andi–budi–gita, citra–eko).

### Langkah 7: Uji coba & demo
Buat sekitar 10–20 file "tugas palsu" (sebagian sengaja diplagiat manual), jalankan di aplikasi, screenshot hasilnya untuk paper dan presentasi.

### Langkah 8: Paper
Bisa dicicil sejak awal: pendahuluan dan tinjauan pustaka tidak perlu menunggu hasil.

### Yang bisa dikerjakan paralel
| Jalur | Langkah | Catatan |
|---|---|---|
| Data & Model | 1 → 2 → 3 → 4 | Langkah 1 **harus selesai paling awal**, semua bergantung padanya |
| Aplikasi | 5 → 6 → 7 | Mulai dengan CodeBERT pretrained, ganti ke model fine-tuned setelah Langkah 3 selesai |
| Paper | 8 | Mulai dari pendahuluan & tinjauan pustaka |

---

## 11. Pembagian Kerja (4 orang)

3 orang mengerjakan bagian teknis, 1 orang khusus paper.

| Peran | Tugas | PIC |
|---|---|---|
| **1. Data & Baseline** | Jalankan `01_dataset.ipynb` (Python) · buat transformasi & dataset **Java** · baseline CodeBERT tanpa fine-tune | _isi_ |
| **2. Model & Evaluasi** | `03_training.ipynb`: fine-tune Siamese CodeBERT (Python, lalu Java), cari threshold, simpan model · `04_evaluation.ipynb`: bandingkan CodeBERT sebelum vs sesudah fine-tune, analisis per transformasi, simulasi kelas, grafik & tabel | _isi_ |
| **3. Aplikasi** | `src/` (similarity, highlight, clustering) · `app/` (UI Gradio/Streamlit) · demo | _isi_ |
| **4. Paper** | Tulis seluruh paper · tinjauan pustaka · urus repo GitHub & README · buat 10–20 file "tugas palsu" untuk demo · uji aplikasi sebagai "pengguna" (dosen) | _isi_ |

**Supaya penulis paper tidak menebak-nebak**, tiap anggota teknis wajib menyerahkan **catatan singkat** (boleh poin-poin) setiap selesai satu bagian:
- **Data & Baseline:** statistik dataset (jumlah soal/kode, yang terfilter, komposisi pasangan, grafik `struct_sim`) + hasil baseline
- **Model & Evaluasi:** arsitektur, hyperparameter, kurva loss, threshold, tabel & grafik hasil akhir
- **Aplikasi:** alur sistem + screenshot tiap fitur

### Alur kerja & ketergantungan
| Fase | Data & Baseline | Model & Evaluasi | Aplikasi | Paper |
|---|---|---|---|---|
| **Fase 1** | Jalankan dataset Python ⬅️ **paling duluan** | Siapkan kode training, uji dengan data kecil | UI + pipeline pakai CodeBERT pretrained | Pendahuluan, tinjauan pustaka, kerangka paper |
| **Fase 2** | Baseline CodeBERT di test set + dataset Java | Training penuh Python → serahkan model & threshold | Highlight (embedding per potongan) + clustering | Bab dataset & metodologi · buat file tugas palsu |
| **Fase 3** | Bantu uji aplikasi | Training Java + evaluasi lengkap | Pasang model fine-tuned, demo pakai tugas palsu | Bab hasil & rancangan sistem · uji aplikasi |
| **Fase 4** | Review paper | Review paper | Review paper | Abstrak, kesimpulan, finalisasi |

**Titik serah terima penting:**
- Data & Baseline → Model & Evaluasi: `pairs/*.jsonl` + `transforms.py` + hasil baseline
- Model & Evaluasi → Aplikasi: file model + nilai threshold
- Paper → Aplikasi: file tugas palsu untuk demo
- Semua → Paper: catatan singkat tiap bagian (lihat di atas)

Lihat detail tiap langkah di bagian 10.

---

## 12. To-Do & Hal yang Belum Diputuskan

- [x] Buat notebook `01_dataset.ipynb` (Python)
- [x] Jalankan `01_dataset.ipynb` (Python) dan simpan output-nya
- [x] Jalankan baseline CodeBERT tanpa fine-tune (F1 0,933)
- [ ] Buat & jalankan notebook training Siamese CodeBERT
- [ ] Buat 10–20 plagiat manual Python untuk uji realistis
- [x] Buat transformasi & cell dataset Java (sudah diuji compile & run)
- [x] Jalankan bagian 3 (dataset Java) & bagian 4 (baseline CodeBERT Java) di Colab
- [ ] Kirim catatan singkat hasil dataset & baseline (Python + Java) ke penulis paper
- [ ] Tentukan PIC tiap bagian
- [ ] Catat deadline: _isi_
- [ ] Pilih UI: Gradio atau Streamlit
- [ ] Tentukan jumlah pasangan dataset (ukuran sampel)
- [ ] Minta template/rubrik paper dari dosen (kalau ada)

---

## 13. Referensi

- Puri, R., et al. (2021). *CodeNet: A Large-Scale AI for Code Dataset for Learning a Diversity of Coding Tasks.* arXiv:2105.12655.
- Feng, Z., et al. (2020). *CodeBERT: A Pre-Trained Model for Programming and Natural Languages.* Findings of EMNLP 2020.
- Roy, C. K., & Cordy, J. R. (2007). *A Survey on Software Clone Detection Research.* Queen's University, Technical Report 2007-541.
