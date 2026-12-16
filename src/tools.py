import copy
import math

from src.engine import (
    HARI_URUT,
    INTENSITAS_MET_MAP,
    MAX_DURASI_MINGGU,
    PESAN_BATAS_DURASI,
    buat_jadwal_latihan_4_minggu,
    cari_makanan_fuzzy,
    hitung_bmi,
    hitung_bmr_tdee_makro,
    hitung_kalori_olahraga,
    sesi_gerakan_selesai,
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
        "nama_lengkap": "",
        "berat_kg": 65.0,
        "tinggi_cm": 168.0,
        "usia": 25,
        "jenis_kelamin": "Pria",
        "tingkat_aktivitas": "sedang",
        "tujuan_bb": "turun",
        "target_bb_kg": 60.0,
        "fokus_otot": ["Seluruh Tubuh"],
        "level": "Pemula",
        "frekuensi_mingguan": 3,
        "durasi_sesi_menit": 45,
        "hari_luang": ["Sen", "Rab", "Jum"],
        "intensitas": "Sedang",
        "estimasi_minggu": None,
    }
    state = _get_state()
    raw = state.get("user_profile")
    if isinstance(raw, dict):
        profil = default_profil.copy()
        for k, v in raw.items():
            if v is not None and v != [] and v != "":
                profil[k] = v
        return profil
    return default_profil


def _stage_pending_action(action_type: str, label: str, detail: str, payload: dict) -> None:
    state = _get_state()
    pending = state.get("pending_ai_action")
    if not isinstance(pending, dict) or not isinstance(pending.get("actions"), list):
        pending = {"actions": []}
    pending["actions"].append({
        "type": action_type,
        "label": label,
        "detail": detail,
        "payload": payload,
    })
    state["pending_ai_action"] = pending


def _bangun_todo_sesi(sesi: dict) -> list[dict]:
    if sesi.get("status") == "berhalangan":
        return []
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


def tool_hitung_kalori_dan_makro(
    target_bb_kg: float | None = None,
    durasi_minggu: int | None = None,
    tingkat_aktivitas: str | None = None,
    kalori_olahraga_harian: float = 0.0,
) -> dict:
    """Menghitung BMI, BMR, TDEE, kebutuhan kalori harian, dan pembagian makronutrisi (konfirmasi sebelum simpan)."""
    _log_status("Menghitung kebutuhan kalori dan makronutrisi...")
    profil = _ambil_profil_aman()
    berat = _safe_float(profil.get("berat_kg"), 65.0)
    tinggi = _safe_float(profil.get("tinggi_cm"), 168.0)
    usia = _safe_int(profil.get("usia"), 25)
    jk = str(profil.get("jenis_kelamin", "Pria"))
    aktivitas = str(tingkat_aktivitas) if tingkat_aktivitas else str(profil.get("tingkat_aktivitas", "sedang"))
    target_bb = _safe_float(target_bb_kg, profil.get("target_bb_kg", berat))
    bmi_target_res = hitung_bmi(berat_kg=target_bb, tinggi_cm=tinggi)
    if bmi_target_res["bmi"] < 18.5:
        bb_min_aman = math.ceil(18.5 * ((tinggi / 100.0) ** 2) * 10.0) / 10.0
        return {
            "status": "ditolak",
            "bmi_target": bmi_target_res["bmi"],
            "berat_minimal_sehat_kg": bb_min_aman,
            "pesan": (
                f"Target berat badan {target_bb:.1f} kg menghasilkan BMI {bmi_target_res['bmi']:.1f} "
                f"(< 18,5 / underweight). Batas target minimal yang sehat untuk tinggi {tinggi:.0f} cm "
                f"adalah {bb_min_aman:.1f} kg (BMI >= 18,5)."
            ),
        }

    minggu = max(_safe_int(durasi_minggu, profil.get("estimasi_minggu") or 8), 1)
    kal_olahraga = max(_safe_float(kalori_olahraga_harian, 0.0), 0.0)
    if kal_olahraga == 0.0:
        met = INTENSITAS_MET_MAP.get(str(profil.get("intensitas", "Sedang")).title(), 5.5)
        durasi_s = _safe_int(profil.get("durasi_sesi_menit"), 45)
        frek = _safe_int(profil.get("frekuensi_mingguan"), 3)
        kal_olahraga = (hitung_kalori_olahraga(met, berat, durasi_s, net=True) * frek) / 7.0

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
        tujuan_bb=str(profil.get("tujuan_bb", "turun")),
        level=str(profil.get("level", "Pemula")),
    )

    gabungan = {**hasil_bmi, **hasil_makro}
    state = _get_state()
    makro_saat_ini = state.get("macro_target") or {}
    if (
        not makro_saat_ini
        or makro_saat_ini.get("target_kalori_kkal") != gabungan["target_kalori_kkal"]
        or makro_saat_ini.get("protein_g") != gabungan["protein_g"]
    ):
        _stage_pending_action(
            action_type="update_macro",
            label="Perbarui Target Kalori & Makro",
            detail=(
                f"Target {gabungan['target_kalori_kkal']} kkal/hari "
                f"(P {gabungan['protein_g']}g | K {gabungan['karbo_g']}g | L {gabungan['lemak_g']}g)"
            ),
            payload={"macro_target": gabungan},
        )
        return {
            **gabungan,
            "status_penyimpanan": "menunggu_konfirmasi",
            "pesan_konfirmasi": "Perubahan target kalori/makro menunggu konfirmasi tombol pengguna.",
        }
    return {**gabungan, "status_penyimpanan": "tidak_berubah"}


