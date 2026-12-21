# KE-Last-Assignment

Form untuk tugas terakhir Mata Kuliah Komputasi Evolusioner kelompok 3

Anggota:
1. Herdin Thorik Nurmaputra         23106050060
2. Muhammad Rayyan El Vann Afiq     23106050063
3. Achmad Al Ghazali                23106050029
4. Muhammad Akmal Sani Pratama      23106050036
5. Ahmad Huda Wattuqa               23106050068

# Pembagian Tugas Lima Anggota — Memetic NSGA-II LTH

Isi nama anggota sesuai kesepakatan. Setiap anggota bertanggung jawab atas coding, pengujian sederhana, penjelasan laporan, dan demonstrasi video bagiannya. Seluruh kode akhirnya digabungkan ke satu notebook dan diekspor menjadi script Python.

| Anggota | Nama | Tanggung jawab |
|---|---|---|
| 1 | 23106050060 | Dataset, kromosom, constraints, objective |
| 2 | 23106050063 | NSGA-II dasar |
| 3 | 23106050029 | Heuristic Crossover |
| 4 | 23106050036 | Mutation + Repair Local Search |
| 5 | 23106050068 | Integrasi, hasil, validasi akhir |

## Anggota 1 — Fondasi penjadwalan
**Tujuan:** menyediakan representasi dan fungsi yang digunakan semua anggota.

### Pekerjaan
1. Baca JSON dengan `json`; pahami `slots`, `rooms`, `courses`, `lecturer_preferences`.
2. Tetapkan kromosom list 12 tuple `(slot, room)` sesuai urutan mata kuliah; buat contoh jadwal lengkap valid untuk pengujian bersama.
3. Buat pemeriksaan panjang kromosom, indeks, bentrok ruang/dosen/kelompok, kapasitas, tipe ruang, Algoritma slot 0 dan Budi di Lab.
4. Buat pemeriksaan penempatan parsial untuk crossover/inisialisasi, tanpa menganggap gen yang belum diisi sebagai pelanggaran jadwal lengkap.
5. Buat fungsi daftar pelanggaran dengan kode aturan dan indeks mata kuliah yang terlibat, agar repair dapat memilih gen bermasalah. Hitung setiap konflik pasangan sekali per aturan secara konsisten.
6. Buat F1 (jumlah slot tidak disukai) dan F2 (jumlah kursi terbuang) untuk jadwal valid; jangan mengevaluasi jadwal invalid sebagai solusi Pareto.

### Fungsi yang diserahkan
```python
load_data(path)
get_violations(individu, data)
is_valid(individu, data)
can_place(partial, i, gene, data)
evaluate(individu, data)
```
### Pengujian dan target selesai
- [ ] Data terbaca: 12 mata kuliah, 8 slot, 4 ruang.
- [ ] Contoh jadwal lengkap valid tersedia dan menghasilkan F1/F2 yang dapat dicek manual.
- [ ] Contoh pelanggaran setiap HC terdeteksi, termasuk Algoritma di slot selain 0, Budi di ruang teori, dan Basis Data di Lab B.
- [ ] Pemeriksaan parsial dapat menolak konflik tanpa membutuhkan jadwal lengkap.

**Laporan/video:** jelaskan dataset, encoding, tujuh aturan, perhitungan F1/F2, serta demonstrasi jadwal valid dan invalid.

## Anggota 2 — NSGA-II dasar
**Tujuan:** menyediakan inisialisasi dan mekanisme seleksi multiobjective.

### Pekerjaan
1. Buat populasi awal valid melalui penyusunan acak bertahap menggunakan `can_place`; prioritaskan mata kuliah dengan pilihan terbatas, gunakan percobaan ulang/backtracking terbatas jika buntu. Laporkan kegagalan jika populasi tidak dapat dibentuk.
2. Implementasikan Pareto Dominance untuk minimisasi dua objective: tidak lebih buruk pada keduanya dan lebih baik minimal pada satu.
3. Implementasikan Non-Dominated Sorting untuk membagi indeks individu ke dalam front.
4. Hitung Crowding Distance per front dengan normalisasi rentang objective; tangani front kecil dan rentang nol.
5. Buat Binary Tournament Selection: rank rendah lebih baik, crowding tinggi lebih baik, tie dipilih acak.
6. Buat Survivor Selection: gabungkan parent dan offspring, isi populasi berdasarkan front, gunakan crowding jika front terakhir tidak muat seluruhnya.

### Fungsi yang diserahkan
```python
initialize_population(data, pop_size, rng)
dominates(a, b)
non_dominated_sort(scores)
crowding_distance(front, scores)
tournament_selection(population, ranks, distances, rng)
survivor_selection(population, offspring, data, pop_size)
```
### Pengujian dan target selesai
- [ ] Populasi awal berukuran sesuai konfigurasi dan seluruhnya valid.
- [ ] Untuk skor A=(0,218), B=(1,178), C=(2,138), D=(2,200), E=(3,250), front berturut-turut A/B/C, D, E.
- [ ] Skor sama tidak saling mendominasi; crowding tidak membagi dengan nol.
- [ ] Tournament mengikuti rank/crowding; survivor berjumlah tepat pop_size.

