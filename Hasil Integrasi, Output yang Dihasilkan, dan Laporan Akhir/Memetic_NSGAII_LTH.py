import json
import random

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
    _info(data)  # sekaligus cek Algoritma, Budi, Lab A/B ada
    return data


_CACHE = {}


def _info(data):
    """Ringkasan data, dihitung sekali per objek data lalu disimpan."""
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
        # dosen tanpa entri preferensi dianggap bebas (tidak dipenalti)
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
    """Aturan per gen: HC4, HC5, HC6, HC7."""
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
    """Aturan bentrok dua gen pada slot sama: HC1, HC2, HC3."""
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
    """List (kode, tuple_indeks_gen). Konflik pasangan dihitung sekali per aturan."""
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


def can_place(partial, i, gene, data):
    """Cek gen indeks i terhadap gen lain yang sudah terisi (bukan None)."""
    info = _info(data)
    if len(partial) != info["n_course"] or not _gene_format_ok(gene, info):
        return False
    if _single_violations(i, gene, info):
        return False
    for j, gj in enumerate(partial):
        if j != i and gj is not None and _pair_violations(i, gene, j, gj, info):
            return False
    return True


def evaluate(individu, data):
    """(F1, F2) hanya untuk jadwal valid."""
    v = get_violations(individu, data)
    if v:
        raise ValueError(f"Jadwal tidak valid, tidak dievaluasi: {v}")
    info = _info(data)
    f1 = sum(1 for i, (s, _) in enumerate(individu)
             if info["pref"][i] is not None and s not in info["pref"][i])
    f2 = sum(info["cap"][r] - info["students"][i] for i, (_, r) in enumerate(individu))
    return (f1, f2)


# ===== Alat bantu pengujian =====
def contoh_jadwal_valid(data, seed=42):
    """Cari satu jadwal valid dengan backtracking."""
    info = _info(data)
    rng = random.Random(seed)
    semua = [(s, r) for s in range(info["n_slot"]) for r in range(info["n_room"])]
    kosong = [None] * info["n_course"]
    urutan = sorted(range(info["n_course"]),
                    key=lambda i: sum(can_place(kosong, i, g, data) for g in semua))

    def isi(k, partial):
        if k == len(urutan):
            return list(partial)
        i = urutan[k]
        calon = semua[:]
        rng.shuffle(calon)
        for g in calon:
            if can_place(partial, i, g, data):
                partial[i] = g
                hasil = isi(k + 1, partial)
                if hasil:
                    return hasil
                partial[i] = None
        return None

    hasil = isi(0, kosong[:])
    if hasil is None:
        raise RuntimeError("Tidak ditemukan jadwal valid")
    return hasil


def tampilkan(individu, data):
    for i, (s, r) in enumerate(individu):
        c = data["courses"][i]
        print(f"{i:2d} {c['name']:<25} {c['lecturer']:<6} {c['student_group']:<6} "
              f"{data['slots'][s]:<18} {data['rooms'][r]['name']}")

# ===== ANGGOTA 2 - NSGA-II dasar =====
# Membutuhkan fungsi Anggota 1: can_place, evaluate, is_valid, _info (opsional)


def initialize_population(data, pop_size, rng, max_nodes=2000, max_tries=1000):
    """Populasi awal valid, unik. Penyusunan gen bertahap dengan can_place.
    Mata kuliah dengan pilihan paling sedikit diisi lebih dulu; jika buntu,
    backtracking dibatasi max_nodes langkah, lalu coba ulang urutan acak."""
    n = len(data["courses"])
    semua = [(s, r) for s in range(len(data["slots"])) for r in range(len(data["rooms"]))]
    kosong = [None] * n
    jumlah_pilihan = [sum(can_place(kosong, i, g, data) for g in semua) for i in range(n)]

    def bangun():
        # urutan: pilihan paling sedikit dulu, tie diacak
        urutan = sorted(range(n), key=lambda i: (jumlah_pilihan[i], rng.random()))
        partial = [None] * n
        budget = [max_nodes]

        def isi(k):
            if k == n:
                return True
            budget[0] -= 1
            if budget[0] < 0:
                return False
            i = urutan[k]
            calon = semua[:]
            rng.shuffle(calon)
            for g in calon:
                if can_place(partial, i, g, data):
                    partial[i] = g
                    if isi(k + 1):
                        return True
                    partial[i] = None
            return False

        return list(partial) if isi(0) else None

    populasi, terlihat, gagal = [], set(), 0
    while len(populasi) < pop_size:
        ind = bangun()
        if ind is None or tuple(ind) in terlihat:
            gagal += 1
            if gagal > max_tries:
                raise RuntimeError(
                    f"Populasi awal gagal dibentuk: {len(populasi)}/{pop_size} "
                    f"setelah {max_tries} percobaan gagal/duplikat")
            continue
        terlihat.add(tuple(ind))
        populasi.append(ind)
    return populasi


