import copy
from functools import lru_cache
import json
import os
import re
import pandas as pd
from rapidfuzz import fuzz, process

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAKANAN_CSV_PATH = os.path.join(BASE_DIR, "data", "makanan_lokal.csv")
EXERCISES_JSON_PATH = os.path.join(BASE_DIR, "data", "exercises_db.json")


@lru_cache(maxsize=2)
def _load_makanan_cached(path: str, mtime: float) -> pd.DataFrame:
    return pd.read_csv(path)


@lru_cache(maxsize=2)
def _load_exercises_cached(path: str, mtime: float) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def hitung_bmi(berat_kg: float, tinggi_cm: float) -> dict:
    """Menghitung BMI, kategori status gizi, dan rekomendasi intensitas awal."""
    if berat_kg <= 0 or tinggi_cm <= 0:
        raise ValueError("Berat badan dan tinggi badan harus lebih besar dari 0.")

    tinggi_m = tinggi_cm / 100.0
    bmi = round(berat_kg / (tinggi_m ** 2), 1)

    if bmi < 18.5:
        kategori = "Underweight (Berat Badan Kurang)"
        rekomendasi = "Fokus latihan beban intensitas ringan-menengah dan surplus kalori sehat."
    elif 18.5 <= bmi <= 24.9:
        kategori = "Normal (Ideal)"
        rekomendasi = "Kombinasi latihan kekuatan dan kardio intensitas menengah untuk menjaga komposisi tubuh."
    elif 25.0 <= bmi <= 29.9:
        kategori = "Overweight (Berat Badan Berlebih)"
        rekomendasi = "Mulai dengan kardio berdampak rendah (low-impact) dan latihan beban dasar."
    else:
        kategori = "Obesitas"
        rekomendasi = "Wajib mulai dari intensitas rendah (jalan cepat, latihan ramah sendi) untuk melindungi lutut."

    return {
        "bmi": bmi,
        "kategori": kategori,
        "rekomendasi_intensitas": rekomendasi,
    }


def hitung_pembagian_makro(berat_kg: float, target_kalori: float) -> tuple[float, float, float]:
    """Menghitung gram Protein, Karbohidrat, dan Lemak agar tidak pernah negatif atau melebihi target kalori."""
    kal = max(float(target_kalori), 1200.0)
    # Batasi protein maksimal 45% kalori agar pengguna berberat badan tinggi tidak overflow di target rendah.
    protein_g = round(min(max(float(berat_kg), 30.0) * 1.8, (kal * 0.45) / 4.0), 1)
    lemak_g = round((0.25 * kal) / 9.0, 1)
    sisa_kalori_karbo = kal - (protein_g * 4.0) - (lemak_g * 9.0)

    if sisa_kalori_karbo < 200.0:
        karbo_g = 50.0
        sisa_kalori_lemak = max(kal - (protein_g * 4.0) - (karbo_g * 4.0), 180.0)
        lemak_g = round(sisa_kalori_lemak / 9.0, 1)
    else:
        karbo_g = round(sisa_kalori_karbo / 4.0, 1)

    return max(protein_g, 0.0), max(karbo_g, 0.0), max(lemak_g, 0.0)


