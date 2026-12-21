"""
Anggota 4 - Mutation dan Repair Local Search (Memetic NSGA-II LTH)

Isi file:
  BAGIAN A : fungsi fondasi Anggota 1 (disalin apa adanya agar file ini bisa
             dijalankan sendiri; saat integrasi cukup pakai satu salinan saja).
  BAGIAN B : kode Anggota 4 -> mutate, repair_local_search, mutate_and_repair.
  BAGIAN C : pengujian (jalankan:  python anggota4.py).

Butuh file jadwal_kuliah.json di folder yang sama.
"""
import json
import random

# =====================================================================
# BAGIAN A - FONDASI ANGGOTA 1 (tidak diubah)
# =====================================================================
NAMA_ALGORITMA = "Algoritma"
SLOT_ALGORITMA = 0
DOSEN_KHUSUS = "Budi"
RUANG_KHUSUS = ("Lab A", "Lab B")


def load_data(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for key in ("slots", "rooms", "courses", "lecturer_preferences"):
        if key not in data:
            raise KeyError(f"Key '{key}' tidak ada di {path}")
    _info(data)
    return data


_CACHE = {}


def _info(data):
    hit = _CACHE.get(id(data))
    if hit is not None and hit[0] is data:
        return hit[1]
    info = _build_info(data)
    _CACHE[id(data)] = (data, info)
    return info


def _build_info(data):
    courses, rooms = data["courses"], data["rooms"]
    room_names = [r["name"] for r in rooms]
    alg = [i for i, c in enumerate(courses) if c["name"] == NAMA_ALGORITMA]
    if len(alg) != 1:
        raise ValueError(f"Harus ada tepat satu '{NAMA_ALGORITMA}', ditemukan {len(alg)}")
    budi = {i for i, c in enumerate(courses) if c["lecturer"] == DOSEN_KHUSUS}
    if not budi:
        raise ValueError(f"Tidak ada mata kuliah dosen '{DOSEN_KHUSUS}'")
    labs = {room_names.index(n) for n in RUANG_KHUSUS}
    pref = {p["lecturer"]: set(p["slot_indices"]) for p in data["lecturer_preferences"]}
    return {
        "n_course": len(courses), "n_slot": len(data["slots"]), "n_room": len(rooms),
        "lecturer": [c["lecturer"] for c in courses],
        "group": [c["student_group"] for c in courses],
        "students": [c["students"] for c in courses],
        "need_type": [c["required_room_type"] for c in courses],
        "cap": [r["capacity"] for r in rooms],
        "room_type": [r["room_type"] for r in rooms],
        "alg": alg[0], "budi": budi, "labs": labs,
        "pref": [pref.get(c["lecturer"]) for c in courses],
    }


def _gene_format_ok(gene, info):
    if not isinstance(gene, (tuple, list)) or len(gene) != 2:
        return False
    s, r = gene
    if type(s) is not int or type(r) is not int:
        return False
    return 0 <= s < info["n_slot"] and 0 <= r < info["n_room"]


def _single_violations(i, gene, info):
    s, r = gene
    v = []
    if info["cap"][r] < info["students"][i]:
        v.append(("HC4", (i,)))
    if info["room_type"][r] != info["need_type"][i]:
        v.append(("HC5", (i,)))
    if i == info["alg"] and s != SLOT_ALGORITMA:
        v.append(("HC6", (i,)))
    if i in info["budi"] and r not in info["labs"]:
        v.append(("HC7", (i,)))
    return v


def _pair_violations(i, gi, j, gj, info):
    if gi[0] != gj[0]:
        return []
    pair = (min(i, j), max(i, j))
    v = []
    if gi[1] == gj[1]:
        v.append(("HC1", pair))
    if info["lecturer"][i] == info["lecturer"][j]:
        v.append(("HC2", pair))
    if info["group"][i] == info["group"][j]:
        v.append(("HC3", pair))
    return v


def get_violations(individu, data):
    info = _info(data)
    if not isinstance(individu, (list, tuple)) or len(individu) != info["n_course"]:
        return [("FORMAT", ())]
    bad = [("FORMAT", (i,)) for i, g in enumerate(individu) if not _gene_format_ok(g, info)]
    if bad:
        return bad
    v = []
    for i, g in enumerate(individu):
        v.extend(_single_violations(i, g, info))
    for i in range(len(individu)):
        for j in range(i + 1, len(individu)):
            v.extend(_pair_violations(i, individu[i], j, individu[j], info))
    return v


def is_valid(individu, data):
    return len(get_violations(individu, data)) == 0


def evaluate(individu, data):
    v = get_violations(individu, data)
    if v:
        raise ValueError(f"Jadwal tidak valid, tidak dievaluasi: {v}")
    info = _info(data)
    f1 = sum(1 for i, (s, _) in enumerate(individu)
             if info["pref"][i] is not None and s not in info["pref"][i])
    f2 = sum(info["cap"][r] - info["students"][i] for i, (_, r) in enumerate(individu))
    return (f1, f2)


# =====================================================================
# BAGIAN B - ANGGOTA 4: MUTATION + REPAIR LOCAL SEARCH
# =====================================================================
MAX_STEPS_DEFAULT = 20

# Statistik sederhana untuk Anggota 5 (dihitung dari kejadian aktual).
#   mutation        : berapa kali mutate_and_repair dipanggil (mutation dilakukan)
#   langsung_valid  : hasil mutation sudah valid -> repair tidak diperlukan
#   repair_dicoba   : hasil mutation invalid -> repair dijalankan
#   repair_berhasil : repair dicoba dan mencapai V=0
#   repair_gagal    : repair dicoba tetapi V>0 -> mutation ditolak (fallback)
# Selalu berlaku: repair_dicoba == repair_berhasil + repair_gagal
STATS = {"mutation": 0, "langsung_valid": 0,
         "repair_dicoba": 0, "repair_berhasil": 0, "repair_gagal": 0}


def reset_stats():
    for k in STATS:
        STATS[k] = 0


def _jumlah_pelanggaran(individu, data):
    """Ukuran pelanggaran V = panjang daftar pelanggaran."""
    return len(get_violations(individu, data))


def mutate(individu, data, rng):
    """Salin individu, lalu ubah slot dan ruang satu gen yang dipilih acak.
    Hasilnya boleh melanggar aturan (itu tugas repair). Input tidak diubah."""
    info = _info(data)
    kandidat = [tuple(g) for g in individu]
    i = rng.randrange(len(kandidat))
    lama = kandidat[i]
    while True:  # pastikan gen benar-benar berubah
        baru = (rng.randrange(info["n_slot"]), rng.randrange(info["n_room"]))
        if baru != lama:
            break
    kandidat[i] = baru
    return kandidat


def repair_local_search(individu, data, rng, max_steps=MAX_STEPS_DEFAULT):
    """Relocate Local Search (hill climbing sederhana).

    Tiap langkah:
      1. Hitung pelanggaran; kumpulkan gen yang terlibat.
      2. Untuk tiap gen bermasalah, coba semua pasangan (slot, ruang) lain.
      3. Terima langkah yang menurunkan V paling banyak (seri -> pilih acak).
    Berhenti bila V=0, tidak ada perbaikan, atau mencapai max_steps.
    Mengembalikan kandidat terbaik yang ditemukan (mungkin belum valid).
    Input tidak diubah.
    """
    info = _info(data)
    saat_ini = [tuple(g) for g in individu]
    v_saat_ini = get_violations(saat_ini, data)

    for _ in range(max_steps):
        if not v_saat_ini or any(k == "FORMAT" for k, _ in v_saat_ini):
            break
        bermasalah = sorted({i for _, idxs in v_saat_ini for i in idxs})

        terbaik_v = len(v_saat_ini)
        terbaik = []  # semua tetangga dengan V terbaik (untuk pilihan acak)
        for i in bermasalah:
            for s in range(info["n_slot"]):
                for r in range(info["n_room"]):
                    if (s, r) == saat_ini[i]:
                        continue
                    tetangga = saat_ini[:]
                    tetangga[i] = (s, r)
                    v_baru = _jumlah_pelanggaran(tetangga, data)
                    if v_baru < terbaik_v:
                        terbaik_v, terbaik = v_baru, [tetangga]
                    elif v_baru == terbaik_v and terbaik:
                        terbaik.append(tetangga)

        if not terbaik:  # tidak ada yang memperbaiki
            break
        saat_ini = rng.choice(terbaik)
        v_saat_ini = get_violations(saat_ini, data)

    return saat_ini


def mutate_and_repair(individu, data, rng, max_steps=MAX_STEPS_DEFAULT, stats=None):
    """Mutation + repair di dalam satu langkah. Selalu mengembalikan kromosom VALID.

    - Hasil mutation valid          -> langsung dipertahankan (tanpa repair).
    - Hasil mutation invalid        -> repair_local_search.
        * repair mencapai V=0       -> pakai hasil repair.
        * repair gagal              -> tolak mutation, kembalikan salinan individu asal.
    `individu` diasumsikan valid. Input tidak diubah.
    `stats` : dict statistik (default STATS global).
    """
    st = STATS if stats is None else stats
    asal = [tuple(g) for g in individu]
    kandidat = mutate(asal, data, rng)
    st["mutation"] += 1

    if is_valid(kandidat, data):
        st["langsung_valid"] += 1
        return kandidat

    st["repair_dicoba"] += 1
    hasil = repair_local_search(kandidat, data, rng, max_steps)
    if is_valid(hasil, data):
        st["repair_berhasil"] += 1
        return hasil

    st["repair_gagal"] += 1
    return asal  # fallback: individu valid sebelum mutation


# =====================================================================
# BAGIAN C - PENGUJIAN
# =====================================================================
def _contoh_valid_dari_backtracking(data, seed=42):
    """Cadangan bila CONTOH_VALID dari Anggota 1 tidak cocok dengan data."""
    info = _info(data)
    rng = random.Random(seed)
    semua = [(s, r) for s in range(info["n_slot"]) for r in range(info["n_room"])]

    def ok(partial, i, g):
        if _single_violations(i, g, info):
            return False
        return all(j == i or gj is None or not _pair_violations(i, g, j, gj, info)
                   for j, gj in enumerate(partial))

    def isi(i, partial):
        if i == info["n_course"]:
            return list(partial)
        calon = semua[:]
        rng.shuffle(calon)
        for g in calon:
            if ok(partial, i, g):
                partial[i] = g
                h = isi(i + 1, partial)
                if h:
                    return h
                partial[i] = None
        return None

    return isi(0, [None] * info["n_course"])


def _uji_repair(nama, rusak, data, rng, harus_berhasil=True):
    v0 = _jumlah_pelanggaran(rusak, data)
    salinan = rusak[:]
    hasil = repair_local_search(rusak, data, rng)
    v1 = _jumlah_pelanggaran(hasil, data)
    assert rusak == salinan, "input berubah!"
    status = "V=0" if v1 == 0 else f"V={v1}"
    lulus = (v1 == 0) if harus_berhasil else (v1 <= v0)
    print(f"{'LULUS' if lulus else 'GAGAL'} | {nama}: V sebelum={v0}, sesudah={v1} ({status})")
    assert lulus, nama
    return hasil


def jalankan_pengujian(path="jadwal_kuliah.json"):
    data = load_data(path)
    rng = random.Random(42)
    idx = {c["name"]: i for i, c in enumerate(data["courses"])}
    ruang = {r["name"]: k for k, r in enumerate(data["rooms"])}

    contoh = [(0, 1), (5, 2), (7, 0), (4, 0), (5, 3), (3, 0),
              (1, 0), (7, 1), (5, 0), (6, 3), (4, 1), (3, 3)]  # CONTOH_VALID Anggota 1
    if not is_valid(contoh, data):
        contoh = _contoh_valid_dari_backtracking(data)
    assert is_valid(contoh, data)
    print("Individu awal valid, (F1,F2) =", evaluate(contoh, data), "\n")

    A, BD, KB = idx["Algoritma"], idx["Basis Data"], idx["Kecerdasan Buatan"]

    print("--- 1. mutate: salinan baru, input asli tidak berubah ---")
    asli = contoh[:]
    m = mutate(contoh, data, rng)
    assert contoh == asli and m != contoh
    assert sum(a != b for a, b in zip(m, contoh)) == 1
    print("LULUS | tepat 1 gen berubah, input utuh\n")

    print("--- 2. repair pada tiap jenis pelanggaran ---")
    j = contoh[:]; j[A] = (1, j[A][1])
    _uji_repair("Algoritma keluar slot 0 (HC6)", j, data, rng)

    j = contoh[:]; j[KB] = (j[KB][0], ruang["Ruang 101"])
    _uji_repair("Budi di ruang teori (HC5+HC7)", j, data, rng)

    j = contoh[:]; j[BD] = (j[BD][0], ruang["Lab B"])
    _uji_repair("Kapasitas kurang, Basis Data di Lab B (HC4)", j, data, rng)

    j = contoh[:]; j[idx["Statistika"]] = j[A]
    _uji_repair("Bentrok ruang (HC1)", j, data, rng)

    j = contoh[:]; j[idx["Sistem Operasi"]] = (0, ruang["Ruang 101"])
    _uji_repair("Bentrok dosen Ari (HC2)", j, data, rng)

    j = contoh[:]; j[idx["Matematika Diskrit"]] = (0, ruang["Ruang 101"])
    _uji_repair("Bentrok kelas TI-1A (HC3)", j, data, rng)
    print()

    print("--- 3. contoh V sebelum dan sesudah repair ---")
    j = contoh[:]; j[KB] = (j[KB][0], ruang["Ruang 101"])
    print("Pelanggaran sebelum:", get_violations(j, data))
    h = repair_local_search(j, data, rng)
    print("Pelanggaran sesudah:", get_violations(h, data), "-> valid:", is_valid(h, data), "\n")

    print("--- 4. individu valid tidak diperbaiki tanpa kebutuhan ---")
    h = repair_local_search(contoh, data, rng)
    assert h == contoh
    print("LULUS | repair pada individu valid tidak mengubah apa pun\n")

    print("--- 5. repair gagal -> fallback ke individu valid sebelum mutation ---")
    st = {"mutation": 0, "langsung_valid": 0,
          "repair_dicoba": 0, "repair_berhasil": 0, "repair_gagal": 0}
    gagal_terlihat = False
    for _ in range(300):
        out = mutate_and_repair(contoh, data, rng, max_steps=0, stats=st)  # repair dimatikan
        assert is_valid(out, data)
        if out == contoh:
            gagal_terlihat = True
    assert st["repair_gagal"] > 0 and gagal_terlihat
    print("LULUS | max_steps=0:", st, "\n")

    print("--- 6. mutate_and_repair 500 kali, semua hasil harus valid ---")
    reset_stats()
    cur = contoh[:]
    for _ in range(500):
        cur = mutate_and_repair(cur, data, rng)
        assert is_valid(cur, data)
    assert contoh == asli
    assert STATS["repair_dicoba"] == STATS["repair_berhasil"] + STATS["repair_gagal"]
    assert STATS["mutation"] == STATS["langsung_valid"] + STATS["repair_dicoba"]
    print("LULUS | semua valid; statistik:", STATS)
    print("\nSemua pengujian Anggota 4 selesai.")


if __name__ == "__main__":
    jalankan_pengujian()