def tool_proyeksi_berat_badan(
    target_bb_kg: float | None = None,
    target_kalori_kkal: float | None = None,
    durasi_minggu: int = 8,
) -> dict:
    """Mensimulasikan perubahan berat badan mingguan dan validasi arah target (read-only)."""
    _log_status("Mensimulasikan proyeksi berat badan...")
    profil = _ambil_profil_aman()
    berat_awal = _safe_float(profil.get("berat_kg"), 65.0)
    target_bb = _safe_float(target_bb_kg, profil.get("target_bb_kg", berat_awal))
    minggu = max(_safe_int(durasi_minggu, profil.get("estimasi_minggu") or 8), 1)

    state = _get_state()
    makro = state.get("macro_target") or {}
    tdee = _safe_float(makro.get("tdee_kkal"), 2000.0)
    kalori_harian = _safe_float(target_kalori_kkal, makro.get("target_kalori_kkal", 1800.0))

    return simulasi_proyeksi_bb(
        berat_awal_kg=berat_awal,
        target_bb_kg=target_bb,
        tdee_kkal=tdee,
        target_kalori_kkal=kalori_harian,
        durasi_minggu=minggu,
    )


def tool_cek_dan_catat_makanan(
    nama_makanan: str,
    porsi: float = 1.0,
    catat_ke_log: bool = True,
) -> dict:
    """Mencari nutrisi makanan lokal Indonesia dan menyiapkan konfirmasi pencatatan log harian jika catat_ke_log=True."""
    _log_status(f"Mencari nutrisi '{nama_makanan}' di database lokal...")
    porsi_aman = max(_safe_float(porsi, 1.0), 0.1)
    catat = _safe_bool(catat_ke_log, default=True)
    extra_foods = _get_state().get("custom_foods") or []
    hasil = cari_makanan_fuzzy(nama_dicari=str(nama_makanan), porsi=porsi_aman, extra_foods=extra_foods)

    if hasil.get("status") == "ditemukan" and catat:
        item_payload = {
            "nama_makanan": hasil["nama_makanan"],
            "porsi": hasil["jumlah_porsi"],
            "porsi_standar": hasil["porsi_standar"],
            "kalori_kkal": hasil["kalori_kkal"],
            "protein_g": hasil["protein_g"],
            "karbo_g": hasil["karbo_g"],
            "lemak_g": hasil["lemak_g"],
        }
        _stage_pending_action(
            action_type="log_food",
            label=f"Catat Makan: {hasil['nama_makanan']}",
            detail=(
                f"{hasil['jumlah_porsi']}x {hasil['porsi_standar']} — "
                f"{hasil['kalori_kkal']} kkal, {hasil['protein_g']} g protein"
            ),
            payload={"food_item": item_payload},
        )
        return {
            **hasil,
            "status_pencatatan": "menunggu_konfirmasi",
            "pesan_konfirmasi": "Catatan makan siap ditambahkan setelah pengguna menekan tombol konfirmasi.",
        }

    return hasil