**Laporan/video:** jelaskan NSGA-II, Pareto dominance, sorting, crowding, parent selection dan survivor selection dengan contoh kecil. Tidak perlu membuat operator heuristik atau siklus utama sendiri.

## Anggota 3 — Heuristic Crossover
**Tujuan:** menghasilkan offspring dengan memanfaatkan aturan penjadwalan selama crossover.

### Pekerjaan
1. Terima dua parent valid. Buat anak baru tanpa mengubah parent.
2. Susun gen secara bertahap (Algoritma terlebih dahulu); coba penempatan dari kedua parent dengan urutan acak.
3. Gunakan `can_place` dari anggota 1 untuk menolak bentrok, ruang tidak sesuai, Algoritma di luar slot 0, dan Budi di luar Lab.
4. Jika kedua pilihan parent gagal, coba pasangan slot/ruang alternatif yang valid. Jika buntu, ulangi secara terbatas atau gunakan salinan parent valid.
5. Bentuk dua anak, periksa seluruh constraints dengan `is_valid`. Catat secara sederhana jumlah anak baru dan fallback agar dapat dibuktikan crossover tidak selalu menyalin parent.

### Fungsi yang diserahkan
```python
heuristic_crossover(parent1, parent2, data, rng)
```
Keluaran: tuple dua list kromosom valid. Untuk statistik, sepakati pencatatan sederhana dengan anggota 5 tanpa mengubah keluaran inti.

### Pengujian dan target selesai
- [ ] Dua parent valid menghasilkan dua anak valid dan parent tidak berubah.
- [ ] Contoh konflik pilihan gen pertama berhasil ditangani dengan pilihan lain.
- [ ] Contoh kedua pilihan gagal ditangani dengan alternatif atau fallback.
- [ ] Algoritma tetap slot 0; kedua mata kuliah Budi berada di Lab yang sesuai kapasitas.
- [ ] Tunjukkan minimal satu anak yang berbeda dari kedua parent dan menggabungkan penempatan keduanya.

**Laporan/video:** jelaskan perbedaan crossover biasa dan constraint-aware crossover, tunjukkan dua parent, keputusan heuristik, offspring, dan validasinya.

## Anggota 4 — Mutation dan Repair Local Search
**Tujuan:** mengintegrasikan pencarian lokal untuk memperbaiki pelanggaran akibat mutation.

### Pekerjaan
1. Buat salinan individu valid, lalu ubah slot/ruang satu gen secara acak. Mutation boleh menimbulkan pelanggaran agar repair dapat bekerja.
2. Gunakan `get_violations` untuk menentukan jumlah pelanggaran V dan mata kuliah yang terlibat.
3. Buat Relocate Local Search: coba pasangan slot/ruang alternatif untuk gen yang bermasalah. Pilih perubahan yang mengurangi V (Hill Climbing sederhana); jika beberapa pilihan sama baik, pilih salah satu secara acak.
4. Ulangi hingga V=0, tidak ada perbaikan, atau maksimal 20 iterasi (usulan). Swap opsional, tidak perlu metode lain jika Relocate cukup.
5. Jika repair gagal, tolak mutation dan gunakan salinan individu valid sebelum mutation. Jika hasil mutation sudah valid, langsung pertahankan.
6. Gabungkan repair di dalam `mutate_and_repair`, bukan setelah evolusi selesai. Catat status repair dicoba/berhasil/gagal untuk anggota 5.

### Fungsi yang diserahkan
```python
mutate(individu, data, rng)
repair_local_search(individu, data, rng, max_steps=20)
mutate_and_repair(individu, data, rng, max_steps=20)
```
`mutate` menghasilkan kandidat baru; `repair_local_search` menghasilkan kandidat terbaik yang ditemukan (mungkin belum valid); `mutate_and_repair` mengembalikan kromosom valid, dengan fallback bila perlu. Jangan mengubah input asli.

### Pengujian dan target selesai
- [ ] Contoh Algoritma keluar slot 0 berhasil diperbaiki pada kasus yang memungkinkan.
- [ ] Contoh Budi di ruang teori, kapasitas kurang, dan bentrok ruang/dosen/kelas diuji.
- [ ] Tampilkan contoh nyata V sebelum dan sesudah repair, minimal satu kasus berhasil mencapai V=0.
- [ ] Kandidat valid tidak diperbaiki tanpa kebutuhan; kegagalan repair mengembalikan individu valid sebelum mutation.
- [ ] Tidak ada loop tanpa batas; parent/input asli tidak berubah.

**Laporan/video:** jelaskan mutation, neighborhood Relocate, ukuran pelanggaran, aturan penerimaan, stopping criteria, fallback, dan demonstrasi repair sebelum/sesudah.