def hitung_bmr_tdee_makro(
    berat_kg: float,
    tinggi_cm: float,
    usia: int,
    jenis_kelamin: str,
    tingkat_aktivitas: str,
    target_bb_kg: float,
    durasi_minggu: int = 4,
    kalori_olahraga_harian: float = 0.0,
) -> dict:
    """Menghitung BMR (Mifflin-St Jeor), TDEE, makro anti-negatif, serta guardrail defisit >1.000 kkal."""
    berat_kg = max(float(berat_kg), 30.0)
    tinggi_cm = max(float(tinggi_cm), 100.0)
    usia = max(int(usia), 14)

    jk = jenis_kelamin.lower().strip()
    if jk in ["pria", "laki-laki", "male", "l"]:
        bmr = (10 * berat_kg) + (6.25 * tinggi_cm) - (5 * usia) + 5
    else:
        bmr = (10 * berat_kg) + (6.25 * tinggi_cm) - (5 * usia) - 161

    faktor_map = {
        "sedenter": 1.2,
        "sedentary": 1.2,
        "ringan": 1.375,
        "sedang": 1.55,
        "berat": 1.725,
        "sangat_berat": 1.9,
    }
    pengali = faktor_map.get(tingkat_aktivitas.lower().strip(), 1.375)
    tdee = (bmr * pengali) + max(float(kalori_olahraga_harian), 0.0)

    selisih_bb = float(target_bb_kg) - berat_kg
    total_hari = max(int(durasi_minggu) * 7, 1)
    perubahan_kalori_harian = (selisih_bb * 7700) / total_hari

    peringatan = []
    if selisih_bb < 0 and abs(perubahan_kalori_harian) > 1000:
        nilai_fmt = f"{abs(round(perubahan_kalori_harian)):,}".replace(",", ".")
        peringatan.append(
            f"Defisit kalori mencapai {nilai_fmt} kkal/hari "
            "(melebihi batas aman 1.000 kkal/hari). Defisit ditahan maksimal pada 1.000 kkal/hari."
        )
        perubahan_kalori_harian = -1000.0
    elif selisih_bb > 0 and perubahan_kalori_harian > 1000:
        nilai_fmt = f"{round(perubahan_kalori_harian):,}".replace(",", ".")
        peringatan.append(
            f"Surplus kalori ({nilai_fmt} kkal/hari) terlalu tinggi. "
            "Surplus dibatasi maksimal +750 kkal/hari."
        )
        perubahan_kalori_harian = 750.0

    target_kalori = max(tdee + perubahan_kalori_harian, 1200.0)
    if (tdee + perubahan_kalori_harian) < 1200.0:
        peringatan.append("Target kalori disesuaikan ke batas aman minimum 1.200 kkal/hari.")
    target_kalori = max(int(round(target_kalori / 10.0) * 10), 1200)

    protein_g, karbo_g, lemak_g = hitung_pembagian_makro(berat_kg, target_kalori)

    return {
        "bmr_kkal": round(bmr),
        "tdee_kkal": round(tdee),
        "target_kalori_kkal": target_kalori,
        "protein_g": protein_g,
        "karbo_g": karbo_g,
        "lemak_g": lemak_g,
        "selisih_kalori_harian": round(perubahan_kalori_harian),
        "peringatan": peringatan,
    }


def hitung_kalori_olahraga(nilai_met: float, berat_kg: float, durasi_menit: float) -> float:
    """Menghitung kalori terbakar berdasarkan rumus MET."""
    return round(max(float(nilai_met), 0.0) * max(float(berat_kg), 0.0) * (max(float(durasi_menit), 0.0) / 60.0), 1)


def simulasi_proyeksi_bb(
    berat_awal_kg: float,
    target_bb_kg: float,
    tdee_kkal: float,
    target_kalori_kkal: float,
    durasi_minggu: int = 8,
) -> dict:
    """Menghasilkan data proyeksi berat badan mingguan dan validasi arah target."""
    selisih_kalori_harian = float(target_kalori_kkal) - float(tdee_kkal)
    peringatan_arah = None

    if target_bb_kg < berat_awal_kg and selisih_kalori_harian >= 0:
        peringatan_arah = (
            "Arah target tidak sesuai: target Anda menurunkan berat badan, tetapi kalori harian berada di atas TDEE (surplus)."
        )
    elif target_bb_kg > berat_awal_kg and selisih_kalori_harian <= 0:
        peringatan_arah = (
            "Arah target tidak sesuai: target Anda menaikkan berat badan, tetapi kalori harian berada di bawah TDEE (defisit)."
        )

    perubahan_bb_per_minggu = (selisih_kalori_harian * 7) / 7700.0
    data_mingguan = [
        {
            "minggu": "Minggu 0",
            "minggu_ke": 0,
            "proyeksi_bb_kg": round(berat_awal_kg, 2),
            "target_bb_kg": target_bb_kg,
        }
    ]
    bb_saat_ini = float(berat_awal_kg)

    for minggu in range(1, max(int(durasi_minggu), 1) + 1):
        bb_berikutnya = bb_saat_ini + perubahan_bb_per_minggu
        mencapai_turun = (
            peringatan_arah is None
            and target_bb_kg < berat_awal_kg
            and perubahan_bb_per_minggu < 0
            and bb_berikutnya <= target_bb_kg
        )
        mencapai_naik = (
            peringatan_arah is None
            and target_bb_kg > berat_awal_kg
            and perubahan_bb_per_minggu > 0
            and bb_berikutnya >= target_bb_kg
        )
        if mencapai_turun or mencapai_naik:
            fraksi = abs(target_bb_kg - bb_saat_ini) / abs(perubahan_bb_per_minggu)
            minggu_tepat = round((minggu - 1) + fraksi, 1)
            data_mingguan.append({
                "minggu": f"Minggu {minggu_tepat}",
                "minggu_ke": minggu_tepat,
                "proyeksi_bb_kg": round(target_bb_kg, 2),
                "target_bb_kg": target_bb_kg,
            })
            break

        bb_saat_ini = bb_berikutnya
        data_mingguan.append({
            "minggu": f"Minggu {minggu}",
            "minggu_ke": minggu,
            "proyeksi_bb_kg": round(bb_saat_ini, 2),
            "target_bb_kg": target_bb_kg,
        })

    return {
        "proyeksi": data_mingguan,
        "perubahan_mingguan_kg": round(perubahan_bb_per_minggu, 2),
        "peringatan_arah": peringatan_arah,
    }