def tool_buat_jadwal_dan_todo(
    level: str | None = None,
    fokus_otot: list[str] | None = None,
    hari_luang: list[str] | None = None,
    frekuensi_mingguan: int | None = None,
    durasi_sesi_menit: int | None = None,
    intensitas: str | None = None,
    durasi_minggu: float | None = None,
) -> dict:
    """Menyusun usulan jadwal latihan penuh (maksimal 52 minggu) sesuai profil & fokus otot (menunggu konfirmasi)."""
    _log_status("Menyusun usulan jadwal latihan...")
    profil = _ambil_profil_aman()
    lvl = str(level) if level else str(profil.get("level", "Pemula"))
    akt = str(profil.get("tingkat_aktivitas", "sedang"))
    fokus = fokus_otot if fokus_otot else profil.get("fokus_otot", ["Seluruh Tubuh"])
    hari_l = hari_luang if hari_luang else profil.get("hari_luang", ["Sen", "Rab", "Jum"])
    frek = max(1, min(7, _safe_int(frekuensi_mingguan, len(hari_l) if hari_l else profil.get("frekuensi_mingguan", 3))))
    durasi = max(20, min(120, _safe_int(durasi_sesi_menit, profil.get("durasi_sesi_menit", 45))))
    inten = str(intensitas) if intensitas else str(profil.get("intensitas", "Sedang"))
    est_target = _safe_float(durasi_minggu, 4.0) if durasi_minggu is not None else profil.get("estimasi_minggu")

    hasil = buat_jadwal_latihan_4_minggu(
        level=lvl,
        tingkat_aktivitas=akt,
        fokus_otot=fokus,
        hari_luang=hari_l,
        frekuensi_mingguan=frek,
        durasi_sesi_menit=durasi,
        intensitas=inten,
        estimasi_minggu=est_target,
    )

    if hasil.get("status") == "melebihi_batas":
        _stage_pending_action(
            action_type="set_schedule",
            label="Terapkan Jadwal Latihan Baru",
            detail=f"Usulan durasi {est_target} minggu melebihi batas maksimal {MAX_DURASI_MINGGU} minggu (1 tahun).",
            payload={"blocked": True, "reason": PESAN_BATAS_DURASI, "durasi_minggu": est_target},
        )
        return {
            "status": "melebihi_batas",
            "pesan": PESAN_BATAS_DURASI,
            "pesan_konfirmasi": "Rencana ini melebihi batas 52 minggu dan akan ditolak dengan notifikasi jika pengguna mencoba menerapkannya.",
        }

    if hasil.get("status") == "sukses":
        jadwal_baru = hasil["jadwal"]
        _stage_pending_action(
            action_type="set_schedule",
            label=f"Terapkan Jadwal Latihan ({hasil.get('durasi_label', 'Baru')})",
            detail=hasil.get("catatan_program", f"{len(jadwal_baru)} sesi tersusun."),
            payload={"jadwal": jadwal_baru},
        )
        minggu_1 = [
            f"{s['hari']}: {', '.join(g['gerakan'] for g in s['daftar_gerakan'])}"
            for s in jadwal_baru
            if s.get("minggu") == 1
        ]
        return {
            "status": "menunggu_konfirmasi",
            "jumlah_sesi": len(jadwal_baru),
            "durasi_label": hasil.get("durasi_label", ""),
            "catatan_program": hasil.get("catatan_program", ""),
            "ringkasan_minggu_1": minggu_1,
            "pesan_konfirmasi": "Usulan jadwal latihan siap diterapkan setelah pengguna menekan tombol konfirmasi.",
        }

    return hasil