## Anggota 5 — Integrasi Memetic NSGA-II LTH dan hasil
**Tujuan:** mengimplementasikan siklus utama dan memastikan seluruh komponen berjalan bersama.

### Pekerjaan
1. Siapkan notebook, konfigurasi awal (60 individu, 100 generasi, crossover 0.8 per pasangan, mutation 0.1 per anak, seed 42), dan satu RNG.
2. Panggil inisialisasi, evaluasi, ranking/crowding, dan parent selection dari anggota 1–2.
3. Untuk setiap pasangan, panggil heuristic crossover sesuai probabilitas; jika tidak, gunakan salinan parent. Untuk tiap anak, panggil mutate_and_repair sesuai probabilitas. Bentuk tepat pop_size offspring.
4. Validasi anak sebelum evaluasi; jika ada invalid, telusuri dan perbaiki bersama pemilik operator. Gabungkan parent/offspring dan lakukan survivor selection. Ulangi sampai generasi terakhir.
5. Catat minimum F1/F2, jumlah valid, pemanggilan crossover/mutation, repair dicoba/berhasil/gagal. Jangan menyamakan jumlah mutation dengan jumlah repair; repair hanya diperlukan ketika kandidat invalid.
6. Ambil front pertama populasi akhir; tampilkan pasangan objective unik, minimal satu jadwal lengkap dengan hari/waktu, mata kuliah, dosen, kelas, ruang. Jelaskan trade-off tanpa memilih solusi terbaik mutlak.
7. Validasi seluruh solusi front akhir. Jalankan notebook dari awal, ekspor script Python, cek script, dan koordinasikan pengumpulan GitHub, laporan, video.

### Fungsi yang diserahkan
```python
run_memetic_nsga2(data, pop_size, generations, rng,
                 crossover_rate=0.8, mutation_rate=0.1)
display_pareto_front(population, data)
display_schedule(individu, data)
validate_final_results(population, data)
```
### Pengujian dan target selesai
- [ ] Notebook dan script berjalan sampai akhir; populasi tetap berukuran sesuai konfigurasi.
- [ ] Bukti operator heuristik dipanggil selama evolusi; statistik sesuai kejadian aktual.
- [ ] Semua solusi Pareto akhir valid; tabel F1/F2 dan jadwal lengkap tersedia.
- [ ] Hasil dapat dijelaskan; tidak ada klaim lebih unggul dari NSGA-II lama tanpa eksperimen.
- [ ] Repo kelompok, laporan, dan video siap dikumpulkan bersama.

**Laporan/video:** jelaskan siklus Memetic NSGA-II, letak LTH, konfigurasi, hasil, validasi, pembahasan, dan kesimpulan.

## Kesepakatan sederhana agar kode kompatibel
- `data` adalah dict hasil pembacaan JSON asli; `individu` adalah list tuple integer 12 gen. `partial` adalah list 12 elemen dengan `None` untuk gen belum terisi; `can_place` memeriksa penempatan pada indeks i terhadap gen lain yang sudah diisi.
- `get_violations` mengembalikan list pasangan `(kode, tuple_indeks_gen)`; `is_valid` bernilai bool; `evaluate` mengembalikan tuple `(F1,F2)` dan hanya menerima individu valid. Skor repair adalah panjang daftar pelanggaran.
- `scores` adalah list tuple objective; `non_dominated_sort` mengembalikan list front berisi indeks individu; `crowding_distance` mengembalikan dict indeks ke jarak; `ranks` dan `distances` dipetakan ke indeks populasi. Tournament mengembalikan salinan individu terpilih; survivor mengembalikan list individu.
- Gunakan `rng` yang diberikan, bukan seed ulang di dalam operator. Salin list sebelum modifikasi. Fungsi stokastik memakai pustaka standar Python.
- Nama fungsi di atas adalah usulan awal; perubahan harus disepakati bersama sebelum integrasi. Statistik operator dapat disepakati sebagai pencatatan sederhana bersama anggota 5.

## Koordinasi dan penyerahan
| Tahap | Penanggung jawab | Hasil |
|---|---|---|
| Persiapan | Semua, dipimpin anggota 1 | Format kromosom, fungsi, contoh data |
| Coding paralel | 1–4; 5 menyiapkan siklus utama | Fungsi masing-masing dan contoh pengujian |
| Integrasi | 5 dibantu 1–4 | Notebook berjalan utuh |
| Validasi | Semua | Hasil valid dan bukti heuristik |
| Pengumpulan | Semua | Script, laporan, video, satu repo |

Setiap anggota menyerahkan potongan kode yang sudah diuji, contoh output, serta penjelasan singkat untuk laporan. Anggota 5 menggabungkan, tetapi pemilik setiap bagian tetap bertanggung jawab memperbaiki error bagiannya. Tidak perlu membuat eksperimen terpisah per anggota atau struktur banyak modul. Pembagian ini merupakan usulan kerja, bukan kewajiban tambahan dari dosen.