def _norm_teks(teks: str) -> str:
    return teks.lower().replace("'", "").replace("`", "").strip()


def parse_ukuran_porsi(porsi_standar: str) -> tuple[float, str]:
    """Mengekstrak ukuran standar (angka, satuan g/ml) dari string porsi_standar."""
    m = re.search(r"\((\d+(?:\.\d+)?)\s*(g|ml)\)", str(porsi_standar), re.IGNORECASE)
    if m:
        return float(m.group(1)), m.group(2).lower()
    return 100.0, "g"


def hitung_nutrisi_per_ukuran(baris: dict | pd.Series, jumlah: float) -> dict:
    """Menghitung kalori dan makronutrisi berdasarkan berat/volume (gram atau ml) dari baris database."""
    berat_std, satuan = parse_ukuran_porsi(baris["porsi_standar"])
    jumlah_aman = max(float(jumlah), 1.0)
    rasio = jumlah_aman / max(berat_std, 1.0)
    return {
        "nama_makanan": baris["nama_makanan"],
        "porsi": round(rasio, 2),
        "jumlah_satuan": round(jumlah_aman, 1),
        "satuan": satuan,
        "porsi_standar": baris["porsi_standar"],
        "kalori_kkal": round(float(baris["kalori_kkal"]) * rasio, 1),
        "protein_g": round(float(baris["protein_g"]) * rasio, 1),
        "karbo_g": round(float(baris["karbo_g"]) * rasio, 1),
        "lemak_g": round(float(baris["lemak_g"]) * rasio, 1),
    }


def cari_makanan_fuzzy(nama_dicari: str, porsi: float = 1.0, batas_skor: int = 65) -> dict:
    """Mencari makanan di data/makanan_lokal.csv dengan prioritas kecocokan langsung lalu RapidFuzz."""
    if not os.path.exists(MAKANAN_CSV_PATH) or os.path.getsize(MAKANAN_CSV_PATH) == 0:
        return {"status": "error", "pesan": "File data/makanan_lokal.csv belum terisi data."}

    df = _load_makanan_cached(MAKANAN_CSV_PATH, os.path.getmtime(MAKANAN_CSV_PATH))
    daftar_nama = df["nama_makanan"].astype(str).tolist()
    daftar_norm = [_norm_teks(n) for n in daftar_nama]
    query_norm = _norm_teks(str(nama_dicari))

    idx = None
    skor = 0.0

    # Prioritaskan kecocokan persis atau awalan (misal 'sei sapi' -> "Se'i Sapi Panggang").
    for i, nama_n in enumerate(daftar_norm):
        if query_norm == nama_n:
            idx, skor = i, 100.0
            break
    if idx is None and len(query_norm) >= 3:
        for i, nama_n in enumerate(daftar_norm):
            if nama_n.startswith(query_norm):
                idx, skor = i, 92.0
                break

    if idx is None:
        hasil = process.extractOne(query_norm, daftar_norm, scorer=fuzz.WRatio)
        if not hasil or hasil[1] < batas_skor:
            return {
                "status": "tidak_ditemukan",
                "pesan": f"Makanan '{nama_dicari}' tidak ditemukan di database lokal.",
            }
        _, skor, idx = hasil

    baris = df.iloc[idx]
    porsi_aman = max(float(porsi), 0.1)

    return {
        "status": "ditemukan",
        "skor_kemiripan": round(float(skor), 1),
        "nama_makanan": baris["nama_makanan"],
        "kategori": baris["kategori"],
        "porsi_standar": baris["porsi_standar"],
        "jumlah_porsi": porsi_aman,
        "kalori_kkal": round(float(baris["kalori_kkal"]) * porsi_aman, 1),
        "protein_g": round(float(baris["protein_g"]) * porsi_aman, 1),
        "karbo_g": round(float(baris["karbo_g"]) * porsi_aman, 1),
        "lemak_g": round(float(baris["lemak_g"]) * porsi_aman, 1),
    }


