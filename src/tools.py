import pandas as pd

from src.engine import (
    buat_jadwal_latihan_4_minggu,
    cari_makanan_fuzzy,
    hitung_bmi,
    hitung_bmr_tdee_makro,
    sesuaikan_jadwal_halangan,
    simulasi_proyeksi_bb,
)

# Cadangan state saat dijalankan di terminal tanpa Streamlit runtime.
_FALLBACK_STATE: dict = {}
_STATUS_CONTAINER = None


def set_status_container(container) -> None:
    global _STATUS_CONTAINER
    _STATUS_CONTAINER = container


def _log_status(pesan: str) -> None:
    if _STATUS_CONTAINER is not None:
        try:
            _STATUS_CONTAINER.write(pesan)
        except Exception:
            pass


def _get_state():
    try:
        import streamlit as st
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        if get_script_run_ctx() is not None:
            return st.session_state
    except Exception:
        pass
    return _FALLBACK_STATE


def _safe_float(val, default: float) -> float:
    if val is None or val == "" or str(val).lower() == "null":
        return float(default)
    try:
        return float(val)
    except (TypeError, ValueError):
        return float(default)


def _safe_int(val, default: int) -> int:
    if val is None or val == "" or str(val).lower() == "null":
        return int(default)
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return int(default)


def _safe_bool(val, default: bool = True) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    low = str(val).strip().lower()
    if low in ("false", "0", "no", "tidak"):
        return False
    if low in ("true", "1", "yes", "ya"):
        return True
    return default


def _ambil_profil_aman() -> dict:
    default_profil = {
        "berat_kg": 65.0,
        "tinggi_cm": 168.0,
        "usia": 22,
        "jenis_kelamin": "Pria",
        "tingkat_aktivitas": "sedang",
        "target_bb_kg": 60.0,
        "durasi_minggu": 8,
        "lokasi_latihan": "Home",
        "level": "Pemula",
        "jam_tidur": 7.0,
    }
    state = _get_state()
    if "user_profile" in state and isinstance(state["user_profile"], dict):
        profil = default_profil.copy()
        profil.update(state["user_profile"])
        return profil
    return default_profil


def tool_hitung_kalori_dan_makro(
    target_bb_kg: float | None = None,
    durasi_minggu: int | None = None,
    tingkat_aktivitas: str | None = None,
    kalori_olahraga_harian: float = 0.0,
) -> dict:
    """Menghitung BMI, BMR, TDEE, kebutuhan kalori harian, dan pembagian makronutrisi."""
    _log_status("Menghitung kebutuhan kalori dan makronutrisi...")
    profil = _ambil_profil_aman()
    berat = _safe_float(profil.get("berat_kg"), 65.0)
    tinggi = _safe_float(profil.get("tinggi_cm"), 168.0)
    usia = _safe_int(profil.get("usia"), 22)
    jk = str(profil.get("jenis_kelamin", "Pria"))
    aktivitas = str(tingkat_aktivitas) if tingkat_aktivitas else str(profil.get("tingkat_aktivitas", "sedang"))
    target_bb = _safe_float(target_bb_kg, profil.get("target_bb_kg", 60.0))
    minggu = max(_safe_int(durasi_minggu, profil.get("durasi_minggu", 8)), 1)
    kal_olahraga = max(_safe_float(kalori_olahraga_harian, 0.0), 0.0)

    hasil_bmi = hitung_bmi(berat_kg=berat, tinggi_cm=tinggi)
    hasil_makro = hitung_bmr_tdee_makro(
        berat_kg=berat,
        tinggi_cm=tinggi,
        usia=usia,
        jenis_kelamin=jk,
        tingkat_aktivitas=aktivitas,
        target_bb_kg=target_bb,
        durasi_minggu=minggu,
        kalori_olahraga_harian=kal_olahraga,
    )

    gabungan = {**hasil_bmi, **hasil_makro}
    _get_state()["macro_target"] = gabungan
    return gabungan


def tool_proyeksi_berat_badan(
    target_bb_kg: float | None = None,
    target_kalori_kkal: float | None = None,
    durasi_minggu: int = 8,
) -> dict:
    """Mensimulasikan perubahan berat badan mingguan dan validasi arah target."""
    _log_status("Mensimulasikan proyeksi berat badan...")
    profil = _ambil_profil_aman()
    berat_awal = _safe_float(profil.get("berat_kg"), 65.0)
    target_bb = _safe_float(target_bb_kg, profil.get("target_bb_kg", 60.0))
    minggu = max(_safe_int(durasi_minggu, profil.get("durasi_minggu", 8)), 1)

    state = _get_state()
    makro = state.get("macro_target")
    if not makro:
        makro = tool_hitung_kalori_dan_makro(target_bb_kg=target_bb, durasi_minggu=minggu)

    tdee = _safe_float(makro.get("tdee_kkal"), 2000.0)
    kalori_harian = _safe_float(target_kalori_kkal, makro.get("target_kalori_kkal", 1800.0))

    hasil = simulasi_proyeksi_bb(
        berat_awal_kg=berat_awal,
        target_bb_kg=target_bb,
        tdee_kkal=tdee,
        target_kalori_kkal=kalori_harian,
        durasi_minggu=minggu,
    )

    state["projection_df"] = pd.DataFrame(hasil["proyeksi"])
    return hasil