def dominates(a, b):
    """True jika a mendominasi b (minimisasi): a <= b di semua objective
    dan a < b di minimal satu objective."""
    return all(x <= y for x, y in zip(a, b)) and any(x < y for x, y in zip(a, b))


def non_dominated_sort(scores):
    """Fast non-dominated sorting. Mengembalikan list front berisi indeks individu."""
    n = len(scores)
    dikuasai = [[] for _ in range(n)]   # daftar yang didominasi p
    jumlah_dom = [0] * n                # berapa individu yang mendominasi p
    fronts = [[]]
    for p in range(n):
        for q in range(n):
            if p == q:
                continue
            if dominates(scores[p], scores[q]):
                dikuasai[p].append(q)
            elif dominates(scores[q], scores[p]):
                jumlah_dom[p] += 1
        if jumlah_dom[p] == 0:
            fronts[0].append(p)
    k = 0
    while fronts[k]:
        berikut = []
        for p in fronts[k]:
            for q in dikuasai[p]:
                jumlah_dom[q] -= 1
                if jumlah_dom[q] == 0:
                    berikut.append(q)
        k += 1
        fronts.append(berikut)
    fronts.pop()  # front terakhir kosong
    return fronts


def crowding_distance(front, scores):
    """dict indeks -> crowding distance. Titik batas = inf; rentang nol dilewati."""
    jarak = {i: 0.0 for i in front}
    if len(front) <= 2:
        return {i: float("inf") for i in front}
    n_obj = len(scores[front[0]])
    for m in range(n_obj):
        urut = sorted(front, key=lambda i: scores[i][m])
        lo, hi = scores[urut[0]][m], scores[urut[-1]][m]
        jarak[urut[0]] = jarak[urut[-1]] = float("inf")
        if hi == lo:
            continue  # rentang nol: tidak ada kontribusi, tidak ada pembagian nol
        for k in range(1, len(urut) - 1):
            jarak[urut[k]] += (scores[urut[k + 1]][m] - scores[urut[k - 1]][m]) / (hi - lo)
    return jarak


def tournament_selection(population, ranks, distances, rng):
    """Binary tournament: rank rendah menang; seri -> crowding tinggi; seri -> acak.
    ranks/distances dipetakan ke indeks populasi. Mengembalikan salinan individu."""
    a, b = rng.sample(range(len(population)), 2)
    if ranks[a] != ranks[b]:
        menang = a if ranks[a] < ranks[b] else b
    elif distances[a] != distances[b]:
        menang = a if distances[a] > distances[b] else b
    else:
        menang = rng.choice((a, b))
    return list(population[menang])


def survivor_selection(population, offspring, data, pop_size):
    """Gabungkan parent+offspring, isi berdasarkan front; front terakhir
    dipotong berdasarkan crowding distance terbesar. Mengembalikan list individu."""
    gabungan = [list(x) for x in population] + [list(x) for x in offspring]
    for k, ind in enumerate(gabungan):
        if not is_valid(ind, data):
            raise ValueError(f"Individu indeks {k} tidak valid, tidak boleh masuk seleksi")
    if len(gabungan) < pop_size:
        raise ValueError("Gabungan parent+offspring kurang dari pop_size")
    scores = [evaluate(ind, data) for ind in gabungan]
    terpilih = []
    for front in non_dominated_sort(scores):
        if len(terpilih) + len(front) <= pop_size:
            terpilih.extend(front)
        else:
            jarak = crowding_distance(front, scores)
            sisa = pop_size - len(terpilih)
            terpilih.extend(sorted(front, key=lambda i: -jarak[i])[:sisa])
            break
        if len(terpilih) == pop_size:
            break
    return [gabungan[i] for i in terpilih]


def hitung_ranks_distances(population, data):
    """Alat bantu untuk Anggota 5: hitung scores, ranks, distances populasi."""
    scores = [evaluate(ind, data) for ind in population]
    ranks, distances = {}, {}
    for r, front in enumerate(non_dominated_sort(scores)):
        d = crowding_distance(front, scores)
        for i in front:
            ranks[i], distances[i] = r, d[i]
    return scores, ranks, distances

# ===== Anggota 3 — Heuristic Crossover (constraint-aware) =====
# Bergantung pada fungsi Anggota 1: _info, can_place, is_valid.

