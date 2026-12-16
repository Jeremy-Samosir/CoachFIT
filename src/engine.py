import copy
from datetime import date, timedelta
from functools import lru_cache
import json
import math
import os
import re
import pandas as pd
from rapidfuzz import fuzz, process

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAKANAN_JSON_PATH = os.path.join(BASE_DIR, "data", "makanan.json")
OLAHRAGA_JSON_PATH = os.path.join(BASE_DIR, "data", "olahraga.json")

TUJUAN_BB_DELTA = {"turun": -400, "jaga": 0, "naik": 300}
MAX_DURASI_MINGGU = 52
MAX_DURASI_HARI = 364
PESAN_BATAS_DURASI = (
    "Mohon maaf, rencana latihan ini melampaui batas maksimal program kami (52 minggu / 1 tahun). "
    "Untuk target jangka panjang seperti ini, kami menyarankan Anda berkonsultasi langsung dengan "
    "personal trainer bersertifikat, dokter, atau ahli gizi agar mendapatkan pendampingan yang lebih aman dan akurat. "
    "Sebagai alternatif, Anda dapat membagi target berat badan menjadi beberapa tahap yang lebih pendek (≤ 52 minggu)."
)
TUJUAN_BB_LABELS = {
    "turun": "Turun Berat Badan (-400 kkal/hari)",
    "jaga": "Jaga / Bentuk Badan (Seimbang)",
    "naik": "Naik Berat / Otot (+300 kkal/hari)",
}
FOKUS_OTOT_OPTIONS = [
    "Seluruh Tubuh",
    "Otot Punggung & Postur",
    "Otot Dada & Lengan",
    "Otot Perut",
    "Otot Kaki & Bokong",
    "Kardio & Stamina",
]
FOKUS_TO_CATEGORIES = {
    "Seluruh Tubuh": [
        "Full Body & Compound",
        "Legs",
        "Chest",
        "Back",
        "Shoulders",
        "Core & Abs",
        "Arms",
        "Cardio & Conditioning",
    ],
    "Otot Punggung & Postur": ["Back", "Shoulders", "Core & Abs"],
    "Otot Dada & Lengan": ["Chest", "Arms", "Shoulders"],
    "Otot Perut": ["Core & Abs", "Full Body & Compound"],
    "Otot Kaki & Bokong": ["Legs", "Full Body & Compound"],
    "Kardio & Stamina": ["Cardio & Conditioning", "Full Body & Compound"],
}
CATEGORY_ID_MAP = {
    "Chest": "Dada",
    "Back": "Punggung",
    "Legs": "Kaki",
    "Shoulders": "Bahu",
    "Arms": "Lengan",
    "Core & Abs": "Perut",
    "Cardio & Conditioning": "Kardio",
    "Full Body & Compound": "Seluruh Tubuh",
}
DIFFICULTY_TO_LEVEL = {
    "Beginner": "Pemula",
    "Intermediate": "Menengah",
    "Advanced": "Lanjutan",
}
HARI_URUT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
HARI_PENUH_MAP = {
    "Sen": "Senin",
    "Sel": "Selasa",
    "Rab": "Rabu",
    "Kam": "Kamis",
    "Jum": "Jumat",
    "Sab": "Sabtu",
    "Min": "Minggu",
}
BULAN_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
HARI_INDEX_MAP = {
    "Sen": 0,
    "Sel": 1,
    "Rab": 2,
    "Kam": 3,
    "Jum": 4,
    "Sab": 5,
    "Min": 6,
    "Senin": 0,
    "Selasa": 1,
    "Rabu": 2,
    "Kamis": 3,
    "Jumat": 4,
    "Sabtu": 5,
    "Minggu": 6,
}


def hitung_tanggal_sesi(tanggal_mulai: str | None, minggu: int, hari: str) -> date:
    """Menghitung estimasi tanggal kalender sesi berdasarkan Senin pekan tanggal_mulai."""
    try:
        mulai = date.fromisoformat(str(tanggal_mulai)) if tanggal_mulai else date.today()
    except (TypeError, ValueError):
        mulai = date.today()
    senin_m1 = mulai - timedelta(days=mulai.weekday())
    offset_hari = (max(int(minggu), 1) - 1) * 7 + HARI_INDEX_MAP.get(str(hari).strip(), 0)
    return senin_m1 + timedelta(days=offset_hari)


def format_tanggal_id(tgl: date) -> str:
    """Memformat objek date menjadi string ringkas berbahasa Indonesia."""
    return f"{tgl.day} {BULAN_ID[tgl.month - 1]} {tgl.year}"


def sesi_gerakan_selesai(todos: list[dict] | None) -> bool:
    """Mengembalikan True jika seluruh to-do gerakan pada sesi (di luar to-do nutrisi) telah selesai."""
    todo_latihan = [
        t for t in (todos or [])
        if not str(t.get("id", "")).startswith("todo_nutrisi_")
    ]
    return bool(todo_latihan) and all(bool(t.get("done")) for t in todo_latihan)
INTENSITAS_MET_MAP = {"Ringan": 3.5, "Sedang": 5.5, "Berat": 8.0}
FAKTOR_AKTIVITAS_MAP = {
    "sedenter": 1.20,
    "sedentary": 1.20,
    "ringan": 1.30,
    "sedang": 1.40,
    "berat": 1.55,
}


@lru_cache(maxsize=2)
def _load_makanan_cached(path: str, mtime: float) -> pd.DataFrame:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return pd.DataFrame(data)


@lru_cache(maxsize=2)
def _load_exercises_cached(path: str, mtime: float) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    normalized: list[dict] = []
    for item in raw:
        cat = str(item.get("category", "")).strip()
        diff = str(item.get("difficulty", "Beginner")).strip()
        normalized.append({
            "id": item.get("exercise_id", item.get("id", "")),
            "nama_gerakan": item.get("name_id") or item.get("name") or "",
            "nama_en": item.get("name", ""),
            "category": cat,
            "kelompok_otot": CATEGORY_ID_MAP.get(cat, cat or "Lainnya"),
            "level": DIFFICULTY_TO_LEVEL.get(diff, "Pemula"),
            "intensitas": str(item.get("intensitas", "sedang")).strip().lower(),
            "nilai_met": float(item.get("met", item.get("nilai_met", 3.5))),
            "set_default": int(item.get("default_sets", item.get("set_default", 3))),
            "rep_default": str(item.get("default_reps", item.get("rep_default", "10-12 reps"))),
            "istirahat_detik": int(item.get("default_rest_sec", item.get("istirahat_detik", 60))),
            "durasi_default_menit": float(item.get("durasi_default_menit", 5.0)),
            "video_url": str(item.get("youtube_url", item.get("video_url", "")) or "").strip(),
            "catatan_teknik": str(item.get("instructions_id", item.get("catatan_teknik", "")) or "").strip(),
            "form_cues": str(item.get("form_cues_id", "") or "").strip(),
            "kontraindikasi": str(item.get("contraindications", "") or "").strip(),
            "alat": item.get("alat") or ["Bodyweight"],
            "tanpa_alat": bool(item.get("tanpa_alat", True)),
            "referensi_met": str(item.get("compendium_activity", item.get("referensi_met", "")) or "").strip(),
        })
    return normalized