def tool_sesuaikan_jadwal_halangan(
    mode: str,
    minggu: int | None = None,
    hari: str | None = None,
) -> dict:
    """Menyiapkan usulan penyesuaian sesi latihan ('berhalangan' atau 'ringan') menunggu konfirmasi pengguna."""
    _log_status(f"Menyiapkan penyesuaian sesi latihan (mode: {mode})...")
    state = _get_state()
    jadwal = state.get("workout_schedule_4w")
    if not jadwal:
        return {
            "status": "belum_ada_jadwal",
            "pesan": "Belum ada jadwal latihan aktif. Susun jadwal terlebih dahulu.",
        }

    raw_mode = str(mode or "").strip().lower()
    if raw_mode in ("ringan", "kurang_fit", "kurang fit", "lelah", "pemulihan_ringan"):
        mode_norm = "ringan"
    elif raw_mode in ("berhalangan", "skip", "sibuk", "sakit", "geser", "libur"):
        mode_norm = "berhalangan"
    else:
        return {"status": "error", "pesan": "Mode harus 'berhalangan' atau 'ringan'."}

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
            if sesi.get("status") not in ("berhalangan", "pemulihan_ringan"):
                idx_target = idx
                break

    if idx_target is None:
        idx_target = 0

    sesi_asal = jadwal[idx_target]
    sesi_key = f"Minggu {sesi_asal['minggu']} - {sesi_asal['hari']}"
    todos_target = (state.get("todos_by_session") or {}).get(sesi_key, [])
    if sesi_gerakan_selesai(todos_target):
        return {
            "status": "ditolak",
            "sesi": sesi_key,
            "pesan": f"Sesi {sesi_key} sudah selesai seluruh gerakannya sehingga status tidak dapat diubah.",
        }

    try:
        jadwal_baru, pesan = sesuaikan_jadwal_halangan(jadwal, idx_target, mode_norm)
    except ValueError as exc:
        return {"status": "error", "pesan": str(exc)}

    _stage_pending_action(
        action_type="adjust_session",
        label=f"Ubah Status Sesi ({sesi_key})",
        detail=pesan,
        payload={
            "idx_target": idx_target,
            "mode": mode_norm,
            "sesi_key": sesi_key,
            "jadwal_baru": jadwal_baru,
            "pesan": pesan,
        },
    )

    return {
        "status": "menunggu_konfirmasi",
        "mode": mode_norm,
        "sesi": sesi_key,
        "pesan": pesan,
        "pesan_konfirmasi": "Perubahan status sesi menunggu konfirmasi tombol pengguna.",
    }


def terapkan_pending_ai_action() -> tuple[bool, list[str]]:
    """Menerapkan seluruh usulan aksi AI yang tertunda ke st.session_state secara deterministik."""
    state = _get_state()
    pending = state.get("pending_ai_action")
    if not isinstance(pending, dict) or not pending.get("actions"):
        return False, []

    applied_any = False
    ringkasan_hasil: list[str] = []
    for act in pending["actions"]:
        atype = act.get("type")
        payload = act.get("payload") or {}

        if atype == "update_macro":
            makro = payload.get("macro_target")
            if isinstance(makro, dict):
                state["macro_target"] = makro
                ringkasan_hasil.append(f"Target harian diperbarui ({makro.get('target_kalori_kkal')} kkal).")
                applied_any = True

        elif atype == "log_food":
            item = payload.get("food_item")
            if isinstance(item, dict):
                if not isinstance(state.get("daily_intake_log"), list):
                    state["daily_intake_log"] = []
                state["daily_intake_log"].append(item)
                ringkasan_hasil.append(f"{item.get('nama_makanan', 'Makanan')} dicatat ke log hari ini.")
                applied_any = True

        elif atype == "set_schedule":
            jadwal_baru = payload.get("jadwal")
            max_minggu = max((int(s.get("minggu", 0)) for s in jadwal_baru), default=0) if isinstance(jadwal_baru, list) else 0
            if bool(payload.get("blocked")) or not isinstance(jadwal_baru, list) or max_minggu > MAX_DURASI_MINGGU:
                state["schedule_limit_dialog_msg"] = str(payload.get("reason") or PESAN_BATAS_DURASI)
                ringkasan_hasil.append("Rencana jadwal ditolak karena melebihi batas 52 minggu.")
            else:
                state["workout_schedule_4w"] = copy.deepcopy(jadwal_baru)
                todos_by_session = {
                    f"Minggu {s['minggu']} - {s['hari']}": _bangun_todo_sesi(s)
                    for s in jadwal_baru
                }
                state["todos_by_session"] = todos_by_session
                state["daily_todos"] = list(todos_by_session.values())[0] if todos_by_session else []
                state["session_status_snapshots"] = {}
                ringkasan_hasil.append(f"Jadwal latihan diterapkan ({len(jadwal_baru)} sesi).")
                applied_any = True

        elif atype == "adjust_session":
            jadwal_baru = payload.get("jadwal_baru")
            idx_target = int(payload.get("idx_target", 0))
            sesi_key = str(payload.get("sesi_key", ""))
            todos_now = (state.get("todos_by_session") or {}).get(sesi_key, [])
            if sesi_gerakan_selesai(todos_now):
                ringkasan_hasil.append(f"Perubahan {sesi_key} ditolak karena seluruh gerakan sudah selesai.")
            elif isinstance(jadwal_baru, list) and 0 <= idx_target < len(jadwal_baru):
                jadwal_lama = state.get("workout_schedule_4w") or []
                snapshots = state.setdefault("session_status_snapshots", {})
                if sesi_key and sesi_key not in snapshots and 0 <= idx_target < len(jadwal_lama):
                    todos_lama = copy.deepcopy((state.get("todos_by_session") or {}).get(sesi_key, []))
                    snapshots[sesi_key] = {
                        "sesi": copy.deepcopy(jadwal_lama[idx_target]),
                        "todos": todos_lama,
                    }
                state["workout_schedule_4w"] = copy.deepcopy(jadwal_baru)
                if not isinstance(state.get("todos_by_session"), dict):
                    state["todos_by_session"] = {}
                state["todos_by_session"][sesi_key] = _bangun_todo_sesi(jadwal_baru[idx_target])
                if idx_target == 0:
                    state["daily_todos"] = state["todos_by_session"][sesi_key]
                ringkasan_hasil.append(str(payload.get("pesan") or f"Status sesi {sesi_key} diperbarui."))
                applied_any = True

    state["pending_ai_action"] = None
    return applied_any, ringkasan_hasil