MAKS_PERCOBAAN = 30  # batas percobaan membangun satu anak sebelum fallback

CROSSOVER_STATS = {}


def reset_crossover_stats():
    """Pencatatan sederhana untuk Anggota 5 (tidak memengaruhi keluaran crossover)."""
    CROSSOVER_STATS.clear()
    CROSSOVER_STATS.update({
        "dipanggil": 0,                  # jumlah pemanggilan heuristic_crossover (1 panggilan = 2 anak)
        "anak_dibuat": 0,
        "anak_heuristik": 0,             # anak dibangun gen demi gen oleh heuristik
        "anak_baru": 0,                  # anak heuristik yang berbeda dari kedua parent
        "anak_campuran": 0,              # anak memuat gen khas parent 1 DAN parent 2
        "anak_fallback": 0,              # anak berupa salinan parent karena heuristik buntu
        "gen_dari_p1": 0, "gen_dari_p2": 0, "gen_sama": 0, "gen_alternatif": 0,
        "konflik_pilihan_pertama": 0,    # pilihan pertama ditolak, pilihan parent lain dipakai
        "percobaan_gagal": 0,            # percobaan buntu / hasil tidak valid
    })


reset_crossover_stats()


def _semua_penempatan(info):
    return [(s, r) for s in range(info["n_slot"]) for r in range(info["n_room"])]


def _bangun_anak(parent1, parent2, data, rng, urutan=None):
    """Satu percobaan membangun anak, gen demi gen.

    Algoritma ditempatkan lebih dulu, sisanya dalam urutan acak (atau `urutan` bila diberikan).
    Untuk tiap mata kuliah: coba gen parent1 dan parent2 dalam urutan acak; jika keduanya
    ditolak `can_place`, coba pasangan (slot, ruang) alternatif yang valid.
    Mengembalikan (anak, sumber, log), atau None bila buntu.
    sumber[i] in {"p1", "p2", "sama", "alt"}.
    """
    info = _info(data)
    n = info["n_course"]
    if urutan is None:
        sisa = [i for i in range(n) if i != info["alg"]]
        rng.shuffle(sisa)
        urutan = [info["alg"]] + sisa
    semua = _semua_penempatan(info)

    anak, sumber, log = [None] * n, [None] * n, []
    for i in urutan:
        g1, g2 = tuple(parent1[i]), tuple(parent2[i])
        if g1 == g2:
            pilihan = [("sama", g1)]
        else:
            pilihan = [("p1", g1), ("p2", g2)]
            rng.shuffle(pilihan)

        ditolak, dipilih = [], None
        for nama, g in pilihan:
            if can_place(anak, i, g, data):
                dipilih = (nama, g)
                break
            ditolak.append(nama)

        if dipilih is None:  # kedua pilihan parent gagal -> alternatif
            alternatif = [g for g in semua if g != g1 and g != g2]
            rng.shuffle(alternatif)
            for g in alternatif:
                if can_place(anak, i, g, data):
                    dipilih = ("alt", g)
                    break
        if dipilih is None:
            return None  # buntu

        anak[i], sumber[i] = dipilih[1], dipilih[0]
        log.append({"mk": i, "dipilih": dipilih[0], "gen": dipilih[1], "ditolak": ditolak})
    return anak, sumber, log


def _buat_satu_anak(pa, pb, data, rng):
    """Ulangi _bangun_anak secara terbatas; jika gagal, kembalikan salinan pa (fallback)."""
    st = CROSSOVER_STATS
    st["anak_dibuat"] += 1
    for _ in range(MAKS_PERCOBAAN):
        hasil = _bangun_anak(pa, pb, data, rng)
        if hasil is None:
            st["percobaan_gagal"] += 1
            continue
        anak, sumber, log = hasil
        if not is_valid(anak, data):
            st["percobaan_gagal"] += 1
            continue
        # catat statistik hanya dari anak yang diterima
        st["anak_heuristik"] += 1
        if anak != pa and anak != pb:
            st["anak_baru"] += 1
        if "p1" in sumber and "p2" in sumber:
            st["anak_campuran"] += 1
        st["gen_dari_p1"] += sumber.count("p1")
        st["gen_dari_p2"] += sumber.count("p2")
        st["gen_sama"] += sumber.count("sama")
        st["gen_alternatif"] += sumber.count("alt")
        st["konflik_pilihan_pertama"] += sum(
            1 for e in log if e["ditolak"] and e["dipilih"] in ("p1", "p2", "sama"))
        return anak
    st["anak_fallback"] += 1
    return list(pa)