def load_makanan_df() -> pd.DataFrame:
    """Memuat seluruh daftar makanan/minuman dari data/makanan.json."""
    if not os.path.exists(MAKANAN_JSON_PATH) or os.path.getsize(MAKANAN_JSON_PATH) == 0:
        return pd.DataFrame()
    return _load_makanan_cached(MAKANAN_JSON_PATH, os.path.getmtime(MAKANAN_JSON_PATH)).copy()


def load_olahraga_list() -> list[dict]:
    """Memuat seluruh daftar gerakan yang telah dinormalisasi dari data/olahraga.json."""
    if not os.path.exists(OLAHRAGA_JSON_PATH) or os.path.getsize(OLAHRAGA_JSON_PATH) == 0:
        return []
    return copy.deepcopy(_load_exercises_cached(OLAHRAGA_JSON_PATH, os.path.getmtime(OLAHRAGA_JSON_PATH)))


def _fmt_id(val: float, decimals: int = 1) -> str:
    teks = f"{float(val):.{decimals}f}"
    if decimals > 0:
        teks = teks.rstrip("0").rstrip(".")
    return teks.replace(".", ",")


def batas_kalori_minimum(jenis_kelamin: str) -> float:
    """Mengembalikan batas bawah kalori referensi umum berbasis jenis kelamin (1.500 Pria / 1.200 Wanita)."""
    jk = str(jenis_kelamin or "Pria").lower().strip()
    if jk in ["pria", "laki-laki", "male", "l"]:
        return 1500.0
    return 1200.0


_batas_kalori_minimum = batas_kalori_minimum


def validasi_profil_input(
    nama: str,
    usia: int | float | None,
    tinggi_cm: float | None,
    berat_kg: float | None,
    target_bb_kg: float | None,
    durasi_sesi_menit: int | float | None = None,
) -> list[str]:
    """Memvalidasi batas antropometri dewasa (18–85 thn), durasi sesi, dan guardrail BMI target (>= 18,5)."""
    errs: list[str] = []
    if sum(1 for ch in str(nama or "").strip() if ch.isalpha()) < 2:
        errs.append("Nama lengkap minimal 2 huruf.")

    try:
        usia_val = int(usia) if usia is not None else None
    except (TypeError, ValueError):
        usia_val = None
    if usia_val is None or not (18 <= usia_val <= 85):
        errs.append("Usia harus berada di antara 18–85 tahun (perhitungan diperuntukkan bagi pengguna dewasa).")

    try:
        tinggi_val = float(tinggi_cm) if tinggi_cm is not None else None
    except (TypeError, ValueError):
        tinggi_val = None
    if tinggi_val is None or not (120.0 <= tinggi_val <= 230.0):
        errs.append("Tinggi badan harus berada di antara 120–230 cm.")

    try:
        berat_val = float(berat_kg) if berat_kg is not None else None
    except (TypeError, ValueError):
        berat_val = None
    if berat_val is None or not (30.0 <= berat_val <= 250.0):
        errs.append("Berat badan harus berada di antara 30–250 kg.")

    try:
        target_val = float(target_bb_kg) if target_bb_kg is not None else None
    except (TypeError, ValueError):
        target_val = None
    if target_val is None or not (30.0 <= target_val <= 250.0):
        errs.append("Target berat badan harus berada di antara 30–250 kg.")

    if durasi_sesi_menit is not None:
        try:
            durasi_val = int(durasi_sesi_menit)
        except (TypeError, ValueError):
            durasi_val = -1
        if not (20 <= durasi_val <= 120):
            errs.append("Waktu per sesi harus berada di antara 20–120 menit.")

    if tinggi_val is not None and target_val is not None and 120.0 <= tinggi_val <= 230.0 and 30.0 <= target_val <= 250.0:
        bmi_target = hitung_bmi(target_val, tinggi_val)["bmi"]
        if bmi_target < 18.5:
            bb_min_aman = math.ceil(18.5 * ((tinggi_val / 100.0) ** 2) * 10.0) / 10.0
            errs.append(
                f"Target berat badan ({_fmt_id(target_val)} kg) menghasilkan BMI {_fmt_id(bmi_target)} "
                f"(< 18,5 / underweight). Pilih target minimal {_fmt_id(bb_min_aman)} kg agar tetap dalam rentang sehat."
            )
    return errs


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
        rekomendasi = (
            "Disarankan memulai secara bertahap dengan latihan ramah sendi (low-impact) sesuai kenyamanan tubuh, "
            "serta berkonsultasi dengan tenaga kesehatan bila memiliki keluhan sendi atau kondisi medis."
        )

    return {
        "bmi": bmi,
        "kategori": kategori,
        "rekomendasi_intensitas": rekomendasi,
    }


def hitung_pembagian_makro(
    berat_kg: float,
    target_kalori: float,
    tujuan_bb: str = "turun",
    tingkat_aktivitas: str = "sedang",
    level: str = "Pemula",
    tinggi_cm: float | None = None,
) -> tuple[float, float, float]:
    """Menghitung gram Protein, Karbohidrat, dan Lemak selaras AMDR (National Academies) & ISSN."""
    kal = max(float(target_kalori), 1200.0)
    bb = max(float(berat_kg), 30.0)

    # Pengaman BMI >= 30: pakai berat referensi BMI = 25 agar target protein tidak membengkak.
    bb_ref = bb
    if tinggi_cm is not None and float(tinggi_cm) > 0:
        tb_m = float(tinggi_cm) / 100.0
        if round(bb / (tb_m ** 2), 1) >= 30.0:
            bb_ref = 25.0 * (tb_m ** 2)

    tujuan = str(tujuan_bb or "turun").lower().strip()
    akt = str(tingkat_aktivitas or "sedang").lower().strip()
    lvl = str(level or "Pemula").strip().title()

    if tujuan == "jaga" and akt in ("sedenter", "sedentary", "ringan") and lvl == "Pemula":
        faktor_p = 1.2
    elif lvl in ("Menengah", "Lanjutan") and (akt in ("sedang", "berat") or tujuan == "naik"):
        faktor_p = 1.8
    else:
        faktor_p = 1.6

    min_p = math.ceil(((0.10 * kal) / 4.0) * 10.0) / 10.0
    max_p = math.floor(((0.35 * kal) / 4.0) * 10.0) / 10.0
    protein_g = round(max(min_p, min(bb_ref * faktor_p, max_p)), 1)

    min_l = math.ceil(((0.20 * kal) / 9.0) * 10.0) / 10.0
    max_l = math.floor(((0.35 * kal) / 9.0) * 10.0) / 10.0
    p_pct = (protein_g * 4.0) / kal
    lemak_pct = 0.25 if (p_pct + 0.25) <= 0.55 else max(0.20, 0.55 - p_pct)
    lemak_g = round(max(min_l, min((lemak_pct * kal) / 9.0, max_l)), 1)

    # Jika pembulatan ke atas min_l membuat karbohidrat sedikit di bawah 45%, geser protein 0.1 g selama masih >= min_p.
    if (protein_g * 4.0) + (lemak_g * 9.0) > (0.55 * kal) + 1e-6 and protein_g - 0.1 >= min_p:
        protein_g = round(protein_g - 0.1, 1)

    sisa_kalori_karbo = max(kal - (protein_g * 4.0) - (lemak_g * 9.0), 0.0)
    karbo_g = round(sisa_kalori_karbo / 4.0, 1)

    return max(protein_g, 0.0), max(karbo_g, 0.0), max(lemak_g, 0.0)