def batalkan_pending_ai_action() -> None:
    """Membatalkan seluruh usulan aksi AI yang tertunda tanpa mengubah data."""
    _get_state()["pending_ai_action"] = None


FITPULSE_TOOLS = [
    tool_hitung_kalori_dan_makro,
    tool_proyeksi_berat_badan,
    tool_cek_dan_catat_makanan,
    tool_buat_jadwal_dan_todo,
    tool_sesuaikan_jadwal_halangan,
]

TOOL_MAP = {fn.__name__: fn for fn in FITPULSE_TOOLS}

# Skema JSON bersama untuk pemanggilan tool pada OpenAI dan Claude.
TOOL_JSON_SCHEMAS = [
    {
        "name": "tool_hitung_kalori_dan_makro",
        "description": "Menghitung BMI, BMR, TDEE, kebutuhan kalori harian, dan makronutrisi (hasil perubahan menunggu konfirmasi tombol).",
        "parameters": {
            "type": "object",
            "properties": {
                "target_bb_kg": {"type": "number", "description": "Target berat badan dalam kg (opsional)."},
                "durasi_minggu": {"type": "integer", "description": "Durasi target dalam minggu (opsional)."},
                "tingkat_aktivitas": {"type": "string", "description": "sedenter, ringan, sedang, atau berat."},
                "kalori_olahraga_harian": {"type": "number", "description": "Rata-rata kalori olahraga per hari."},
            },
        },
    },
    {
        "name": "tool_proyeksi_berat_badan",
        "description": "Mensimulasikan perubahan berat badan mingguan dan validasi arah target (read-only).",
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
        "description": "Mencari nutrisi makanan lokal Indonesia; jika catat_ke_log=True, menyiapkan usulan pencatatan untuk dikonfirmasi pengguna.",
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
        "description": "Menyusun usulan jadwal latihan penuh (maksimal 52 minggu / 1 tahun) sesuai hari luang, pengalaman, aktivitas harian, dan fokus otot.",
        "parameters": {
            "type": "object",
            "properties": {
                "level": {"type": "string", "description": "Pemula, Menengah, atau Lanjutan."},
                "fokus_otot": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Maksimal 2 fokus otot, misal ['Seluruh Tubuh'] atau ['Otot Dada & Lengan', 'Otot Perut'].",
                },
                "hari_luang": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": f"Daftar kode hari dari {HARI_URUT}.",
                },
                "frekuensi_mingguan": {"type": "integer", "description": "Jumlah hari latihan per minggu (1-7)."},
                "durasi_sesi_menit": {"type": "integer", "description": "Waktu per sesi dalam menit (20-120)."},
                "intensitas": {"type": "string", "description": "Ringan, Sedang, atau Berat."},
                "durasi_minggu": {
                    "type": "number",
                    "description": "Durasi program dalam minggu (opsional; default mengikuti estimasi profil, maksimal 52 minggu).",
                },
            },
        },
    },
    {
        "name": "tool_sesuaikan_jadwal_halangan",
        "description": "Menyiapkan usulan penyesuaian sesi jadwal latihan aktif saat pengguna berhalangan atau kurang fit (menunggu konfirmasi).",
        "parameters": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "description": "Pilih 'berhalangan' (kunci/kosongkan checklist sesi hari itu) atau 'ringan' (kurang fit, kurangi -1 set).",
                },
                "minggu": {"type": "integer", "description": "Nomor minggu sesi yang disesuaikan (opsional)."},
                "hari": {"type": "string", "description": "Nama hari sesi yang disesuaikan, misal Senin (opsional)."},
            },
            "required": ["mode"],
        },
    },
]