def buat_jadwal_latihan_4_minggu(
    lokasi: str = "Home",
    level: str = "Pemula",
    jam_tidur: float = 7.0,
    hari_per_minggu: int = 3,
) -> dict:
    """Menyusun jadwal latihan 4 minggu dari exercises_db.json dengan pengurangan set jika tidur < 6 jam."""
    if not os.path.exists(EXERCISES_JSON_PATH) or os.path.getsize(EXERCISES_JSON_PATH) == 0:
        return {"status": "error", "pesan": "File data/exercises_db.json belum terisi data."}

    semua_gerakan = _load_exercises_cached(EXERCISES_JSON_PATH, os.path.getmtime(EXERCISES_JSON_PATH))

    gerakan_cocok = [
        g for g in semua_gerakan
        if g.get("lokasi", "").lower() == lokasi.lower()
        and g.get("level", "").lower() == level.lower()
    ]
    if len(gerakan_cocok) < 5:
        gerakan_cocok = [
            g for g in semua_gerakan
            if g.get("lokasi", "").lower() == lokasi.lower()
        ] or semua_gerakan

    otot_urutan = ["Dada", "Punggung", "Kaki", "Bahu", "Perut", "Kardio"]
    gerakan_per_otot = {
        otot: [g for g in gerakan_cocok if g.get("kelompok_otot") == otot]
        for otot in otot_urutan
    }

    penyesuaian_tidur = float(jam_tidur) < 6.0
    if penyesuaian_tidur:
        catatan_pemulihan = (
            f"Durasi tidur Anda {jam_tidur} jam (< 6 jam). "
            "Volume set dikurangi otomatis untuk menjaga pemulihan."
        )
    else:
        catatan_pemulihan = "Durasi tidur optimal. Volume latihan berjalan sesuai standar."

    jadwal_4_minggu = []
    hari_latihan = ["Senin", "Rabu", "Jumat", "Sabtu"][:max(1, min(int(hari_per_minggu), 4))]

    for minggu in range(1, 5):
        tambah_set = 1 if (minggu == 3 and not penyesuaian_tidur) else 0

        for idx_hari, hari in enumerate(hari_latihan):
            sesi_gerakan = []
            for otot in otot_urutan:
                kandidat = gerakan_per_otot.get(otot, [])
                if kandidat:
                    g = kandidat[(minggu + idx_hari) % len(kandidat)]
                    set_awal = int(g.get("set_default", 3))
                    set_final = max(1, set_awal - 1) if penyesuaian_tidur else (set_awal + tambah_set)

                    sesi_gerakan.append({
                        "id": g.get("id", ""),
                        "gerakan": g["nama_gerakan"],
                        "kelompok_otot": g["kelompok_otot"],
                        "nilai_met": g["nilai_met"],
                        "set": set_final,
                        "repetisi": g["rep_default"],
                        "istirahat_detik": g["istirahat_detik"],
                        "video_url": g.get("video_url", ""),
                    })

            jadwal_4_minggu.append({
                "minggu": minggu,
                "hari": hari,
                "fokus": f"Full Body ({lokasi} - {level})",
                "daftar_gerakan": sesi_gerakan,
            })

    return {
        "status": "sukses",
        "penyesuaian_tidur": penyesuaian_tidur,
        "catatan_pemulihan": catatan_pemulihan,
        "jadwal": jadwal_4_minggu,
    }