def tool_cek_dan_catat_makanan(
    nama_makanan: str,
    porsi: float = 1.0,
    catat_ke_log: bool = True,
) -> dict:
    """Mencari nutrisi makanan lokal Indonesia/NTT dan mencatat ke log harian jika catat_ke_log=True."""
    _log_status(f"Mencari nutrisi '{nama_makanan}' di database lokal...")
    porsi_aman = max(_safe_float(porsi, 1.0), 0.1)
    catat = _safe_bool(catat_ke_log, default=True)
    hasil = cari_makanan_fuzzy(nama_dicari=str(nama_makanan), porsi=porsi_aman)

    if hasil.get("status") == "ditemukan" and catat:
        state = _get_state()
        if "daily_intake_log" not in state or not isinstance(state["daily_intake_log"], list):
            state["daily_intake_log"] = []

        state["daily_intake_log"].append({
            "nama_makanan": hasil["nama_makanan"],
            "porsi": hasil["jumlah_porsi"],
            "porsi_standar": hasil["porsi_standar"],
            "kalori_kkal": hasil["kalori_kkal"],
            "protein_g": hasil["protein_g"],
            "karbo_g": hasil["karbo_g"],
            "lemak_g": hasil["lemak_g"],
        })

    return hasil


def _bangun_todo_sesi(sesi: dict) -> list[dict]:
    sesi_key = f"Minggu {sesi['minggu']} - {sesi['hari']}"
    todo_baru = [
        {
            "id": f"todo_m{sesi['minggu']}_{sesi['hari']}_{idx}_{g.get('id') or idx}",
            "task": f"{g['gerakan']} ({g['set']} set x {g['repetisi']})",
            "done": False,
        }
        for idx, g in enumerate(sesi.get("daftar_gerakan", []))
    ]
    todo_baru.append({
        "id": f"todo_nutrisi_m{sesi['minggu']}_{sesi['hari']}",
        "task": "Penuhi target protein harian & minum 2L air",
        "done": False,
    })
    return todo_baru


def tool_buat_jadwal_dan_todo(
    lokasi: str | None = None,
    level: str | None = None,
    jam_tidur: float | None = None,
    hari_per_minggu: int = 3,
) -> dict:
    """Menyusun jadwal latihan 4 minggu (Home/Gym) dengan penyesuaian tidur < 6 jam dan memperbarui checklist."""
    _log_status("Menyusun jadwal latihan 4 minggu dan checklist harian...")
    profil = _ambil_profil_aman()
    lok = str(lokasi) if lokasi else str(profil.get("lokasi_latihan", "Home"))
    lvl = str(level) if level else str(profil.get("level", "Pemula"))
    tidur = _safe_float(jam_tidur, profil.get("jam_tidur", 7.0))
    hari_aman = max(min(_safe_int(hari_per_minggu, 3), 4), 1)

    hasil = buat_jadwal_latihan_4_minggu(
        lokasi=lok,
        level=lvl,
        jam_tidur=tidur,
        hari_per_minggu=hari_aman,
    )

    if hasil.get("status") == "sukses":
        state = _get_state()
        state["workout_schedule_4w"] = hasil["jadwal"]
        todos_by_session = {
            f"Minggu {s['minggu']} - {s['hari']}": _bangun_todo_sesi(s)
            for s in hasil["jadwal"]
        }
        state["todos_by_session"] = todos_by_session
        state["daily_todos"] = (
            list(todos_by_session.values())[0] if todos_by_session else []
        )

    return hasil