def hitung_kalori_olahraga(
    nilai_met: float,
    berat_kg: float,
    durasi_menit: float,
    net: bool = False,
) -> float:
    """Menghitung estimasi energi aktivitas (ACSM MET): Gross (net=False) atau Net (net=True)."""
    raw_met = float(nilai_met)
    met = max(raw_met, 1.0) if raw_met > 0 else 0.0
    bb = max(float(berat_kg), 0.0)
    menit = max(float(durasi_menit), 0.0)
    met_efektif = max(met - 1.0, 0.0) if net else met
    return round(met_efektif * 3.5 * (bb / 200.0) * menit, 1)


def _hitung_bmr(berat_kg: float, tinggi_cm: float, usia: int, jenis_kelamin: str) -> float:
    jk = str(jenis_kelamin or "Pria").lower().strip()
    if jk in ["pria", "laki-laki", "male", "l"]:
        return (10 * berat_kg) + (6.25 * tinggi_cm) - (5 * usia) + 5
    return (10 * berat_kg) + (6.25 * tinggi_cm) - (5 * usia) - 161


def hitung_bmr_tdee_makro(
    berat_kg: float,
    tinggi_cm: float,
    usia: int,
    jenis_kelamin: str,
    tingkat_aktivitas: str,
    target_bb_kg: float,
    durasi_minggu: int = 4,
    kalori_olahraga_harian: float = 0.0,
    tujuan_bb: str = "turun",
    level: str = "Pemula",
) -> dict:
    """Menghitung BMR (Mifflin-St Jeor), TDEE (NEAT + Net MET), makro AMDR, serta guardrail defisit & floor gender."""
    berat_kg = max(float(berat_kg), 30.0)
    tinggi_cm = max(float(tinggi_cm), 100.0)
    usia = max(int(usia), 18)

    bmr = _hitung_bmr(berat_kg, tinggi_cm, usia, jenis_kelamin)
    pengali = FAKTOR_AKTIVITAS_MAP.get(str(tingkat_aktivitas or "sedang").lower().strip(), 1.40)
    tdee = (bmr * pengali) + max(float(kalori_olahraga_harian), 0.0)

    selisih_bb = float(target_bb_kg) - berat_kg
    total_hari = max(int(durasi_minggu) * 7, 1)
    perubahan_kalori_harian = (selisih_bb * 7700) / total_hari

    peringatan = []
    if selisih_bb < 0 and abs(perubahan_kalori_harian) > 1000:
        nilai_fmt = f"{abs(round(perubahan_kalori_harian)):,}".replace(",", ".")
        peringatan.append(
            f"Defisit kalori mencapai {nilai_fmt} kkal/hari "
            "(melebihi batas referensi 1.000 kkal/hari). Defisit ditahan maksimal pada 1.000 kkal/hari."
        )
        perubahan_kalori_harian = -1000.0
    elif selisih_bb > 0 and perubahan_kalori_harian > 1000:
        nilai_fmt = f"{round(perubahan_kalori_harian):,}".replace(",", ".")
        peringatan.append(
            f"Surplus kalori ({nilai_fmt} kkal/hari) terlalu tinggi. "
            "Surplus dibatasi maksimal +750 kkal/hari."
        )
        perubahan_kalori_harian = 750.0

    min_kal = batas_kalori_minimum(jenis_kelamin)
    target_raw = tdee + perubahan_kalori_harian
    if target_raw < min_kal:
        peringatan.append(
            "Target kalori disesuaikan ke batas minimum referensi umum "
            "(1.200 kkal Wanita / 1.500 kkal Pria). Kebutuhan aman tetap bersifat individual."
        )
    target_kalori = max(int(round(max(target_raw, min_kal) / 10.0) * 10), int(min_kal))

    protein_g, karbo_g, lemak_g = hitung_pembagian_makro(
        berat_kg,
        target_kalori,
        tujuan_bb=tujuan_bb,
        tingkat_aktivitas=tingkat_aktivitas,
        level=level,
        tinggi_cm=tinggi_cm,
    )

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