def sesuaikan_jadwal_halangan(jadwal: list[dict], index_sesi: int, mode: str) -> tuple[list[dict], str]:
    """Menyesuaikan sesi jadwal saat user berhalangan: 'geser', 'ringan', atau 'sakit'."""
    if not jadwal or not (0 <= index_sesi < len(jadwal)):
        raise ValueError("Indeks sesi tidak valid.")
    mode_norm = str(mode).strip().lower()
    if mode_norm not in ("geser", "ringan", "sakit"):
        raise ValueError("Mode harus salah satu dari: 'geser', 'ringan', 'sakit'.")

    jadwal_baru = copy.deepcopy(jadwal)
    sesi = jadwal_baru[index_sesi]
    label_sesi = f"Minggu {sesi['minggu']} - {sesi['hari']}"

    if mode_norm == "geser":
        sesi["status"] = "digeser"
        sesi["catatan_status"] = "Sesi digeser ke jadwal susulan."
        sesi_susulan = copy.deepcopy(sesi)
        sesi_susulan.pop("status", None)
        sesi_susulan.pop("catatan_status", None)
        sesi_susulan["minggu"] = max(int(s["minggu"]) for s in jadwal_baru) + 1
        sesi_susulan["hari"] = f"{sesi['hari']} (Susulan)"
        jadwal_baru.append(sesi_susulan)
        pesan = f"{label_sesi} digeser ke sesi susulan (Minggu {sesi_susulan['minggu']})."
    elif mode_norm == "ringan":
        sesi["status"] = "pemulihan_ringan"
        sesi["catatan_status"] = "Mode pemulihan ringan: volume set dikurangi untuk menjaga pemulihan."
        for g in sesi.get("daftar_gerakan", []):
            g["set"] = max(1, int(g.get("set", 1)) - 1)
        pesan = f"{label_sesi} disesuaikan ke Mode Pemulihan Ringan (set dikurangi)."
    else:
        sesi["status"] = "istirahat_sakit"
        sesi["catatan_status"] = (
            "Istirahat total (Sakit). Fokus hidrasi & tidur; mulai lagi dengan ~70% volume saat pulih."
        )
        pesan = f"{label_sesi} ditandai Istirahat Total (Sakit). Fokus pemulihan terlebih dahulu."

    return jadwal_baru, pesan