def tool_sesuaikan_jadwal_halangan(
    mode: str,
    minggu: int | None = None,
    hari: str | None = None,
) -> dict:
    """Menyesuaikan jadwal latihan saat pengguna sakit, lelah, atau berhalangan ('geser', 'ringan', atau 'sakit')."""
    _log_status(f"Menyesuaikan jadwal latihan (mode: {mode})...")
    state = _get_state()
    jadwal = state.get("workout_schedule_4w")
    if not jadwal:
        return {
            "status": "belum_ada_jadwal",
            "pesan": "Belum ada jadwal latihan aktif. Susun jadwal 4 minggu terlebih dahulu.",
        }

    idx_target = None
    hari_norm = str(hari).strip().lower() if hari else None
    for idx, sesi in enumerate(jadwal):
        cocok_minggu = minggu is None or int(sesi.get("minggu", 0)) == int(minggu)
        cocok_hari = hari_norm is None or hari_norm in str(sesi.get("hari", "")).lower()
        if (minggu is not None or hari_norm is not None) and cocok_minggu and cocok_hari:
            idx_target = idx
            break

    if idx_target is None and minggu is None and hari_norm is None:
        for idx, sesi in enumerate(jadwal):
            if sesi.get("status") not in ("digeser", "istirahat_sakit"):
                idx_target = idx
                break

    if idx_target is None:
        idx_target = 0

    try:
        jadwal_baru, pesan = sesuaikan_jadwal_halangan(jadwal, idx_target, mode)
    except ValueError as exc:
        return {"status": "error", "pesan": str(exc)}

    state["workout_schedule_4w"] = jadwal_baru
    sesi_target = jadwal_baru[idx_target]
    sesi_key = f"Minggu {sesi_target['minggu']} - {sesi_target['hari']}"

    if str(mode).strip().lower() == "ringan" and isinstance(state.get("todos_by_session"), dict):
        state["todos_by_session"][sesi_key] = _bangun_todo_sesi(sesi_target)
        if idx_target == 0:
            state["daily_todos"] = state["todos_by_session"][sesi_key]

    return {
        "status": "sukses",
        "mode": str(mode).strip().lower(),
        "sesi": sesi_key,
        "pesan": pesan,
    }


FITPULSE_TOOLS = [
    tool_hitung_kalori_dan_makro,
    tool_proyeksi_berat_badan,
    tool_cek_dan_catat_makanan,
    tool_buat_jadwal_dan_todo,
    tool_sesuaikan_jadwal_halangan,
]

TOOL_MAP = {fn.__name__: fn for fn in FITPULSE_TOOLS}

# Skema JSON bersama untuk pemanggilan tool pada OpenAI, DeepSeek, dan Claude.
TOOL_JSON_SCHEMAS = [
    {
        "name": "tool_hitung_kalori_dan_makro",
        "description": "Menghitung BMI, BMR, TDEE, kebutuhan kalori harian, dan makronutrisi, lalu menyimpan ke macro_target.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_bb_kg": {"type": "number", "description": "Target berat badan dalam kg (opsional)."},
                "durasi_minggu": {"type": "integer", "description": "Durasi target dalam minggu (opsional)."},
                "tingkat_aktivitas": {"type": "string", "description": "sedentary, ringan, sedang, atau berat."},
                "kalori_olahraga_harian": {"type": "number", "description": "Rata-rata kalori olahraga per hari."},
            },
        },
    },
    {
        "name": "tool_proyeksi_berat_badan",
        "description": "Mensimulasikan perubahan berat badan mingguan dan validasi arah target.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_bb_kg": {"type": "number", "description": "Target berat badan dalam kg."},
                "target_kalori_kkal": {"type": "number", "description": "Target asupan kalori harian."},
                "durasi_minggu": {"type": "integer", "description": "Durasi simulasi dalam minggu."},
            },
        },
    },
    {
        "name": "tool_cek_dan_catat_makanan",
        "description": "Mencari nutrisi makanan lokal Indonesia/NTT dan mencatat ke log harian jika pengguna sudah makan.",
        "parameters": {
            "type": "object",
            "properties": {
                "nama_makanan": {"type": "string", "description": "Nama makanan atau minuman lokal."},
                "porsi": {"type": "number", "description": "Jumlah porsi, default 1.0."},
                "catat_ke_log": {"type": "boolean", "description": "True jika mencatat makan, False jika hanya bertanya gizi."},
            },
            "required": ["nama_makanan"],
        },
    },
    {
        "name": "tool_buat_jadwal_dan_todo",
        "description": "Menyusun jadwal latihan 4 minggu (Home/Gym) dengan penyesuaian tidur < 6 jam serta checklist harian.",
        "parameters": {
            "type": "object",
            "properties": {
                "lokasi": {"type": "string", "description": "Home atau Gym."},
                "level": {"type": "string", "description": "Pemula atau Menengah."},
                "jam_tidur": {"type": "number", "description": "Durasi tidur harian dalam jam."},
                "hari_per_minggu": {"type": "integer", "description": "Jumlah hari latihan per minggu (1-4)."},
            },
        },
    },
    {
        "name": "tool_sesuaikan_jadwal_halangan",
        "description": "Menyesuaikan sesi jadwal latihan aktif saat pengguna sakit, kurang fit, atau sibuk/berhalangan.",
        "parameters": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "description": "Pilih 'geser' (sibuk/skip ke hari susulan), 'ringan' (kurang fit, kurangi set), atau 'sakit' (istirahat total).",
                },
                "minggu": {"type": "integer", "description": "Nomor minggu sesi yang disesuaikan (opsional)."},
                "hari": {"type": "string", "description": "Nama hari sesi yang disesuaikan, misal Senin (opsional)."},
            },
            "required": ["mode"],
        },
    },
]