def hitung_rencana_profil(profil: dict) -> dict:
    """Menghitung BMI, TDEE (NEAT + Net MET), target kalori/makro AMDR, dan estimasi minggu otomatis."""
    berat_kg = max(float(profil.get("berat_kg") or 65.0), 30.0)
    tinggi_cm = max(float(profil.get("tinggi_cm") or 168.0), 100.0)
    usia = max(int(profil.get("usia") or 25), 18)
    jenis_kelamin = str(profil.get("jenis_kelamin") or "Pria")
    tingkat_aktivitas = str(profil.get("tingkat_aktivitas") or "sedang")
    tujuan_bb = str(profil.get("tujuan_bb") or "turun").lower().strip()
    level = str(profil.get("level") or "Pemula")

    target_bb_kg = berat_kg if tujuan_bb == "jaga" else max(float(profil.get("target_bb_kg") or berat_kg), 30.0)
    frekuensi = max(1, min(7, int(profil.get("frekuensi_mingguan") or 3)))
    durasi_sesi = max(20, min(120, int(profil.get("durasi_sesi_menit") or 45)))
    intensitas = str(profil.get("intensitas") or "Sedang").title()
    met_sesi = INTENSITAS_MET_MAP.get(intensitas, 5.5)

    kal_olahraga_harian = (hitung_kalori_olahraga(met_sesi, berat_kg, durasi_sesi, net=True) * frekuensi) / 7.0
    bmi_res = hitung_bmi(berat_kg, tinggi_cm)
    bmr = _hitung_bmr(berat_kg, tinggi_cm, usia, jenis_kelamin)
    pengali = FAKTOR_AKTIVITAS_MAP.get(tingkat_aktivitas.lower().strip(), 1.40)
    tdee = (bmr * pengali) + kal_olahraga_harian

    delta = TUJUAN_BB_DELTA.get(tujuan_bb, 0)
    peringatan: list[str] = []
    min_kal = batas_kalori_minimum(jenis_kelamin)
    target_raw = tdee + delta
    if target_raw < min_kal:
        peringatan.append(
            "Target kalori disesuaikan ke batas minimum referensi umum "
            "(1.200 kkal Wanita / 1.500 kkal Pria). Kebutuhan aman tetap bersifat individual."
        )
    target_kalori = max(int(round(max(target_raw, min_kal) / 10.0) * 10), int(min_kal))

    protein_g, karbo_g, lemak_g = hitung_pembagian_makro(
        berat_kg,
        target_kalori,
        tujuan_bb=tujuan_bb,
        tingkat_aktivitas=tingkat_aktivitas,
        level=level,
        tinggi_cm=tinggi_cm,
    )
    selisih_aktual = round(target_kalori - tdee)

    if tujuan_bb == "jaga" or abs(target_bb_kg - berat_kg) < 0.1:
        estimasi_minggu = None
        estimasi_label = "Program Berkelanjutan (Maintenance)"
    else:
        eff_delta = abs(target_kalori - tdee) if (target_kalori - tdee) * (target_bb_kg - berat_kg) > 0 else abs(delta)
        estimasi_minggu = round((abs(target_bb_kg - berat_kg) * 7700.0) / (max(eff_delta, 100.0) * 7.0), 1)
        estimasi_minggu = max(estimasi_minggu, 1.0)
        estimasi_label = f"{estimasi_minggu:.1f} minggu"

    return {
        **bmi_res,
        "bmr_kkal": round(bmr),
        "tdee_kkal": round(tdee),
        "target_kalori_kkal": target_kalori,
        "protein_g": protein_g,
        "karbo_g": karbo_g,
        "lemak_g": lemak_g,
        "selisih_kalori_harian": selisih_aktual,
        "kalori_olahraga_harian": round(kal_olahraga_harian, 1),
        "estimasi_minggu": estimasi_minggu,
        "estimasi_label": estimasi_label,
        "peringatan": peringatan,
    }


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

    if target_bb_kg < berat_awal_kg - 0.05 and selisih_kalori_harian >= 0:
        peringatan_arah = (
            "Arah target tidak sesuai: target Anda menurunkan berat badan, tetapi kalori harian berada di atas TDEE (surplus)."
        )
    elif target_bb_kg > berat_awal_kg + 0.05 and selisih_kalori_harian <= 0:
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
            and target_bb_kg < berat_awal_kg - 0.05
            and perubahan_bb_per_minggu < 0
            and bb_berikutnya <= target_bb_kg
        )
        mencapai_naik = (
            peringatan_arah is None
            and target_bb_kg > berat_awal_kg + 0.05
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
    return re.sub(r"[^a-z0-9\s]", " ", str(teks).lower()).strip()


def parse_ukuran_porsi(porsi_standar: str) -> tuple[float, str]:
    """Mengekstrak ukuran standar (angka, satuan g/ml) dari string porsi_standar."""
    m = re.search(r"\((\d+(?:\.\d+)?)\s*(g|ml)\)", str(porsi_standar), re.IGNORECASE)
    if m:
        return float(m.group(1)), m.group(2).lower()
    return 100.0, "g"


def hitung_nutrisi_per_ukuran(baris: dict | pd.Series, jumlah: float) -> dict:
    """Menghitung kalori dan makronutrisi berdasarkan berat/volume (gram atau ml) dari baris database."""
    berat_raw = baris.get("porsi_berat") if hasattr(baris, "get") else None
    satuan_raw = baris.get("porsi_satuan") if hasattr(baris, "get") else None
    if berat_raw is not None and pd.notna(berat_raw) and float(berat_raw) > 0 and satuan_raw:
        berat_std, satuan = float(berat_raw), str(satuan_raw).lower()
    else:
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


def cari_makanan_fuzzy(
    nama_dicari: str,
    porsi: float = 1.0,
    batas_skor: int = 65,
    extra_foods: list[dict] | None = None,
) -> dict:
    """Mencari makanan di data/makanan.json dan menu kustom dengan prioritas kecocokan langsung lalu RapidFuzz."""
    df = load_makanan_df()
    if extra_foods:
        df_extra = pd.DataFrame(extra_foods)
        df = pd.concat([df, df_extra], ignore_index=True) if not df.empty else df_extra
    if df.empty:
        return {"status": "error", "pesan": "File data/makanan.json belum terisi data."}

    daftar_nama = df["nama_makanan"].astype(str).tolist()
    if "nama_cari" in df.columns:
        daftar_norm = [_norm_teks(c or n) for c, n in zip(df["nama_cari"].fillna(""), daftar_nama)]
    else:
        daftar_norm = [_norm_teks(n) for n in daftar_nama]
    query_norm = _norm_teks(str(nama_dicari))

    idx = None
    skor = 0.0

    for i, nama_n in enumerate(daftar_norm):
        if query_norm == nama_n or query_norm == _norm_teks(daftar_nama[i]):
            idx, skor = i, 100.0
            break
    if idx is None and len(query_norm) >= 3:
        for i, nama_n in enumerate(daftar_norm):
            if nama_n.startswith(query_norm) or _norm_teks(daftar_nama[i]).startswith(query_norm):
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


def _normalisasi_hari_luang(hari_luang: list[str] | None, frekuensi: int) -> list[str]:
    if hari_luang:
        terpilih = [h for h in HARI_URUT if h in hari_luang]
        if not terpilih:
            # Terima juga nama hari penuh seperti "Senin" jika dikirim dari tool AI.
            rev_penuh = {v.lower(): k for k, v in HARI_PENUH_MAP.items()}
            norm_list = [rev_penuh.get(str(h).strip().lower(), str(h)[:3].title()) for h in hari_luang]
            terpilih = [h for h in HARI_URUT if h in norm_list]
        if terpilih:
            return [HARI_PENUH_MAP[h] for h in terpilih]

    preset = {
        1: ["Sen"],
        2: ["Sen", "Kam"],
        3: ["Sen", "Rab", "Jum"],
        4: ["Sen", "Sel", "Kam", "Jum"],
        5: ["Sen", "Sel", "Rab", "Jum", "Sab"],
        6: ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab"],
        7: HARI_URUT,
    }
    frek_aman = max(1, min(7, int(frekuensi or 3)))
    return [HARI_PENUH_MAP[h] for h in preset[frek_aman]]


def _kategori_prioritas_dari_fokus(fokus_otot: list[str] | None) -> list[str]:
    fokus_valid = [f for f in (fokus_otot or ["Seluruh Tubuh"]) if f in FOKUS_TO_CATEGORIES]
    if not fokus_valid:
        fokus_valid = ["Seluruh Tubuh"]
    prioritas: list[str] = []
    for f in fokus_valid[:2]:
        for cat in FOKUS_TO_CATEGORIES[f]:
            if cat not in prioritas:
                prioritas.append(cat)
    return prioritas


def _param_latihan_dari_profil(level: str, tingkat_aktivitas: str, intensitas: str) -> dict:
    lvl_norm = str(level or "Pemula").strip().title()
    if lvl_norm not in ("Pemula", "Menengah", "Lanjutan"):
        lvl_norm = "Pemula"
    akt_norm = str(tingkat_aktivitas or "sedang").strip().lower()
    int_norm = str(intensitas or "Sedang").strip().title()
    if int_norm not in INTENSITAS_MET_MAP:
        int_norm = "Sedang"

    base_met = INTENSITAS_MET_MAP[int_norm]
    lvl_offset = {"Pemula": -0.7, "Menengah": 0.0, "Lanjutan": 1.2}[lvl_norm]
    akt_offset = {"sedenter": -0.5, "sedentary": -0.5, "ringan": -0.2, "sedang": 0.0, "berat": 0.4}.get(akt_norm, 0.0)
    target_met = max(2.8, min(10.5, base_met + lvl_offset + akt_offset))

    # Gunakan ranking kedekatan level agar level Lanjutan tetap kaya variasi meski hanya 1 gerakan Advanced murni.
    if lvl_norm == "Pemula":
        rank_level = {"Pemula": 0, "Menengah": 1, "Lanjutan": 2}
        set_delta = -1 if akt_norm in ("sedenter", "sedentary") else 0
        rest_delta = 15 if akt_norm in ("sedenter", "sedentary") else 0
    elif lvl_norm == "Menengah":
        rank_level = {"Menengah": 0, "Pemula": 1, "Lanjutan": 1}
        set_delta = 0
        rest_delta = 0
    else:
        rank_level = {"Lanjutan": 0, "Menengah": 1, "Pemula": 2}
        set_delta = 1 if akt_norm in ("sedang", "berat") else 0
        rest_delta = -15 if akt_norm in ("sedang", "berat") else 0

    return {
        "level": lvl_norm,
        "aktivitas": akt_norm,
        "intensitas": int_norm,
        "target_met": target_met,
        "rank_level": rank_level,
        "set_delta": set_delta,
        "rest_delta": rest_delta,
    }


def _jumlah_gerakan_dari_durasi(durasi_menit: int) -> int:
    d = int(durasi_menit or 0)
    if d <= 0:
        return 0
    if d <= 20:
        return 3
    if d <= 35:
        return 4
    if d <= 50:
        return 5
    if d <= 70:
        return 6
    return 7


def hitung_durasi_jadwal(estimasi_minggu: float | None) -> dict:
    """Mengonversi estimasi minggu menjadi rincian minggu penuh + sisa hari dengan batas maksimal 52 minggu (364 hari)."""
    if estimasi_minggu is None:
        return {
            "total_hari": 30,
            "minggu_penuh": 4,
            "sisa_hari": 2,
            "total_minggu_tampil": 5,
            "melebihi_batas": False,
            "label": "4 minggu + 2 hari (Maintenance)",
        }

    est = float(estimasi_minggu)
    if est > MAX_DURASI_MINGGU:
        return {
            "total_hari": math.ceil(round(est * 7.0, 6)),
            "minggu_penuh": int(est),
            "sisa_hari": 0,
            "total_minggu_tampil": math.ceil(est),
            "melebihi_batas": True,
            "label": f"{est:.1f} minggu",
        }

    est = max(est, 1.0 / 7.0)
    minggu_penuh = int(est)
    sisa_hari = math.ceil(round((est - minggu_penuh) * 7.0, 6))
    if sisa_hari >= 7:
        minggu_penuh += 1
        sisa_hari = 0
    total_hari = minggu_penuh * 7 + sisa_hari
    melebihi_batas = total_hari > MAX_DURASI_HARI
    total_minggu_tampil = minggu_penuh + (1 if sisa_hari > 0 else 0)
    label = f"{minggu_penuh} minggu + {sisa_hari} hari" if sisa_hari > 0 else f"{minggu_penuh} minggu"
    return {
        "total_hari": total_hari,
        "minggu_penuh": minggu_penuh,
        "sisa_hari": sisa_hari,
        "total_minggu_tampil": total_minggu_tampil,
        "melebihi_batas": melebihi_batas,
        "label": label,
    }


def buat_jadwal_latihan_4_minggu(
    level: str = "Pemula",
    tingkat_aktivitas: str = "sedang",
    fokus_otot: list[str] | None = None,
    hari_luang: list[str] | None = None,
    frekuensi_mingguan: int = 3,
    durasi_sesi_menit: int = 45,
    intensitas: str = "Sedang",
    estimasi_minggu: float | None = None,
) -> dict:
    """Menyusun jadwal latihan penuh (hingga 52 minggu) dari olahraga.json sesuai profil dan fokus otot."""
    dur = hitung_durasi_jadwal(estimasi_minggu)
    if dur["melebihi_batas"]:
        return {
            "status": "melebihi_batas",
            "pesan": PESAN_BATAS_DURASI,
            "estimasi_minggu": estimasi_minggu,
        }

    semua_gerakan = load_olahraga_list()
    if not semua_gerakan:
        return {"status": "error", "pesan": "File data/olahraga.json belum terisi data."}

    param = _param_latihan_dari_profil(level, tingkat_aktivitas, intensitas)
    hari_latihan = _normalisasi_hari_luang(hari_luang, frekuensi_mingguan)
    jumlah_gerakan = max(3, _jumlah_gerakan_dari_durasi(durasi_sesi_menit))

    fokus_list = [f for f in (fokus_otot or ["Seluruh Tubuh"]) if f in FOKUS_TO_CATEGORIES][:2] or ["Seluruh Tubuh"]
    cat_prioritas = _kategori_prioritas_dari_fokus(fokus_list)
    cat_tambahan = [
        c for c in [
            "Full Body & Compound",
            "Legs",
            "Chest",
            "Back",
            "Shoulders",
            "Core & Abs",
            "Arms",
            "Cardio & Conditioning",
        ]
        if c not in cat_prioritas
    ]

    def _urut_kandidat(item: dict) -> tuple:
        return (
            param["rank_level"].get(item["level"], 2),
            round(abs(item["nilai_met"] - param["target_met"]), 2),
            item["id"],
        )

    per_kategori: dict[str, list[dict]] = {}
    for g in semua_gerakan:
        per_kategori.setdefault(g["category"], []).append(g)
    for cat in per_kategori:
        per_kategori[cat].sort(key=_urut_kandidat)

    slot_prioritas = jumlah_gerakan if len(cat_prioritas) >= 5 else max(2, round(jumlah_gerakan * 0.6))
    fokus_label = " + ".join(fokus_list)
    jadwal_4_minggu: list[dict] = []

    for minggu in range(1, dur["total_minggu_tampil"] + 1):
        # Progresi volume ringan di Minggu 3 untuk level Menengah/Lanjutan yang cukup aktif.
        progresi_m3 = 1 if (minggu == 3 and param["level"] in ("Menengah", "Lanjutan") and param["aktivitas"] in ("sedang", "berat")) else 0
        if dur["sisa_hari"] > 0 and minggu == dur["total_minggu_tampil"]:
            hari_minggu_ini = [h for h in hari_latihan if HARI_INDEX_MAP.get(h, 0) < dur["sisa_hari"]]
        else:
            hari_minggu_ini = hari_latihan

        for idx_hari, hari in enumerate(hari_minggu_ini):
            terpilih: list[dict] = []
            seen_ids: set[str] = set()

            def _ambil_dari_urutan(cats: list[str], target_total: int, offset_seed: int) -> None:
                if not cats:
                    return
                putaran = 0
                while len(terpilih) < target_total and putaran < 6:
                    added = False
                    for c_idx, cat in enumerate(cats):
                        if len(terpilih) >= target_total:
                            break
                        kandidat = per_kategori.get(cat, [])
                        if not kandidat:
                            continue
                        pos = (minggu + idx_hari + c_idx + putaran + offset_seed) % len(kandidat)
                        g = kandidat[pos]
                        if g["id"] in seen_ids:
                            # Cari alternatif belum terpakai di kategori yang sama.
                            alt = next((x for x in kandidat if x["id"] not in seen_ids), None)
                            if alt is None:
                                continue
                            g = alt
                        seen_ids.add(g["id"])
                        set_val = max(2, min(5, int(g["set_default"]) + param["set_delta"] + progresi_m3))
                        rest_val = max(30, min(120, int(g["istirahat_detik"]) + param["rest_delta"]))
                        terpilih.append({
                            "id": g["id"],
                            "gerakan": g["nama_gerakan"],
                            "kelompok_otot": g["kelompok_otot"],
                            "nilai_met": g["nilai_met"],
                            "set": set_val,
                            "repetisi": g["rep_default"],
                            "istirahat_detik": rest_val,
                            "video_url": g["video_url"],
                        })
                        added = True
                    if not added:
                        break
                    putaran += 1

            _ambil_dari_urutan(cat_prioritas, slot_prioritas, 0)
            _ambil_dari_urutan(cat_tambahan or cat_prioritas, jumlah_gerakan, 2)

            jadwal_4_minggu.append({
                "minggu": minggu,
                "hari": hari,
                "fokus": f"{fokus_label} ({param['level']} • {param['intensitas']})",
                "daftar_gerakan": terpilih,
            })

    return {
        "status": "sukses",
        "durasi_label": dur["label"],
        "total_minggu": dur["total_minggu_tampil"],
        "catatan_program": (
            f"Jadwal {dur['label']} disusun untuk {len(hari_latihan)} hari/minggu "
            f"({', '.join(hari_latihan)}), fokus {fokus_label}, level {param['level']}."
        ),
        "jadwal": jadwal_4_minggu,
    }


def sesuaikan_jadwal_halangan(jadwal: list[dict], index_sesi: int, mode: str) -> tuple[list[dict], str]:
    """Menyesuaikan sesi jadwal saat user berhalangan: 'berhalangan' atau 'ringan'."""
    if not jadwal or not (0 <= index_sesi < len(jadwal)):
        raise ValueError("Indeks sesi tidak valid.")
    mode_norm = str(mode).strip().lower()
    if mode_norm not in ("berhalangan", "ringan"):
        raise ValueError("Mode harus salah satu dari: 'berhalangan' atau 'ringan'.")

    jadwal_baru = copy.deepcopy(jadwal)
    sesi = jadwal_baru[index_sesi]
    label_sesi = f"Minggu {sesi['minggu']} - {sesi['hari']}"

    if mode_norm == "berhalangan":
        sesi["status"] = "berhalangan"
        sesi["catatan_status"] = (
            "Sesi ditandai berhalangan. Checklist latihan hari ini dikunci tanpa menambah minggu susulan."
        )
        pesan = f"{label_sesi} ditandai Berhalangan."
    else:
        sesi["status"] = "pemulihan_ringan"
        sesi["catatan_status"] = "Mode kurang fit: volume set dikurangi (-1 set, minimal 1 set)."
        for g in sesi.get("daftar_gerakan", []):
            g["set"] = max(1, int(g.get("set", 1)) - 1)
        pesan = f"{label_sesi} diringankan (-1 set per gerakan)."

    return jadwal_baru, pesan


def rekomendasikan_gerakan_sesi(
    durasi_menit: int,
    intensitas: str,
    level: str = "Pemula",
    tingkat_aktivitas: str = "sedang",
    fokus_otot: list[str] | None = None,
) -> dict:
    """Merekomendasikan variasi gerakan deterministik sesuai durasi sesi, intensitas, pengalaman, aktivitas, dan fokus otot."""
    param = _param_latihan_dari_profil(level, tingkat_aktivitas, intensitas)
    label_met_map = {
        "Ringan": "Ringan (MET <= 4,5)",
        "Sedang": "Sedang (MET 3,8 - 6,5)",
        "Berat": "Berat (MET >= 5,0)",
    }
    jumlah_target = _jumlah_gerakan_dari_durasi(durasi_menit)
    semua_gerakan = load_olahraga_list()

    if jumlah_target == 0 or not semua_gerakan:
        return {
            "intensitas": param["intensitas"],
            "label_met": label_met_map[param["intensitas"]],
            "durasi_menit": int(durasi_menit or 0),
            "jumlah_target": jumlah_target,
            "gerakan": [],
        }

    cat_prioritas = _kategori_prioritas_dari_fokus(fokus_otot)

    def _sort_key(g: dict) -> tuple:
        in_fokus = 0 if g["category"] in cat_prioritas else 1
        return (
            in_fokus,
            param["rank_level"].get(g["level"], 2),
            round(abs(g["nilai_met"] - param["target_met"]), 2),
            g["id"],
        )

    kandidat_urut = sorted(semua_gerakan, key=_sort_key)
    terpilih: list[dict] = []
    seen_cat: dict[str, int] = {}

    for g in kandidat_urut:
        if len(terpilih) >= jumlah_target:
            break
        if seen_cat.get(g["category"], 0) >= 2:
            continue
        seen_cat[g["category"]] = seen_cat.get(g["category"], 0) + 1
        set_val = max(2, min(5, int(g["set_default"]) + param["set_delta"]))
        rest_val = max(30, min(120, int(g["istirahat_detik"]) + param["rest_delta"]))
        terpilih.append({
            "id": g["id"],
            "gerakan": g["nama_gerakan"],
            "kelompok_otot": g["kelompok_otot"],
            "level": g["level"],
            "nilai_met": g["nilai_met"],
            "set": set_val,
            "repetisi": g["rep_default"],
            "set_x_rep": f"{set_val} set x {g['rep_default']}",
            "istirahat_detik": rest_val,
            "video_url": g["video_url"],
        })

    return {
        "intensitas": param["intensitas"],
        "label_met": label_met_map[param["intensitas"]],
        "durasi_menit": int(durasi_menit or 0),
        "jumlah_target": jumlah_target,
        "gerakan": terpilih,
    }


def buat_evaluasi_harian_analitis(
    profil: dict,
    makro: dict,
    kuota: dict,
    water_ml: int,
    sesi_aktif: dict | None,
    todos: list[dict],
    water_target_ml: int = 2000,
    konfirmasi_kosong: bool = False,
) -> dict:
    """Menyusun evaluasi harian analitis (3 bagian): analisis gerakan tertunda, neraca energi/hidrasi, dan langkah konkret besok."""
    berat_kg = max(float(profil.get("berat_kg") or 65.0), 30.0)
    durasi_sesi = max(float(profil.get("durasi_sesi_menit") or 45.0), 15.0)
    tujuan_bb = str(profil.get("tujuan_bb") or "turun").lower().strip()
    tdee = float(makro.get("tdee_kkal") or kuota.get("target_kal") or 2000.0)

    gerakan_belum: list[str] = []
    otot_tertunda: list[str] = []
    kalori_belum = 0.0

    if not sesi_aktif:
        analisis_latihan = (
            "Belum ada sesi latihan aktif hari ini. Susun jadwal latihan 4 minggu terlebih dahulu "
            "agar gerakan dan estimasi energi aktivitas dapat dipantau."
        )
    else:
        daftar_gerakan = sesi_aktif.get("daftar_gerakan") or []
        durasi_per_gerakan = max(durasi_sesi / max(len(daftar_gerakan), 1), 3.0)
        st_sesi = sesi_aktif.get("status", "normal")

        if st_sesi == "berhalangan":
            for g in daftar_gerakan:
                nama_g = str(g.get("gerakan", "-"))
                otot_g = str(g.get("kelompok_otot", "-"))
                gerakan_belum.append(nama_g)
                if otot_g not in otot_tertunda:
                    otot_tertunda.append(otot_g)
                kalori_belum += hitung_kalori_olahraga(float(g.get("nilai_met") or 4.0), berat_kg, durasi_per_gerakan)
            kalori_belum = round(kalori_belum, 1)
            analisis_latihan = (
                f"Sesi **Minggu {sesi_aktif.get('minggu')} - {sesi_aktif.get('hari')}** berstatus **Berhalangan**. "
                f"{len(gerakan_belum)} gerakan ({', '.join(gerakan_belum)}) tidak dijalankan, sehingga otot "
                f"**{', '.join(otot_tertunda)}** tertunda dan estimasi **{round(kalori_belum)} kkal** belum terbakar hari ini."
            )
        else:
            todo_latihan = [
                t for t in todos
                if not str(t.get("id", "")).startswith("todo_nutrisi_")
            ]
            total_kal_sesi = 0.0
            semua_otot: list[str] = []
            for idx, g in enumerate(daftar_gerakan):
                nama_g = str(g.get("gerakan", "-"))
                otot_g = str(g.get("kelompok_otot", "-"))
                if otot_g not in semua_otot:
                    semua_otot.append(otot_g)
                kal_g = hitung_kalori_olahraga(float(g.get("nilai_met") or 4.0), berat_kg, durasi_per_gerakan)
                total_kal_sesi += kal_g
                sudah = bool(todo_latihan[idx].get("done")) if idx < len(todo_latihan) else False
                if not sudah:
                    gerakan_belum.append(nama_g)
                    if otot_g not in otot_tertunda:
                        otot_tertunda.append(otot_g)
                    kalori_belum += kal_g

            kalori_belum = round(kalori_belum, 1)
            if gerakan_belum:
                analisis_latihan = (
                    f"Pada sesi **Minggu {sesi_aktif.get('minggu')} - {sesi_aktif.get('hari')}**, masih ada "
                    f"**{len(gerakan_belum)} gerakan belum dicentang**: **{', '.join(gerakan_belum)}**. "
                    f"Kelompok otot yang tertunda: **{', '.join(otot_tertunda)}**, dengan estimasi "
                    f"**{round(kalori_belum)} kkal** yang belum terbakar."
                )
            else:
                analisis_latihan = (
                    f"Seluruh {len(daftar_gerakan)} gerakan pada sesi **Minggu {sesi_aktif.get('minggu')} - {sesi_aktif.get('hari')}** "
                    f"telah selesai (otot **{', '.join(semua_otot)}** terlatih dengan estimasi pembakaran **{round(total_kal_sesi)} kkal**)."
                )

    terpakai_kal = float(kuota.get("terpakai_kal", 0.0))
    target_kal = float(kuota.get("target_kal", 2000.0))
    terpakai_pro = float(kuota.get("terpakai_pro", 0.0))
    target_pro = float(kuota.get("target_pro", 100.0))

    selisih_target_kal = round(terpakai_kal - target_kal)
    selisih_tdee = round(terpakai_kal - tdee)
    sisa_pro = round(target_pro - terpakai_pro, 1)
    sisa_air = max(0, int(water_target_ml) - int(water_ml))

    if terpakai_kal == 0:
        status_kal = f"Belum ada log makan tercatat (jatah harian {round(target_kal)} kkal)."
    elif selisih_target_kal > 0:
        status_kal = (
            f"Asupan melebihi target sebesar **+{selisih_target_kal} kkal** "
            f"({selisih_tdee:+d} kkal vs TDEE {round(tdee)} kkal)."
        )
    elif selisih_target_kal < 0:
        status_kal = (
            f"Masih tersisa **{abs(selisih_target_kal)} kkal** menuju target "
            f"(saat ini {selisih_tdee:+d} kkal vs TDEE {round(tdee)} kkal)."
        )
    else:
        status_kal = f"Asupan tepat pada target harian ({round(target_kal)} kkal)."

    if sisa_pro > 0:
        status_pro = f"Protein kurang **{sisa_pro:.1f} g** dari target {target_pro:.1f} g."
    else:
        status_pro = f"Target protein ({target_pro:.1f} g) telah terpenuhi (+{abs(sisa_pro):.1f} g)."

    if sisa_air > 0:
        status_air = f"Hidrasi kurang **{sisa_air} ml** menuju {water_target_ml} ml."
    else:
        status_air = f"Target hidrasi {water_target_ml} ml sudah tercapai."

    neraca_energi = f"{status_kal} {status_pro} {status_air}"

    langkah: list[str] = []
    if gerakan_belum:
        contoh_g = ", ".join(gerakan_belum[:2])
        langkah.append(
            f"Awali sesi berikutnya dengan menyelesaikan gerakan yang tertunda ({contoh_g}) untuk melatih otot {', '.join(otot_tertunda)}."
        )
    if sisa_pro > 15:
        langkah.append(
            f"Tambahkan sumber protein tinggi (mis. dada ayam, ikan tongkol, telur, atau tempe) untuk menutup kekurangan {sisa_pro:.0f} g protein."
        )
    if selisih_target_kal > 150 and tujuan_bb == "turun":
        langkah.append(
            f"Kurangi porsi karbohidrat/gorengan sekitar {min(selisih_target_kal, 350)} kkal besok agar tren defisit tetap terjaga."
        )
    elif tujuan_bb == "naik" and terpakai_kal > 0 and selisih_target_kal < -250:
        langkah.append(
            f"Tambahkan 1 porsi camilan padat gizi (~{min(abs(selisih_target_kal), 350)} kkal) agar target surplus +300 kkal/hari tercapai."
        )
    if konfirmasi_kosong and (terpakai_kal == 0 or water_ml == 0):
        langkah.append(
            "Karena hari ini terkonfirmasi belum ada asupan makan/minum, prioritaskan rehidrasi bertahap "
            "dan awali pemulihan dengan makanan ringan bergizi seimbang (protein + karbohidrat kompleks) "
            "serta hindari latihan intensitas berat sebelum energi pulih."
        )
    if sisa_air > 0:
        langkah.append(f"Siapkan botol minum agar tambahan {sisa_air} ml air putih terpenuhi bertahap sejak pagi.")
    if not langkah:
        langkah.append("Pertahankan pola makan, kecukupan protein, hidrasi, dan konsistensi latihan hari ini untuk besok.")

    return {
        "analisis_latihan": analisis_latihan,
        "neraca_energi": neraca_energi,
        "langkah_besok": " ".join(langkah),
        "gerakan_belum": gerakan_belum,
        "otot_tertunda": otot_tertunda,
        "kalori_belum_terbakar": kalori_belum,
    }


def hitung_evaluasi_total(
    profil: dict,
    makro: dict,
    progress_history: list[dict] | None,
) -> dict:
    """Menghitung KPI perubahan BB, pencapaian target (%), dan laju mingguan aktual vs rencana."""
    berat_awal = float(profil.get("berat_awal_kg") or profil.get("berat_kg") or 65.0)
    target_bb = float(profil.get("target_bb_kg") or berat_awal)
    tujuan_bb = str(profil.get("tujuan_bb") or "turun").lower().strip()

    riwayat = list(progress_history or [])
    riwayat_terurut = sorted(riwayat, key=lambda x: str(x.get("tanggal", "")))

    berat_terkini = float(riwayat_terurut[-1]["berat_kg"]) if riwayat_terurut else float(profil.get("berat_kg") or berat_awal)
    perubahan_kg = round(berat_terkini - berat_awal, 2)

    if tujuan_bb == "jaga" or abs(target_bb - berat_awal) < 0.1:
        pencapaian_pct = None
        pencapaian_label = "Maintenance"
    else:
        selisih_rencana = target_bb - berat_awal
        kemajuan = ((berat_terkini - berat_awal) / selisih_rencana) * 100.0
        pencapaian_pct = round(max(0.0, min(100.0, kemajuan)), 1)
        pencapaian_label = f"{pencapaian_pct:.1f}%"

    tdee = float(makro.get("tdee_kkal") or 2000.0)
    target_kal = float(makro.get("target_kalori_kkal") or tdee)
    laju_rencana = round(((target_kal - tdee) * 7.0) / 7700.0, 2)

    laju_aktual: float | None = None
    try:
        if len(riwayat_terurut) >= 2:
            d0 = date.fromisoformat(str(riwayat_terurut[0]["tanggal"]))
            d1 = date.fromisoformat(str(riwayat_terurut[-1]["tanggal"]))
            delta_hari = (d1 - d0).days
            if delta_hari >= 1:
                laju_aktual = round(((float(riwayat_terurut[-1]["berat_kg"]) - float(riwayat_terurut[0]["berat_kg"])) / delta_hari) * 7.0, 2)
        elif len(riwayat_terurut) == 1 and profil.get("tanggal_mulai"):
            d0 = date.fromisoformat(str(profil["tanggal_mulai"]))
            d1 = date.fromisoformat(str(riwayat_terurut[0]["tanggal"]))
            delta_hari = (d1 - d0).days
            if delta_hari >= 1:
                laju_aktual = round(((float(riwayat_terurut[0]["berat_kg"]) - berat_awal) / delta_hari) * 7.0, 2)
    except (TypeError, ValueError):
        laju_aktual = None

    return {
        "berat_awal_kg": round(berat_awal, 1),
        "berat_terkini_kg": round(berat_terkini, 1),
        "target_bb_kg": round(target_bb, 1),
        "perubahan_kg": perubahan_kg,
        "pencapaian_pct": pencapaian_pct,
        "pencapaian_label": pencapaian_label,
        "laju_rencana_mingguan": laju_rencana,
        "laju_aktual_mingguan": laju_aktual,
        "riwayat_terurut": riwayat_terurut,
    }


BACKUP_STATE_KEYS = (
    "user_profile",
    "macro_target",
    "daily_intake_log",
    "water_ml",
    "workout_schedule_4w",
    "todos_by_session",
    "progress_history",
    "custom_foods",
)


def ekspor_progres_json(state) -> str:
    """Mengekspor 8 kunci state progres pengguna ke JSON terstruktur."""
    payload = {k: state.get(k) for k in BACKUP_STATE_KEYS}
    payload["schema_version"] = 2
    return json.dumps(payload, ensure_ascii=False, indent=2)


def validasi_impor_progres(raw_data: bytes | str) -> dict:
    """Memvalidasi dan menormalkan file backup progres (.json) sebelum dimuat ke session state."""
    try:
        teks = raw_data.decode("utf-8") if isinstance(raw_data, (bytes, bytearray)) else str(raw_data)
        data = json.loads(teks)
    except Exception as exc:
        raise ValueError("File JSON tidak valid atau rusak.") from exc

    if not isinstance(data, dict):
        raise ValueError("Format backup harus berupa objek JSON.")

    profil = data.get("user_profile")
    if not isinstance(profil, dict) or not profil.get("berat_kg") or not profil.get("tinggi_cm"):
        raise ValueError("Data `user_profile` tidak lengkap di dalam file backup.")

    profil_clean = dict(profil)
    profil_clean.setdefault("berat_awal_kg", float(profil_clean["berat_kg"]))

    makro = data.get("macro_target")
    if not isinstance(makro, dict) or not makro.get("target_kalori_kkal"):
        makro = hitung_rencana_profil(profil_clean)

    log_makan = data.get("daily_intake_log")
    if not isinstance(log_makan, list):
        log_makan = []

    jadwal = data.get("workout_schedule_4w")
    if jadwal is not None and not isinstance(jadwal, list):
        jadwal = None

    todos_map = data.get("todos_by_session")
    if not isinstance(todos_map, dict):
        todos_map = {}

    progress_hist = data.get("progress_history")
    if not isinstance(progress_hist, list):
        progress_hist = []

    custom_foods = data.get("custom_foods")
    if not isinstance(custom_foods, list):
        custom_foods = []

    return {
        "user_profile": profil_clean,
        "macro_target": makro,
        "daily_intake_log": log_makan,
        "water_ml": max(0, int(data.get("water_ml") or 0)),
        "workout_schedule_4w": jadwal,
        "todos_by_session": todos_map,
        "progress_history": progress_hist,
        "custom_foods": custom_foods,
    }
