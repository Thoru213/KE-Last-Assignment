Contoh NSGA-II untuk penyusunan jadwal kuliah dan alokasi ruang.

# NSGA II

Masalah memiliki aturan:
- satu ruang tidak boleh dipakai dua mata kuliah pada waktu yang sama;
- dosen dan kelas mahasiswa tidak boleh berada di dua tempat sekaligus;
- kapasitas serta tipe ruang harus sesuai.

Dua tujuan yang diminimalkan secara bersamaan:
1. penalti ketidaksesuaian waktu dengan preferensi dosen;
2. kursi ruang yang terbuang.

Data waktu, ruang, mata kuliah, dan preferensi dosen dibaca dari
``jadwal_kuliah.json``. Implementasi hanya memakai pustaka standar Python.

# Memetic Algorithm
Diberikan data 12 mata kuliah, 8 slot, dan 4 ruangan (seperti file JSON). Namun, terdapat 2 aturan tambahan:
- Aturan Khusus 1: Mata kuliah "Algoritma" wajib dijadwalkan di slot 0 (Senin 08.00-10.00).
- Aturan Khusus 2: Dosen "Budi" (Basis Data & Kecerdasan Buatan) hanya boleh mengajar di ruangan bertipe Lab (Lab A atau Lab B).

Terapkan Repair Heuristic (Local Search) di dalam proses mutasi dan Heuristic Crossover di proses crossover untuk memenuhi aturan khusus, dengan jenis hibridisasi LTH (Low-Level Teamwork Hybrid)

# Cara Pengerjaan
- Kerjakan dalam kelompok
- Buat laporan dan jelaskan solusi yang kamu berikan
- Buat video penjelasan dari solusi (tiap anggota harus menjelaskan)
- Script dimasukkan ke dalam repo github. Satu kelompok cukup satu repo