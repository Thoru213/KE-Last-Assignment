# Memetic NSGA-II LTH — Penjadwalan Kuliah

## Menjalankan
Gunakan Python 3 dan pustaka standar. Letakkan dataset asli di direktori kerja.

```bash
python Memetic_NSGAII_LTH.py
```

Atau buka `Memetic_NSGAII_LTH.ipynb` dan jalankan semua sel berurutan. Untuk Colab, unggah dataset terlebih dahulu.

## Kontribusi
1. Fondasi, constraints, objective.
2. Inisialisasi, dominance, sorting, crowding, tournament dan survivor.
3. Constraint-aware heuristic crossover.
4. Mutation dengan relocate hill-climbing repair.
5. Integrasi, validasi, ekspor hasil.

Kode fungsi anggota 1–4 dipertahankan; fondasi yang berulang dan sel pengujian terpisah tidak disalin. Anggota 5 menggunakan RNG bersama, crossover per pasangan dan mutation per anak. Statistik direset sebelum run.

## Hasil seed 42
Populasi 60, 100 generasi, crossover 0.8, mutation 0.1. Seluruh 6000 offspring valid. Lima pasangan Pareto: (0,218), (1,178), (2,138), (3,98), (4,58). Repair 467/467 berhasil. Hasil ini bukan perbandingan dengan NSGA-II biasa. Acuan teoretis hanya untuk dataset asli.

## Output
- `hasil/pareto.csv`: pasangan objective unik pada front akhir.
- `hasil/jadwal_pareto.csv`: satu jadwal representatif per pasangan.
- `hasil/riwayat.csv`: minimum objective dan jumlah titik front unik per generasi.
- `hasil/statistik.json`: penghitung operator.

Laporan kelompok, video seluruh anggota, dan pengunggahan GitHub masih perlu diselesaikan.