def heuristic_crossover(parent1, parent2, data, rng):
    """Constraint-aware crossover. Mengembalikan (anak1, anak2): dua list kromosom valid.

    Parent tidak diubah. Jika heuristik buntu setelah MAKS_PERCOBAAN, anak berupa
    salinan parent valid (anak1 = salinan parent1, anak2 = salinan parent2).
    """
    if not is_valid(parent1, data) or not is_valid(parent2, data):
        raise ValueError("heuristic_crossover membutuhkan dua parent valid")
    p1 = [tuple(g) for g in parent1]
    p2 = [tuple(g) for g in parent2]
    anak1 = _buat_satu_anak(p1, p2, data, rng)
    anak2 = _buat_satu_anak(p2, p1, data, rng)
    CROSSOVER_STATS["dipanggil"] += 1
    return anak1, anak2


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




# Anggota 5: integrasi dan validasi
import csv
from pathlib import Path

def run_memetic(data, pop_size=60, generations=100, crossover_rate=0.8,
                mutation_rate=0.1, seed=42):
    if pop_size < 2 or generations < 0 or not (0 <= crossover_rate <= 1 and 0 <= mutation_rate <= 1):
        raise ValueError("Parameter tidak valid")
    rng = random.Random(seed)
    reset_stats()
    reset_crossover_stats()
    pop = initialize_population(data, pop_size, rng)
    history = []
    def record(gen):
        scores = [evaluate(x, data) for x in pop]
        front = non_dominated_sort(scores)[0]
        history.append((gen, min(s[0] for s in scores), min(s[1] for s in scores), len({scores[i] for i in front})))
    record(0)
    for gen in range(1, generations + 1):
        _, ranks, distances = hitung_ranks_distances(pop, data)
        children = []
        while len(children) < pop_size:
            a = tournament_selection(pop, ranks, distances, rng)
            b = tournament_selection(pop, ranks, distances, rng)
            pair = heuristic_crossover(a, b, data, rng) if rng.random() < crossover_rate else (a, b)
            for child in pair[:pop_size-len(children)]:
                if rng.random() < mutation_rate:
                    child = mutate_and_repair(child, data, rng)
                if not is_valid(child, data):
                    raise ValueError("Offspring invalid")
                children.append(child)
        pop = survivor_selection(pop, children, data, pop_size)
        assert len(pop) == pop_size and all(is_valid(x, data) for x in pop)
        record(gen)
    scores = [evaluate(x, data) for x in pop]
    solutions = {}
    for i in non_dominated_sort(scores)[0]:
        solutions.setdefault(scores[i], pop[i])
    return dict(solutions= dict(sorted(solutions.items())), history=history,
                crossover=dict(CROSSOVER_STATS), mutation=dict(STATS), offspring=pop_size*generations)

def report(result, data, folder="hasil"):
    folder = Path(folder); folder.mkdir(exist_ok=True)
    theoretical = {(0,218),(1,178),(2,138),(3,98),(4,58)}
    print("Pareto akhir:", list(result['solutions']))
    print("Cakupan acuan dataset asli:", len(theoretical & result['solutions'].keys()), "/ 5")
    print("Offspring valid:", result['offspring'])
    print("Crossover:", result['crossover'])
    print("Mutation:", result['mutation'])
    with (folder/'pareto.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w=csv.writer(f); w.writerow(['F1','F2']); w.writerows(result['solutions'])
    with (folder/'riwayat.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w=csv.writer(f); w.writerow(['generasi','min_F1','min_F2','titik_pareto_unik']); w.writerows(result['history'])
    with (folder/'jadwal_pareto.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w=csv.writer(f); w.writerow(['F1','F2','mata_kuliah','dosen','kelas','waktu','ruang','mahasiswa','kapasitas'])
        for (f1,f2), ind in result['solutions'].items():
            print(f"\nJadwal F1={f1}, F2={f2}"); tampilkan(ind,data)
            for i in sorted(range(len(ind)),key=lambda i:ind[i]):
                s,r=ind[i]; c=data['courses'][i]; room=data['rooms'][r]
                w.writerow([f1,f2,c['name'],c['lecturer'],c['student_group'],data['slots'][s],room['name'],c['students'],room['capacity']])
    (folder/'statistik.json').write_text(json.dumps({k:result[k] for k in ('crossover','mutation','offspring')},indent=2),encoding='utf-8')


if __name__ == "__main__":
    data = load_data("jadwal_kuliah.json")
    result = run_memetic(data)
    report(result, data)