def rekomendasikan_gerakan_sesi(
    durasi_menit: int,
    intensitas: str,
    lokasi: str = "Home",
    level: str = "Pemula",
) -> dict:
    """Merekomendasikan variasi gerakan deterministik sesuai durasi sesi, intensitas MET, lokasi, dan level."""
    intensitas_raw = str(intensitas or "").strip().lower()
    intensitas_map = {
        "ringan": ("Ringan", (0.0, 4.5), 3.5, "Ringan (MET <= 4,5)"),
        "sedang": ("Sedang", (3.8, 6.5), 5.5, "Sedang (MET 3,8 - 6,5)"),
        "berat": ("Berat", (5.0, 12.0), 7.5, "Berat (MET >= 5,0)"),
    }
    intensitas_norm, rentang_met, target_met, label_met = intensitas_map.get(
        intensitas_raw, intensitas_map["sedang"]
    )
    met_min, met_max = rentang_met

    durasi_aman = int(durasi_menit or 0)
    if durasi_aman <= 0:
        jumlah_target = 0
    elif durasi_aman <= 15:
        jumlah_target = 3
    elif durasi_aman <= 30:
        jumlah_target = 4
    elif durasi_aman <= 45:
        jumlah_target = 5
    elif durasi_aman <= 60:
        jumlah_target = 6
    elif durasi_aman <= 90:
        jumlah_target = 7
    else:
        jumlah_target = 8

    if jumlah_target == 0 or not os.path.exists(EXERCISES_JSON_PATH) or os.path.getsize(EXERCISES_JSON_PATH) == 0:
        return {
            "intensitas": intensitas_norm,
            "rentang_met": rentang_met,
            "label_met": label_met,
            "durasi_menit": durasi_aman,
            "jumlah_target": jumlah_target,
            "gerakan": [],
        }

    semua_gerakan = _load_exercises_cached(EXERCISES_JSON_PATH, os.path.getmtime(EXERCISES_JSON_PATH))
    lok_norm = str(lokasi or "Home").strip().lower()
    lvl_norm = str(level or "Pemula").strip().lower()

    def _in_met(g: dict) -> bool:
        met = float(g.get("nilai_met", 0.0))
        return met_min <= met <= met_max

    def _same_lok(g: dict) -> bool:
        return str(g.get("lokasi", "")).strip().lower() == lok_norm

    def _same_lvl(g: dict) -> bool:
        return str(g.get("level", "")).strip().lower() == lvl_norm

    tiers = [
        [g for g in semua_gerakan if _same_lok(g) and _same_lvl(g) and _in_met(g)],
        [g for g in semua_gerakan if _same_lok(g) and _in_met(g)],
        [g for g in semua_gerakan if _same_lok(g) and _same_lvl(g)],
        [g for g in semua_gerakan if _same_lok(g)],
        list(semua_gerakan),
    ]

    otot_urutan_dasar = ["Kaki", "Dada", "Punggung", "Bahu", "Perut", "Kardio"]

    def _sort_key(g: dict) -> tuple:
        met = float(g.get("nilai_met", 0.0))
        tie_met = -met if intensitas_norm == "Berat" else met
        return (abs(met - target_met), tie_met, str(g.get("id", "")), str(g.get("nama_gerakan", "")))

    terpilih: list[dict] = []
    seen_keys: set[str] = set()

    for kandidat in tiers:
        if len(terpilih) >= jumlah_target:
            break
        if not kandidat:
            continue

        grouped: dict[str, list[dict]] = {}
        for g in kandidat:
            otot = str(g.get("kelompok_otot", "Lainnya")).strip() or "Lainnya"
            grouped.setdefault(otot, []).append(g)

        extra_otot = sorted(o for o in grouped if o not in otot_urutan_dasar)
        urutan_otot = [o for o in otot_urutan_dasar if o in grouped] + extra_otot
        for otot in urutan_otot:
            grouped[otot].sort(key=_sort_key)

        added_in_pass = True
        while len(terpilih) < jumlah_target and added_in_pass:
            added_in_pass = False
            for otot in urutan_otot:
                if len(terpilih) >= jumlah_target:
                    break
                bucket = grouped.get(otot, [])
                while bucket:
                    item = bucket.pop(0)
                    item_key = str(item.get("id") or item.get("nama_gerakan", ""))
                    if item_key in seen_keys:
                        continue
                    seen_keys.add(item_key)
                    set_val = int(item.get("set_default", 3))
                    rep_val = str(item.get("rep_default", "10-12 repetisi"))
                    terpilih.append({
                        "id": item.get("id", ""),
                        "gerakan": item.get("nama_gerakan", ""),
                        "kelompok_otot": item.get("kelompok_otot", ""),
                        "lokasi": item.get("lokasi", ""),
                        "level": item.get("level", ""),
                        "nilai_met": float(item.get("nilai_met", 0.0)),
                        "set": set_val,
                        "repetisi": rep_val,
                        "set_x_rep": f"{set_val} set x {rep_val}",
                        "istirahat_detik": int(item.get("istirahat_detik", 60)),
                        "video_url": str(item.get("video_url", "") or "").strip(),
                    })
                    added_in_pass = True
                    break

    return {
        "intensitas": intensitas_norm,
        "rentang_met": rentang_met,
        "label_met": label_met,
        "durasi_menit": durasi_aman,
        "jumlah_target": jumlah_target,
        "gerakan": terpilih,
    }


if __name__ == "__main__":
    print("1. BMI:", hitung_bmi(berat_kg=78, tinggi_cm=170))
    print("2. Makro:", hitung_bmr_tdee_makro(78, 170, 22, "Pria", "sedang", 65, 4))
    print("3. Proyeksi:", simulasi_proyeksi_bb(78, 65, 2400, 2800, 4))
    print("4. Fuzzy:", cari_makanan_fuzzy("sei sapi", porsi=1.0))
    hasil_jadwal = buat_jadwal_latihan_4_minggu(lokasi="Home", level="Pemula", jam_tidur=5.0)
    print("5. Jadwal:", hasil_jadwal["catatan_pemulihan"], f"({len(hasil_jadwal['jadwal'])} sesi)")
