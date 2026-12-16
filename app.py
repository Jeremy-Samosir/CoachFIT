import base64
import copy
from datetime import date
import html
import math
import os
import pandas as pd
import streamlit as st

from src.agent import (
    PROVIDER_LABELS,
    ambil_daftar_model,
    jalankan_agen_fitpulse,
    validasi_format_api_key,
)
from src.charts import (
    buat_grafik_donat_makro,
    buat_grafik_eksplorasi_makanan,
    buat_grafik_progres_berat,
    buat_grafik_proyeksi_bb,
)
from src.engine import (
    BASE_DIR,
    FOKUS_OTOT_OPTIONS,
    HARI_URUT,
    INTENSITAS_MET_MAP,
    MAX_DURASI_MINGGU,
    PESAN_BATAS_DURASI,
    TUJUAN_BB_LABELS,
    batas_kalori_minimum,
    buat_evaluasi_harian_analitis,
    buat_jadwal_latihan_4_minggu,
    ekspor_progres_json,
    format_tanggal_id,
    hitung_bmi,
    hitung_bmr_tdee_makro,
    hitung_durasi_jadwal,
    hitung_evaluasi_total,
    hitung_kalori_olahraga,
    hitung_nutrisi_per_ukuran,
    hitung_pembagian_makro,
    hitung_rencana_profil,
    hitung_tanggal_sesi,
    load_makanan_df,
    load_olahraga_list,
    parse_ukuran_porsi,
    rekomendasikan_gerakan_sesi,
    sesi_gerakan_selesai,
    sesuaikan_jadwal_halangan,
    simulasi_proyeksi_bb,
    validasi_impor_progres,
    validasi_profil_input,
)
from src.tools import (
    batalkan_pending_ai_action,
    terapkan_pending_ai_action,
)

LOGO_PATH = os.path.join(BASE_DIR, "assets", "logo_fit_mark.png")

st.set_page_config(
    page_title="Coach FIT | Flobamora Intelligent Trainer",
    page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else None,
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    :root {
        --fit-bg: #F8FAFC;
        --fit-surface: #FFFFFF;
        --fit-navy: #002258;
        --fit-ink-muted: #475569;
        --fit-ink-on-dark-muted: #CBD5E1;
        --fit-blue: #0F57A9;
        --fit-cyan-dark: #006B68;
        --fit-cyan-bright: #2DE0D3;
        --fit-border: #E2E8F0;
        --fit-radius: 12px;
        --fit-radius-sm: 10px;
        --fit-title-size: clamp(1.02rem, 0.95rem + 0.55vw, 1.25rem);
        --fit-sub-size: clamp(0.72rem, 0.69rem + 0.18vw, 0.82rem);
        --fit-kpi-size: clamp(0.9rem, 0.84rem + 0.35vw, 1.05rem);
        --fit-space-x: 1rem;
    }
    section[data-testid="stSidebar"] {
        background-color: var(--fit-surface);
        border-right: 1px solid var(--fit-border);
    }
    section[data-testid="stSidebar"] .block-container,
    [data-testid="stSidebarUserContent"] {
        padding-top: 1.25rem;
    }
    .fit-sidebar-brand {
        font-size: 1.08rem;
        font-weight: 700;
        color: var(--fit-navy);
        margin: 0 0 0.5rem 0;
        line-height: 1.2;
    }
    .fit-sidebar-section {
        font-size: 0.78rem;
        font-weight: 600;
        color: var(--fit-ink-muted);
        margin: 0.55rem 0 0.15rem 0.85rem;
    }
    .st-key-sb_nav_menu [data-testid="stVerticalBlock"] {
        gap: 0.2rem !important;
    }
    .st-key-sb_nav_menu .stButton > button {
        justify-content: flex-start !important;
        padding: 0.45rem 0.85rem !important;
        border: none !important;
        border-radius: 999px !important;
        box-shadow: none !important;
        background: transparent !important;
        color: var(--fit-navy) !important;
        font-weight: 500 !important;
        gap: 0.65rem !important;
        transition: background-color 0.15s ease;
    }
    .st-key-sb_nav_menu .stButton > button > div {
        justify-content: flex-start !important;
        gap: 0.65rem !important;
        width: 100%;
    }
    .st-key-sb_nav_menu .stButton > button [data-testid="stMarkdownContainer"] p {
        margin: 0;
        text-align: left;
    }
    .st-key-sb_nav_menu .stButton > button:hover {
        background: rgba(15, 87, 169, 0.07) !important;
        color: var(--fit-navy) !important;
    }
    /* Highlight tipis bergradasi dari biru merek agar status aktif jelas tanpa seberat tombol CTA solid */
    .st-key-sb_nav_menu .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, rgba(15, 87, 169, 0.16) 0%, rgba(15, 87, 169, 0.06) 100%) !important;
        color: var(--fit-navy) !important;
        font-weight: 600 !important;
    }
    .st-key-sb_nav_menu .stButton > button[kind="primary"]:hover {
        background: linear-gradient(90deg, rgba(15, 87, 169, 0.22) 0%, rgba(15, 87, 169, 0.10) 100%) !important;
    }
    .st-key-sb_nav_menu .stButton > button [data-testid="stIconMaterial"] {
        color: var(--fit-ink-muted);
    }
    .st-key-sb_nav_menu .stButton > button[kind="primary"] [data-testid="stIconMaterial"] {
        color: var(--fit-blue);
    }
    .stApp {
        background-color: var(--fit-bg);
        color: var(--fit-navy);
    }
    .block-container {
        padding-top: 4.25rem;
        padding-bottom: 2.5rem;
        padding-left: var(--fit-space-x);
        padding-right: var(--fit-space-x);
    }
    .fit-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        margin-bottom: 0.65rem;
    }
    .fit-brand-lockup {
        display: flex;
        align-items: center;
        gap: 0.7rem;
        min-width: 0;
    }
    .fit-brand-logo {
        width: 67px;
        height: 34px;
        object-fit: contain;
        flex-shrink: 0;
        display: block;
    }
    h1.fit-brand-title,
    .fit-brand-title {
        font-size: var(--fit-title-size) !important;
        font-weight: 700 !important;
        color: var(--fit-navy) !important;
        line-height: 1.15 !important;
        margin: 0 !important;
        padding: 0 !important;
        letter-spacing: normal !important;
    }
    .fit-brand-sub {
        font-size: var(--fit-sub-size);
        color: var(--fit-ink-muted);
        margin: 0.12rem 0 0 0;
        line-height: 1.25;
    }
    .fit-hero-welcome {
        text-align: center;
        padding: 2.25rem 1rem 1.25rem 1rem;
        max-width: 580px;
        margin: 0 auto;
    }
    .fit-hero-welcome-logo {
        width: 82px;
        height: 42px;
        object-fit: contain;
        margin: 0 auto 0.75rem auto;
        display: block;
    }
    .fit-hero-welcome-title {
        font-size: clamp(1.35rem, 1.15rem + 0.95vw, 1.85rem);
        font-weight: 700;
        color: var(--fit-navy);
        margin: 0 0 0.5rem 0;
        line-height: 1.22;
    }
    .fit-hero-welcome-sub {
        font-size: 0.94rem;
        color: var(--fit-ink-muted);
        margin: 0 auto;
        line-height: 1.48;
    }
    .fit-hero-card {
        background-color: var(--fit-navy);
        color: var(--fit-surface);
        border-radius: var(--fit-radius);
        padding: 1rem;
        margin: 0.75rem 0;
        box-shadow: 0 2px 10px rgba(0, 34, 88, 0.14);
    }
    .fit-hero-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.85rem 1rem;
    }
    .fit-cell {
        min-width: 0;
        overflow-wrap: break-word;
    }
    .fit-cell-label {
        font-size: 0.75rem;
        color: var(--fit-ink-on-dark-muted);
        margin: 0 0 0.15rem 0;
        line-height: 1.25;
    }
    .fit-cell-val {
        font-size: var(--fit-kpi-size);
        font-weight: 700;
        color: var(--fit-surface);
        margin: 0;
        line-height: 1.25;
    }
    .fit-cell-val-accent {
        font-size: var(--fit-kpi-size);
        font-weight: 700;
        color: var(--fit-cyan-bright);
        margin: 0;
        line-height: 1.25;
    }
    .fit-cell-sub {
        font-size: 0.74rem;
        color: var(--fit-ink-on-dark-muted);
        margin: 0.15rem 0 0 0;
        line-height: 1.25;
    }
    .fit-kpi-grid {
        display: grid;
        gap: 0.65rem;
        margin: 0.35rem 0 0.75rem 0;
    }
    .fit-kpi-grid--2 {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .fit-kpi-grid--3 {
        grid-template-columns: repeat(3, minmax(0, 1fr));
    }
    .fit-kpi-grid--4 {
        grid-template-columns: repeat(4, minmax(0, 1fr));
    }
    .fit-kpi-card {
        background-color: var(--fit-bg);
        border: 1px solid var(--fit-border);
        border-radius: var(--fit-radius-sm);
        padding: 0.7rem 0.85rem;
        min-width: 0;
        overflow-wrap: break-word;
    }
    .fit-kpi-label {
        font-size: 0.76rem;
        color: var(--fit-ink-muted);
        margin: 0 0 0.2rem 0;
        line-height: 1.25;
    }
    .fit-kpi-val {
        font-size: var(--fit-kpi-size);
        font-weight: 700;
        color: var(--fit-navy);
        margin: 0;
        line-height: 1.25;
    }
    .fit-kpi-sub {
        font-size: 0.74rem;
        color: var(--fit-ink-muted);
        margin: 0.18rem 0 0 0;
        line-height: 1.25;
    }
    .fit-badge-red {
        display: inline-block;
        background-color: #FEE2E2;
        color: #B91C1C;
        border: 1px solid #FCA5A5;
        border-radius: 6px;
        padding: 0.12rem 0.45rem;
        font-size: 0.75rem;
        font-weight: 700;
        vertical-align: middle;
        margin-left: 0.35rem;
    }
    .fit-badge-amber {
        display: inline-block;
        background-color: #FEF3C7;
        color: #92400E;
        border: 1px solid #FCD34D;
        border-radius: 6px;
        padding: 0.12rem 0.45rem;
        font-size: 0.75rem;
        font-weight: 700;
        vertical-align: middle;
        margin-left: 0.35rem;
    }
    .fit-wizard-step {
        display: inline-block;
        background-color: #E0F2FE;
        color: #002258;
        border-radius: 999px;
        padding: 0.22rem 0.75rem;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 0.35rem;
    }
    .st-key-quick_prompts .stButton > button {
        min-height: 44px;
        padding: 0.45rem 0.85rem;
        font-size: 0.86rem;
        border-radius: var(--fit-radius-sm);
        line-height: 1.25;
    }
    .stButton > button,
    .stDownloadButton > button,
    .stLinkButton > a,
    [data-testid="stPopover"] > button,
    div[data-testid="stButtonGroup"] button {
        min-height: 44px;
    }
    button,
    [role="button"],
    select,
    summary,
    a[href],
    input[type="checkbox"],
    input[type="radio"] {
        cursor: pointer;
    }
    button:disabled,
    [aria-disabled="true"] {
        cursor: not-allowed !important;
    }
    button:focus-visible,
    [role="button"]:focus-visible,
    input:focus-visible,
    select:focus-visible,
    textarea:focus-visible,
    a:focus-visible {
        outline: 2px solid var(--fit-blue);
        outline-offset: 2px;
    }
    @media (max-width: 900px) {
        .block-container {
            padding-top: 3.25rem;
            padding-bottom: 2.5rem;
            padding-left: 0.9rem;
            padding-right: 0.9rem;
        }
        .fit-hero-card {
            padding: 0.85rem 0.95rem;
        }
        .fit-hero-grid {
            gap: 0.7rem 0.85rem;
        }
        .fit-kpi-grid--4 {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    @media (max-width: 640px) {
        [data-testid="stHeader"] {
            background-color: var(--fit-bg) !important;
        }
        .block-container {
            padding-top: 3.25rem;
            padding-bottom: calc(6.5rem + env(safe-area-inset-bottom));
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }
        .fit-topbar {
            margin-bottom: 0.35rem;
            gap: 0.5rem;
        }
        .fit-brand-logo {
            width: 48px;
            height: 24px;
        }
        .fit-brand-sub {
            font-size: 0.72rem;
            margin-top: 0.06rem;
        }
        .fit-hero-welcome {
            padding: 1.25rem 0.5rem 0.85rem 0.5rem;
        }
        .fit-hero-welcome-sub {
            font-size: 0.86rem;
        }
        .fit-hero-card {
            padding: 0.8rem 0.85rem;
        }
        .st-key-quick_prompts:has(> .stElementContainer),
        .st-key-quick_prompts > div:has(> .stElementContainer) {
            display: grid !important;
            grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
            gap: 0.35rem !important;
            column-gap: 0.35rem !important;
            row-gap: 0.35rem !important;
        }
        .st-key-quick_prompts .stElementContainer {
            width: 100% !important;
            min-width: 0 !important;
            flex: none !important;
        }
        .st-key-quick_prompts .stButton,
        .st-key-quick_prompts .stButton > button {
            width: 100% !important;
            height: auto !important;
            min-height: 44px;
            padding: 0.25rem 0.45rem;
            font-size: 0.75rem;
            border-radius: 8px;
            white-space: normal !important;
            line-height: 1.18;
        }
        .st-key-quick_prompts .stButton [data-testid="stMarkdownContainer"],
        .st-key-quick_prompts .stButton p {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            text-align: center;
        }
        .fit-kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.5rem;
        }
        .fit-kpi-card {
            padding: 0.65rem 0.75rem;
        }
        .fit-kpi-grid--3 .fit-kpi-card:last-child:nth-child(odd) {
            grid-column: 1 / -1;
        }
        [data-testid="stBottomBlockContainer"] {
            background-color: var(--fit-bg) !important;
            padding-top: 0.35rem !important;
            padding-bottom: calc(3.5rem + env(safe-area-inset-bottom)) !important;
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
        }
    }
    @media (max-width: 380px) {
        .fit-hero-grid {
            grid-template-columns: minmax(0, 1fr);
        }
    }
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            transition: none !important;
            animation: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

AKTIVITAS_MAP = {
    "Sedenter": "sedenter",
    "Ringan": "ringan",
    "Sedang": "sedang",
    "Berat": "berat",
}
AKTIVITAS_REVERSE_MAP = {v: k for k, v in AKTIVITAS_MAP.items()}
AKTIVITAS_REVERSE_MAP["sedentary"] = "Sedenter"

AKTIVITAS_DESKRIPSI = {
    "Sedenter": "Banyak duduk atau kerja meja, jarang berjalan jauh.",
    "Ringan": "Aktivitas harian ringan atau jalan santai 1 sampai 3 hari per minggu.",
    "Sedang": "Cukup aktif bergerak atau kerja fisik ringan-sedang di luar olahraga.",
    "Berat": "Pekerjaan fisik lapangan atau mobilitas harian tinggi sepanjang hari.",
}

PENGALAMAN_LABELS = {
    "Pemula": "Pemula (Baru Mulai)",
    "Menengah": "Menengah (Sudah Rutin)",
    "Lanjutan": "Lanjutan (Terbiasa Berat)",
}
PENGALAMAN_REVERSE = {v: k for k, v in PENGALAMAN_LABELS.items()}

KATEGORI_MAKANAN_MAP = {
    "lauk protein": "Lauk Protein",
    "karbohidrat": "Karbohidrat",
    "menu warung": "Menu Warung",
    "sayur": "Sayur",
    "camilan": "Camilan",
    "minuman": "Minuman",
}

BYOK_PROVIDER_OPTIONS = {
    "Bawaan Aplikasi (Default)": "default",
    "Gemini (Google AI Studio)": "gemini",
    "OpenAI": "openai",
    "Claude (Anthropic)": "claude",
}
BYOK_PROVIDER_REVERSE = {v: k for k, v in BYOK_PROVIDER_OPTIONS.items()}

NAV_PAGES = [
    "Coach AI",
    "Rencana",
    "Simulator",
    "Katalog",
    "Profil",
]
NAV_ICONS = {
    "Coach AI": ":material/fitness_center:",
    "Rencana": ":material/checklist:",
    "Simulator": ":material/show_chart:",
    "Katalog": ":material/menu_book:",
    "Profil": ":material/person:",
}

QUICK_CHAT_PROMPTS = [
    ("Konsultasi gizi", "Bantu konsultasi gizi harian sesuai profil dan target kalori saya"),
    ("Buat plan lari 1 minggu", "Buatkan rencana latihan lari 1 minggu yang sesuai level dan profil saya"),
    ("Jadwal hari ini", "Apa jadwal latihan dan fokus target saya untuk hari ini?"),
    ("Catat konsumsi gizi", "Saya mau mencatat makanan yang baru saya makan hari ini untuk hitung sisa kalori dan protein"),
]

WATER_TARGET_ML = 2000


def fmt_int(val: float | int) -> str:
    return f"{round(float(val)):,}".replace(",", ".")


def fmt_dec(val: float | int, decimals: int = 1, signed: bool = False) -> str:
    fmt_spec = f"{{:{'+' if signed else ''},.{decimals}f}}"
    return fmt_spec.format(float(val)).replace(",", "X").replace(".", ",").replace("X", ".")


def _round_to_step(val: float, step: int = 50, low: int = 1000, high: int = 4500) -> int:
    bulat = int(round(float(val) / step) * step)
    return max(low, min(high, bulat))


@st.cache_data
def load_logo_base64() -> str:
    if os.path.exists(LOGO_PATH):
        with open(LOGO_PATH, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    return ""


@st.cache_data
def load_makanan() -> pd.DataFrame:
    return load_makanan_df()


@st.cache_data
def load_exercises() -> list[dict]:
    return load_olahraga_list()


@st.cache_data(ttl=3600)
def load_available_models(provider: str, custom_key: str) -> list[dict]:
    return ambil_daftar_model(provider=provider, custom_api_key=custom_key or None)


def _profil_aman() -> dict:
    """Mengembalikan profil aman dengan fallback agar UI tidak pernah crash saat state awal kosong."""
    raw = st.session_state.get("user_profile") or {}
    berat = float(raw.get("berat_kg") or 65.0)
    return {
        "nama_lengkap": str(raw.get("nama_lengkap") or ""),
        "jenis_kelamin": str(raw.get("jenis_kelamin") or "Pria"),
        "usia": int(raw.get("usia") or 25),
        "tinggi_cm": float(raw.get("tinggi_cm") or 168.0),
        "berat_kg": berat,
        "target_bb_kg": float(raw.get("target_bb_kg") or berat),
        "tujuan_bb": str(raw.get("tujuan_bb") or "turun"),
        "fokus_otot": list(raw.get("fokus_otot") or ["Seluruh Tubuh"]),
        "level": str(raw.get("level") or "Pemula"),
        "frekuensi_mingguan": int(raw.get("frekuensi_mingguan") or 3),
        "durasi_sesi_menit": int(raw.get("durasi_sesi_menit") or 45),
        "hari_luang": list(raw.get("hari_luang") or ["Sen", "Rab", "Jum"]),
        "intensitas": str(raw.get("intensitas") or "Sedang"),
        "tingkat_aktivitas": str(raw.get("tingkat_aktivitas") or "sedang"),
        "estimasi_minggu": raw.get("estimasi_minggu"),
        "berat_awal_kg": float(raw.get("berat_awal_kg") or berat),
        "tanggal_mulai": raw.get("tanggal_mulai"),
    }


def _hitung_cal_slider_default(prof: dict, makro: dict | None = None) -> int:
    if makro and makro.get("target_kalori_kkal"):
        return _round_to_step(makro["target_kalori_kkal"], step=50)
    if not prof or not prof.get("berat_kg"):
        return 2000
    rencana = hitung_rencana_profil(prof)
    return _round_to_step(rencana["target_kalori_kkal"], step=50)


def _hitung_baseline_makro(profil: dict) -> dict:
    if not profil or not profil.get("berat_kg") or not profil.get("tinggi_cm"):
        return {
            "bmi": 0.0,
            "kategori": "-",
            "rekomendasi_intensitas": "",
            "bmr_kkal": 0,
            "tdee_kkal": 0,
            "target_kalori_kkal": 2000,
            "protein_g": 100.0,
            "karbo_g": 220.0,
            "lemak_g": 55.0,
            "estimasi_minggu": None,
            "estimasi_label": "-",
            "peringatan": [],
        }
    return hitung_rencana_profil(profil)


def _buat_ringkasan_markdown() -> str:
    prof = _profil_aman()
    makro = st.session_state.get("macro_target") or _hitung_baseline_makro(prof)
    log_makan = st.session_state.get("daily_intake_log") or []
    jadwal = st.session_state.get("workout_schedule_4w") or []
    water_ml = int(st.session_state.get("water_ml", 0))
    est_txt = (
        f"{fmt_dec(prof['estimasi_minggu'])} minggu"
        if prof.get("estimasi_minggu")
        else "Program Berkelanjutan (Maintenance)"
    )

    lines = [
        "# Ringkasan Program Coach FIT (Flobamora Intelligent Trainer)",
        "",
        "## Profil & Target Harian",
        f"- Nama: {prof['nama_lengkap'] or '-'}",
        f"- Berat Badan: {fmt_dec(prof['berat_kg'])} kg -> Target: {fmt_dec(prof['target_bb_kg'])} kg ({est_txt})",
        f"- Tinggi / Usia / Gender: {fmt_dec(prof['tinggi_cm'])} cm / {prof['usia']} th / {prof['jenis_kelamin']}",
        f"- Pengalaman & Fokus: {prof['level']} | {', '.join(prof['fokus_otot'])}",
        f"- Hari Luang: {', '.join(prof['hari_luang'])} ({prof['frekuensi_mingguan']}x/minggu, {prof['durasi_sesi_menit']} mnt, intensitas {prof['intensitas']})",
        f"- Target Kalori: {fmt_int(makro['target_kalori_kkal'])} kkal/hari (TDEE: {fmt_int(makro['tdee_kkal'])} kkal)",
        f"- Makro: Protein {fmt_dec(makro['protein_g'])} g | Karbo {fmt_dec(makro['karbo_g'])} g | Lemak {fmt_dec(makro['lemak_g'])} g",
        f"- Air Putih Hari Ini: {fmt_int(water_ml)} / 2.000 ml",
        "",
        "## Log Makan Hari Ini",
    ]
    if not log_makan:
        lines.append("- Belum ada makanan dicatat.")
    else:
        for item in log_makan:
            if "jumlah_satuan" in item and "satuan" in item:
                takaran = f"{fmt_dec(item['jumlah_satuan'])} {item['satuan']}"
            else:
                takaran = f"{fmt_dec(item.get('porsi', 1))}x"
            lines.append(
                f"- {item['nama_makanan']} ({takaran}): "
                f"{fmt_int(item['kalori_kkal'])} kkal, {fmt_dec(item['protein_g'])} g protein"
            )

    lines.extend(["", "## Jadwal Latihan Aktif"])
    if not jadwal:
        lines.append("- Belum ada jadwal latihan tersusun.")
    else:
        for sesi in jadwal:
            st_lbl = f" [{sesi['status']}]" if sesi.get("status") else ""
            lines.append(f"### Minggu {sesi['minggu']} - {sesi['hari']} ({sesi.get('fokus', '')}){st_lbl}")
            for g in sesi.get("daftar_gerakan", []):
                lines.append(
                    f"- {g['gerakan']} ({g['kelompok_otot']}): {g['set']} set x {g['repetisi']} (istirahat {g['istirahat_detik']} dtk)"
                )
    return "\n".join(lines) + "\n"


def _session_key(sesi: dict) -> str:
    return f"Minggu {sesi['minggu']} - {sesi['hari']}"


def _muat_todo_dari_sesi(sesi: dict) -> list[dict]:
    if sesi.get("status") == "berhalangan":
        return []
    daftar = sesi.get("daftar_gerakan", [])
    todo_baru = [
        {
            "id": f"todo_m{sesi['minggu']}_{sesi['hari']}_{idx}_{g.get('id') or idx}",
            "task": f"{g['gerakan']} ({g['set']} set x {g['repetisi']})",
            "done": False,
        }
        for idx, g in enumerate(daftar)
    ]
    todo_baru.append({
        "id": f"todo_nutrisi_m{sesi['minggu']}_{sesi['hari']}",
        "task": "Penuhi target protein harian & minum 2L air",
        "done": False,
    })
    return todo_baru


def _get_or_init_session_todos(sesi: dict) -> list[dict]:
    todos_map = st.session_state.setdefault("todos_by_session", {})
    key = _session_key(sesi)
    if key not in todos_map:
        todos_map[key] = _muat_todo_dari_sesi(sesi)
    return todos_map[key]


def _metrik_nutrisi_tersedia(df: pd.DataFrame) -> dict[str, tuple[str, str]]:
    """Mengembalikan peta label -> (nama_kolom, satuan) dari kolom numerik yang tersedia."""
    peta_bawaan = [
        ("protein_g", "Protein", "g"),
        ("kalori_kkal", "Kalori", "kkal"),
        ("karbo_g", "Karbohidrat", "g"),
        ("lemak_g", "Lemak", "g"),
    ]
    hasil: dict[str, tuple[str, str]] = {}
    for col, label, satuan in peta_bawaan:
        if col in df.columns:
            hasil[label] = (col, satuan)
    return hasil


def _buat_jadwal_html(jadwal: list[dict], profil: dict) -> str:
    """Membuat dokumen HTML siap cetak (Print-to-PDF) untuk jadwal latihan."""
    status_label = {
        "berhalangan": "Berhalangan",
        "pemulihan_ringan": "Pemulihan Ringan",
    }
    tgl_mulai = profil.get("tanggal_mulai")
    sections = []
    for sesi in jadwal:
        st_kode = sesi.get("status", "")
        badge_cls = "badge-red" if st_kode == "berhalangan" else "badge"
        badge = f" <span class='{badge_cls}'>[{html.escape(status_label.get(st_kode, st_kode))}]</span>" if st_kode else ""
        tgl_lbl = format_tanggal_id(hitung_tanggal_sesi(tgl_mulai, sesi["minggu"], sesi["hari"]))
        catatan = (
            f"<p class='note'>{html.escape(str(sesi['catatan_status']))}</p>"
            if sesi.get("catatan_status")
            else ""
        )
        rows = []
        for g in sesi.get("daftar_gerakan", []):
            v_url = str(g.get("video_url", "") or "").strip()
            v_cell = (
                f"<a href='{html.escape(v_url)}' target='_blank'>Tonton Video</a>"
                if v_url
                else "-"
            )
            rows.append(
                "<tr>"
                f"<td>{html.escape(str(g.get('gerakan', '-')))}</td>"
                f"<td>{html.escape(str(g.get('kelompok_otot', '-')))}</td>"
                f"<td>{html.escape(str(g.get('set', '-')))} x {html.escape(str(g.get('repetisi', '-')))}</td>"
                f"<td>{html.escape(str(g.get('istirahat_detik', '-')))} dtk</td>"
                f"<td>{v_cell}</td>"
                "</tr>"
            )
        sections.append(
            f"<div class='card'>"
            f"<h3>Minggu {int(sesi['minggu'])} - {html.escape(str(sesi['hari']))} ({html.escape(tgl_lbl)}) "
            f"<small>({html.escape(str(sesi.get('fokus', '')))})</small>{badge}</h3>"
            f"{catatan}"
            f"<table><thead><tr><th>Gerakan</th><th>Otot</th><th>Set x Rep</th><th>Istirahat</th><th>Video</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>"
        )

    fokus_txt = ", ".join(profil.get("fokus_otot") or ["Seluruh Tubuh"])
    return (
        "<!DOCTYPE html><html lang='id'><head><meta charset='utf-8'>"
        "<title>Rencana Latihan - Coach FIT</title>"
        "<style>"
        "body{font-family:system-ui,-apple-system,sans-serif;color:#002258;background:#F8FAFC;max-width:900px;margin:24px auto;padding:0 16px;}"
        "h1{color:#002258;margin-bottom:4px;} .meta{color:#475569;font-size:14px;margin-bottom:20px;}"
        ".card{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:10px;padding:14px 16px;margin-bottom:14px;page-break-inside:avoid;}"
        "h3{margin:0 0 8px 0;font-size:16px;color:#002258;} small{color:#475569;font-weight:400;}"
        ".badge{font-size:12px;color:#92400E;background:#FEF3C7;padding:2px 6px;border-radius:4px;font-weight:700;}"
        ".badge-red{font-size:12px;color:#B91C1C;background:#FEE2E2;padding:2px 6px;border-radius:4px;font-weight:700;}"
        ".note{font-size:13px;color:#B45309;margin:4px 0 8px 0;}"
        "table{width:100%;border-collapse:collapse;font-size:13px;} th,td{border-bottom:1px solid #E2E8F0;padding:6px 8px;text-align:left;}"
        "th{background:#F8FAFC;color:#002258;} @media print{body{margin:0;background:#FFFFFF;} .no-print{display:none;}}"
        "</style></head><body>"
        "<button class='no-print' onclick='window.print()' style='float:right;padding:8px 14px;background:#0F57A9;color:#fff;border:none;border-radius:6px;cursor:pointer;'>Cetak / Simpan PDF</button>"
        "<h1>Rencana Latihan Coach FIT</h1>"
        f"<div class='meta'>Fokus: {html.escape(fokus_txt)} | "
        f"Pengalaman: {html.escape(str(profil.get('level', '-')))} | "
        f"Berat: {fmt_dec(profil.get('berat_kg', 0))} kg &rarr; Target: {fmt_dec(profil.get('target_bb_kg', 0))} kg</div>"
        f"{''.join(sections)}</body></html>"
    )


def _buat_jadwal_csv(jadwal: list[dict], profil: dict | None = None) -> str:
    """Mengekspor sesi dan gerakan jadwal latihan menjadi string CSV."""
    tgl_mulai = (profil or {}).get("tanggal_mulai")
    rows = []
    for sesi in jadwal:
        tgl_lbl = format_tanggal_id(hitung_tanggal_sesi(tgl_mulai, sesi["minggu"], sesi["hari"]))
        for g in sesi.get("daftar_gerakan", []):
            rows.append({
                "minggu": sesi.get("minggu"),
                "hari": sesi.get("hari"),
                "tanggal_estimasi": tgl_lbl,
                "fokus": sesi.get("fokus", ""),
                "status_sesi": sesi.get("status", "normal"),
                "gerakan": g.get("gerakan", ""),
                "kelompok_otot": g.get("kelompok_otot", ""),
                "set": g.get("set", ""),
                "repetisi": g.get("repetisi", ""),
                "istirahat_detik": g.get("istirahat_detik", ""),
                "video_url": g.get("video_url", ""),
            })
    return pd.DataFrame(rows).to_csv(index=False)


def init_session_state() -> None:
    if "onboarding_completed" not in st.session_state:
        st.session_state["onboarding_completed"] = False

    if "onboarding_step" not in st.session_state:
        st.session_state["onboarding_step"] = 1

    if "onboarding_draft" not in st.session_state:
        st.session_state["onboarding_draft"] = {
            "nama_lengkap": "",
            "jenis_kelamin": None,
            "usia": None,
            "tinggi_cm": None,
            "berat_kg": None,
            "target_bb_kg": None,
            "tujuan_bb": None,
            "fokus_otot": [],
            "level": None,
            "frekuensi_mingguan": None,
            "durasi_sesi_menit": None,
            "hari_luang": [],
            "intensitas": None,
            "tingkat_aktivitas": None,
        }

    if "user_profile" not in st.session_state:
        st.session_state["user_profile"] = {}

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    if "macro_target" not in st.session_state:
        st.session_state["macro_target"] = None

    if "projection_df" not in st.session_state:
        st.session_state["projection_df"] = None

    if "daily_intake_log" not in st.session_state:
        st.session_state["daily_intake_log"] = []

    if "workout_schedule_4w" not in st.session_state:
        st.session_state["workout_schedule_4w"] = None

    if "daily_todos" not in st.session_state:
        st.session_state["daily_todos"] = []

    if "todos_by_session" not in st.session_state:
        st.session_state["todos_by_session"] = {}

    if "session_status_snapshots" not in st.session_state:
        st.session_state["session_status_snapshots"] = {}

    if "pending_ai_action" not in st.session_state:
        st.session_state["pending_ai_action"] = None

    if "daily_evaluation_result" not in st.session_state:
        st.session_state["daily_evaluation_result"] = None

    if "progress_history" not in st.session_state:
        st.session_state["progress_history"] = []

    if "custom_foods" not in st.session_state:
        st.session_state["custom_foods"] = []

    if "selected_model" not in st.session_state:
        st.session_state["selected_model"] = "auto"

    if "custom_provider" not in st.session_state:
        st.session_state["custom_provider"] = "default"

    if "custom_api_key" not in st.session_state:
        st.session_state["custom_api_key"] = ""

    if "bmi_result" not in st.session_state:
        st.session_state["bmi_result"] = None

    if "water_ml" not in st.session_state:
        st.session_state["water_ml"] = 0

    if "active_nav_page" not in st.session_state:
        st.session_state["active_nav_page"] = "Coach AI"

    if "daily_eval_confirm_empty" not in st.session_state:
        st.session_state["daily_eval_confirm_empty"] = False

    if "prof_edit_ver" not in st.session_state:
        st.session_state["prof_edit_ver"] = 0

    if "tab2_cal_slider" not in st.session_state:
        st.session_state["tab2_cal_slider"] = 2000
    if "sim_durasi_minggu" not in st.session_state:
        st.session_state["sim_durasi_minggu"] = 8
    if "sim_durasi_sesi" not in st.session_state:
        st.session_state["sim_durasi_sesi"] = 45
    if "sim_frek" not in st.session_state:
        st.session_state["sim_frek"] = 3
    if "sim_intensitas" not in st.session_state:
        st.session_state["sim_intensitas"] = "Sedang"


def _sync_simulator_from_profile(prof: dict, makro: dict | None = None) -> None:
    est = prof.get("estimasi_minggu")
    st.session_state["sim_durasi_minggu"] = max(2, min(52, int(round(est)))) if est else 8
    st.session_state["sim_durasi_sesi"] = int(prof.get("durasi_sesi_menit") or 45)
    st.session_state["sim_frek"] = int(prof.get("frekuensi_mingguan") or 3)
    inten = str(prof.get("intensitas") or "Sedang")
    st.session_state["sim_intensitas"] = inten if inten in INTENSITAS_MET_MAP else "Sedang"
    st.session_state["tab2_cal_slider"] = _hitung_cal_slider_default(prof, makro)


def _toggle_todo(sesi_key: str, idx: int) -> None:
    todos = st.session_state.get("todos_by_session", {}).get(sesi_key, [])
    if 0 <= idx < len(todos):
        todo_id = todos[idx].get("id", idx)
        todos[idx]["done"] = bool(st.session_state.get(f"chk_{sesi_key}_{todo_id}", False))
        jadwal = st.session_state.get("workout_schedule_4w") or []
        if jadwal and _session_key(jadwal[0]) == sesi_key:
            st.session_state["daily_todos"] = todos


def _tambah_air(delta_ml: int) -> None:
    st.session_state["water_ml"] = max(0, int(st.session_state.get("water_ml", 0)) + int(delta_ml))


def _reset_air() -> None:
    st.session_state["water_ml"] = 0


def _reset_simulator_to_profile() -> None:
    prof = _profil_aman()
    makro = st.session_state.get("macro_target")
    _sync_simulator_from_profile(prof, makro)


def _clear_byok_session() -> None:
    st.session_state["custom_provider"] = "default"
    st.session_state["custom_api_key"] = ""
    st.session_state["selected_model"] = "auto"
    st.session_state["byok_key_input"] = ""


def _hitung_ringkasan_kuota() -> dict:
    makro = st.session_state.get("macro_target") or {}
    log_makan = st.session_state.get("daily_intake_log") or []
    target_kal = float(makro.get("target_kalori_kkal") or 2000)
    target_pro = float(makro.get("protein_g") or 100)
    target_kar = float(makro.get("karbo_g") or 200)
    target_lem = float(makro.get("lemak_g") or 55)

    terpakai_kal = sum(float(item.get("kalori_kkal", 0)) for item in log_makan)
    terpakai_pro = sum(float(item.get("protein_g", 0)) for item in log_makan)
    terpakai_kar = sum(float(item.get("karbo_g", 0)) for item in log_makan)
    terpakai_lem = sum(float(item.get("lemak_g", 0)) for item in log_makan)

    return {
        "target_kal": target_kal,
        "target_pro": target_pro,
        "target_kar": target_kar,
        "target_lem": target_lem,
        "terpakai_kal": terpakai_kal,
        "terpakai_pro": terpakai_pro,
        "terpakai_kar": terpakai_kar,
        "terpakai_lem": terpakai_lem,
        "sisa_kal": target_kal - terpakai_kal,
        "sisa_pro": target_pro - terpakai_pro,
    }


def _cari_sesi_aktif_index(jadwal: list[dict]) -> int:
    if not jadwal:
        return 0
    opsi = [_session_key(s) for s in jadwal]
    tersimpan = st.session_state.get("todo_session_select")
    if tersimpan in opsi:
        return opsi.index(tersimpan)
    for idx, sesi in enumerate(jadwal):
        if sesi.get("status") != "berhalangan":
            return idx
    return 0


@st.dialog("Rencana Latihan Melebihi Batas")
def _tampilkan_dialog_batas_durasi(pesan: str) -> None:
    st.warning(pesan)
    if st.button("Mengerti", type="primary", width="stretch", key="btn_close_limit_dialog"):
        st.rerun()


def _susun_jadwal_ke_state() -> tuple[bool, str]:
    prof_cur = _profil_aman()
    res_j = buat_jadwal_latihan_4_minggu(
        level=prof_cur["level"],
        tingkat_aktivitas=prof_cur["tingkat_aktivitas"],
        fokus_otot=prof_cur["fokus_otot"],
        hari_luang=prof_cur["hari_luang"],
        frekuensi_mingguan=prof_cur["frekuensi_mingguan"],
        durasi_sesi_menit=prof_cur["durasi_sesi_menit"],
        intensitas=prof_cur["intensitas"],
        estimasi_minggu=prof_cur.get("estimasi_minggu"),
    )
    if res_j.get("status") == "melebihi_batas":
        st.session_state["workout_schedule_4w"] = None
        st.session_state["todos_by_session"] = {}
        st.session_state["daily_todos"] = []
        st.session_state["session_status_snapshots"] = {}
        return False, res_j.get("pesan", PESAN_BATAS_DURASI)
    if res_j.get("status") == "sukses":
        st.session_state["workout_schedule_4w"] = res_j["jadwal"]
        todos_map = {_session_key(s): _muat_todo_dari_sesi(s) for s in res_j["jadwal"]}
        st.session_state["todos_by_session"] = todos_map
        st.session_state["daily_todos"] = list(todos_map.values())[0] if todos_map else []
        st.session_state["session_status_snapshots"] = {}
        return True, res_j.get("catatan_program", "Jadwal latihan berhasil disusun.")
    return False, res_j.get("pesan", "Gagal menyusun jadwal latihan.")


def _simpan_snapshot_sesi(sesi_key: str, sesi_asli: dict, todos_asli: list[dict]) -> None:
    snapshots = st.session_state.setdefault("session_status_snapshots", {})
    if sesi_key not in snapshots:
        snapshots[sesi_key] = {
            "sesi": copy.deepcopy(sesi_asli),
            "todos": copy.deepcopy(todos_asli),
        }


def _pulihkan_snapshot_sesi(jadwal: list[dict], idx_s: int, sesi_key: str) -> bool:
    snapshots = st.session_state.get("session_status_snapshots") or {}
    snap = snapshots.pop(sesi_key, None)
    if snap and 0 <= idx_s < len(jadwal):
        jadwal[idx_s] = copy.deepcopy(snap["sesi"])
        st.session_state["workout_schedule_4w"] = jadwal
        st.session_state["todos_by_session"][sesi_key] = copy.deepcopy(snap["todos"])
    elif 0 <= idx_s < len(jadwal):
        # Fallback aman jika snapshot tidak ada (mis. sesi dimuat ulang).
        jadwal[idx_s].pop("status", None)
        jadwal[idx_s].pop("catatan_status", None)
        st.session_state["workout_schedule_4w"] = jadwal
        st.session_state["todos_by_session"][sesi_key] = _muat_todo_dari_sesi(jadwal[idx_s])
    else:
        return False

    if idx_s == 0:
        st.session_state["daily_todos"] = st.session_state["todos_by_session"].get(sesi_key, [])
    return True


def render_water_buttons(key_prefix: str, reset_label: str = "Reset") -> None:
    """Merender baris tombol aksi cepat air putih dalam satu baris horizontal responsif."""
    with st.container(horizontal=True, wrap=True, gap="small", key=f"{key_prefix}_water_actions"):
        st.button("+250 ml", key=f"{key_prefix}_w_250", on_click=_tambah_air, args=(250,))
        st.button("+500 ml", key=f"{key_prefix}_w_500", on_click=_tambah_air, args=(500,))
        st.button(reset_label, key=f"{key_prefix}_w_reset", on_click=_reset_air)


def render_kpi_grid(items: list[dict], cols_desktop: int = 3) -> None:
    """Merender kartu KPI statis dengan grid CSS responsif dan teks ter-escape aman."""
    cols_cls = cols_desktop if cols_desktop in (2, 3, 4) else 3
    cards: list[str] = []
    for item in items:
        label_html = html.escape(str(item.get("label", "")))
        val_html = html.escape(str(item.get("value", "")))
        sub_txt = str(item.get("sub", "") or "").strip()
        help_txt = str(item.get("help", "") or "").strip()
        title_attr = f' title="{html.escape(help_txt)}"' if help_txt else ""
        sub_html = f'<p class="fit-kpi-sub">{html.escape(sub_txt)}</p>' if sub_txt else ""
        cards.append(
            f'<div class="fit-kpi-card"{title_attr}>'
            f'<p class="fit-kpi-label">{label_html}</p>'
            f'<p class="fit-kpi-val">{val_html}</p>'
            f"{sub_html}"
            "</div>"
        )
    st.markdown(
        f'<div class="fit-kpi-grid fit-kpi-grid--{cols_cls}">{"".join(cards)}</div>',
        unsafe_allow_html=True,
    )


def _opsi_makanan_lengkap() -> pd.DataFrame:
    df = load_makanan()
    custom = st.session_state.get("custom_foods") or []
    if custom:
        df_custom = pd.DataFrame(custom)
        if not df.empty:
            df = pd.concat([df, df_custom], ignore_index=True)
        else:
            df = df_custom
    return df


def _validasi_profil_input(
    nama: str,
    usia: int | float | None,
    tinggi_cm: float | None,
    berat_kg: float | None,
    target_bb_kg: float | None,
    durasi_sesi_menit: int | float | None = None,
) -> list[str]:
    """Memvalidasi batas antropometri dewasa (18–85 thn), durasi sesi, dan guardrail BMI target (>= 18,5)."""
    return validasi_profil_input(
        nama=nama,
        usia=usia,
        tinggi_cm=tinggi_cm,
        berat_kg=berat_kg,
        target_bb_kg=target_bb_kg,
        durasi_sesi_menit=durasi_sesi_menit,
    )


def _render_empty_profile_state(menu_nama: str, key_prefix: str) -> None:
    """Menampilkan empty state rapi ketika profil belum diisi pada menu Rencana atau Simulator."""
    st.info(
        f"Profil Anda belum dilengkapi, sehingga data **{menu_nama}** belum dapat dihitung tanpa angka asumsi palsu. "
        "Lengkapi 3 langkah profil terlebih dahulu agar target kalori, makro, dan jadwal tersusun akurat."
    )
    if st.button("Lengkapi Profil Sekarang", type="primary", width="stretch", key=f"{key_prefix}_go_profile"):
        st.session_state["active_nav_page"] = "Profil"
        st.rerun()


def _render_form_custom_food(key_prefix: str, show_list: bool = True) -> None:
    """Merender form tambah makanan/minuman kustom (dipakai di Rencana dan Katalog)."""
    st.warning(
        "Pastikan Anda mengisi nilai kalori dan makronutrisi (protein, karbohidrat, lemak) dengan akurat "
        "sesuai label kemasan atau sumber gizi terpercaya agar perhitungan target harian tetap tepat."
    )
    with st.form(f"form_custom_food_{key_prefix}", clear_on_submit=True):
        cf_nama = st.text_input(
            "Nama Makanan / Minuman",
            placeholder="Contoh: Susu Protein Kacang Hijau",
            key=f"{key_prefix}_cf_nama",
        )
        cf_c1, cf_c2, cf_c3 = st.columns([5, 2.5, 2.5])
        cf_kat_lbl = cf_c1.selectbox(
            "Kategori",
            options=list(KATEGORI_MAKANAN_MAP.values()),
            key=f"{key_prefix}_cf_kat",
        )
        cf_porsi_val = cf_c2.number_input(
            "Porsi Standar",
            min_value=1.0,
            max_value=3000.0,
            value=100.0,
            step=5.0,
            key=f"{key_prefix}_cf_porsi",
        )
        cf_satuan = cf_c3.selectbox("Satuan", options=["g", "ml"], key=f"{key_prefix}_cf_sat")

        cf_n1, cf_n2, cf_n3, cf_n4 = st.columns(4)
        cf_kal = cf_n1.number_input("Kalori (kkal)", min_value=0.0, max_value=3000.0, value=100.0, step=5.0, key=f"{key_prefix}_cf_kal")
        cf_pro = cf_n2.number_input("Protein (g)", min_value=0.0, max_value=3000.0, value=5.0, step=0.5, key=f"{key_prefix}_cf_pro")
        cf_kar = cf_n3.number_input("Karbo (g)", min_value=0.0, max_value=3000.0, value=12.0, step=0.5, key=f"{key_prefix}_cf_kar")
        cf_lem = cf_n4.number_input("Lemak (g)", min_value=0.0, max_value=3000.0, value=2.0, step=0.5, key=f"{key_prefix}_cf_lem")

        if st.form_submit_button("Simpan Menu Kustom", type="primary", width="stretch"):
            nama_clean = cf_nama.strip()
            df_semua = _opsi_makanan_lengkap()
            nama_ada = {str(x).strip().lower() for x in df_semua["nama_makanan"].tolist()} if not df_semua.empty else set()
            if not nama_clean:
                st.error("Nama makanan atau minuman tidak boleh kosong.")
            elif nama_clean.lower() in nama_ada:
                st.error(f"Menu '{nama_clean}' sudah ada di katalog.")
            else:
                rev_kat = {v: k for k, v in KATEGORI_MAKANAN_MAP.items()}
                porsi_num = int(cf_porsi_val) if float(cf_porsi_val).is_integer() else round(float(cf_porsi_val), 1)
                custom_list = st.session_state["custom_foods"]
                custom_list.append({
                    "makanan_id": f"CUSTOM_{len(custom_list) + 1:03d}",
                    "nama_makanan": nama_clean,
                    "nama_cari": nama_clean.lower(),
                    "kategori": rev_kat.get(cf_kat_lbl, "camilan"),
                    "porsi_standar": f"1 porsi ({porsi_num} {cf_satuan})",
                    "porsi_berat": float(cf_porsi_val),
                    "porsi_satuan": cf_satuan,
                    "kalori_kkal": round(float(cf_kal), 1),
                    "protein_g": round(float(cf_pro), 1),
                    "karbo_g": round(float(cf_kar), 1),
                    "lemak_g": round(float(cf_lem), 1),
                })
                st.toast(f"Menu kustom '{nama_clean}' ditambahkan ke katalog & dropdown.")
                st.rerun()

    if show_list:
        custom_now = st.session_state.get("custom_foods") or []
        if custom_now:
            st.divider()
            st.markdown(f"**Daftar Menu Kustom ({len(custom_now)} item)**")
            for idx, cf in enumerate(custom_now):
                cfc1, cfc2 = st.columns([7.8, 2.2])
                cfc1.caption(
                    f"**{cf['nama_makanan']}** ({cf['porsi_standar']}) | "
                    f"{fmt_int(cf['kalori_kkal'])} kkal, P {fmt_dec(cf['protein_g'])} g"
                )
                if cfc2.button("Hapus", width="stretch", key=f"{key_prefix}_del_cf_{idx}"):
                    st.session_state["custom_foods"].pop(idx)
                    st.rerun()


def _render_sidebar_ai_settings(active_provider: str, available_models: list[dict], model_lookup: dict) -> None:
    """Merender panel Pengaturan AI & API Key di Sidebar agar dapat diakses dari menu mana pun."""
    cur_id = st.session_state["selected_model"]
    cur_label = "Otomatis" if (cur_id == "auto" or cur_id not in model_lookup) else model_lookup[cur_id]["label"]
    prov_tag = PROVIDER_LABELS[active_provider]

    with st.expander("Pengaturan AI & API Key", expanded=False):
        st.caption(f"Penyedia aktif: **{prov_tag}**")
        with st.popover(f"Model A.I: {cur_label}", width="stretch"):
            st.markdown(f"**Model A.I ({prov_tag})**")
            st.caption("Model yang aktif ditandai warna utama.")

            auto_active = cur_id == "auto"
            auto_txt = "Otomatis (Aktif)" if auto_active else "Otomatis"
            if st.button(
                auto_txt,
                width="stretch",
                key="mdl_auto",
                type="primary" if auto_active else "secondary",
            ):
                st.session_state["selected_model"] = "auto"
                st.rerun()
            st.caption("Memilih model terbaik dan fallback otomatis.")
            st.divider()

            for m in available_models:
                is_active = cur_id == m["id"]
                lbl = f"{m['label']} (Aktif)" if is_active else m["label"]
                if st.button(
                    lbl,
                    width="stretch",
                    key=f"mdl_{m['id']}",
                    type="primary" if is_active else "secondary",
                ):
                    st.session_state["selected_model"] = m["id"]
                    st.rerun()
                st.caption(m["desc"])

        st.divider()
        st.caption(
            "Pilih penyedia API key terlebih dahulu sebelum memasukkan key pribadi (disimpan di sesi browser ini saja)."
        )
        cur_prov_label = BYOK_PROVIDER_REVERSE.get(
            st.session_state["custom_provider"], "Bawaan Aplikasi (Default)"
        )
        prov_opsi = list(BYOK_PROVIDER_OPTIONS.keys())
        pilih_prov_label = st.selectbox(
            "Asal Penyedia API Key",
            options=prov_opsi,
            index=prov_opsi.index(cur_prov_label),
            key="byok_provider_select",
        )
        prov_kode = BYOK_PROVIDER_OPTIONS[pilih_prov_label]

        if prov_kode == "default":
            if st.session_state["custom_provider"] != "default" or st.session_state["custom_api_key"]:
                if st.button("Kembali ke Bawaan Aplikasi", width="stretch", key="btn_byok_reset_def"):
                    st.session_state["custom_provider"] = "default"
                    st.session_state["custom_api_key"] = ""
                    st.session_state["selected_model"] = "auto"
                    st.rerun()
            else:
                st.caption("Saat ini menggunakan API key Gemini bawaan aplikasi.")
        else:
            input_key = st.text_input(
                f"Masukkan API Key {PROVIDER_LABELS[prov_kode]}",
                type="password",
                value=st.session_state["custom_api_key"] if st.session_state["custom_provider"] == prov_kode else "",
                placeholder="Tempel API key pribadi di sini...",
                key="byok_key_input",
            )
            if st.button("Aktifkan API Key", type="primary", width="stretch", key="btn_byok_apply"):
                valid, pesan_val = validasi_format_api_key(prov_kode, input_key)
                if not valid:
                    st.error(pesan_val)
                else:
                    st.session_state["custom_provider"] = prov_kode
                    st.session_state["custom_api_key"] = input_key.strip()
                    st.session_state["selected_model"] = "auto"
                    st.success(pesan_val)
                    st.rerun()

            st.button("Hapus Key Sesi", width="stretch", key="btn_byok_clear", on_click=_clear_byok_session)


def _render_popover_tambah_makanan(key_prefix: str) -> None:
    with st.popover("Tambah Makanan", width="stretch"):
        df_db_makan = _opsi_makanan_lengkap()
        if df_db_makan.empty:
            st.caption("Database makanan belum tersedia.")
            return
        nama_opsi = df_db_makan["nama_makanan"].tolist()
        m_nama = st.selectbox(
            "Pilih Makanan / Minuman",
            options=nama_opsi,
            index=None,
            placeholder="Ketik atau pilih menu...",
            key=f"{key_prefix}_pilih_makan",
        )
        if not m_nama:
            st.caption("Pilih makanan atau minuman untuk menghitung kalori & makronutrisi.")
            return
        baris_makan = df_db_makan[df_db_makan["nama_makanan"] == m_nama].iloc[0]
        berat_raw = baris_makan.get("porsi_berat")
        sat_raw = baris_makan.get("porsi_satuan")
        if berat_raw is not None and pd.notna(berat_raw) and float(berat_raw) > 0 and sat_raw:
            berat_std, satuan_m = float(berat_raw), str(sat_raw).lower()
        else:
            berat_std, satuan_m = parse_ukuran_porsi(baris_makan["porsi_standar"])
        m_jumlah = st.number_input(
            f"Jumlah ({satuan_m}), standar: {baris_makan['porsi_standar']}",
            min_value=1.0,
            max_value=3000.0,
            value=float(berat_std),
            step=10.0,
            key=f"{key_prefix}_jml_{m_nama}",
        )
        hitung_preview = hitung_nutrisi_per_ukuran(baris_makan, m_jumlah)
        st.caption(
            f"Estimasi: **{fmt_int(hitung_preview['kalori_kkal'])} kkal**  \n"
            f"Protein: {fmt_dec(hitung_preview['protein_g'])} g  \n"
            f"Karbohidrat: {fmt_dec(hitung_preview['karbo_g'])} g  \n"
            f"Lemak: {fmt_dec(hitung_preview['lemak_g'])} g"
        )
        if st.button("Simpan ke Log", type="primary", width="stretch", key=f"{key_prefix}_man_save"):
            st.session_state["daily_intake_log"].append(hitung_preview)
            st.toast(f"{hitung_preview['nama_makanan']} ditambahkan ke log hari ini.")
            st.rerun()


def _render_import_progres_ui(key_prefix: str) -> None:
    """Mengunggah dan memulihkan file cadangan progres (.json) ke session state."""
    uploaded = st.file_uploader(
        "Pilih file cadangan (.json)",
        type=["json"],
        key=f"{key_prefix}_uploader",
    )
    if st.button("Muat Data Progres (.json)", width="stretch", key=f"{key_prefix}_btn_load", disabled=uploaded is None):
        try:
            restored = validasi_impor_progres(uploaded.getvalue())
            for k, v in restored.items():
                st.session_state[k] = v
            prof_r = restored["user_profile"]
            bmi_r = hitung_bmi(float(prof_r["berat_kg"]), float(prof_r["tinggi_cm"]))
            st.session_state["bmi_result"] = {
                **bmi_r,
                "tinggi_cm": float(prof_r["tinggi_cm"]),
                "berat_kg": float(prof_r["berat_kg"]),
            }
            todos_map = restored.get("todos_by_session") or {}
            jadwal_r = restored.get("workout_schedule_4w") or []
            if jadwal_r and todos_map:
                first_key = _session_key(jadwal_r[0])
                st.session_state["daily_todos"] = todos_map.get(first_key, [])
            else:
                st.session_state["daily_todos"] = []
            st.session_state["pending_ai_action"] = None
            st.session_state["session_status_snapshots"] = {}
            st.session_state["daily_evaluation_result"] = None
            st.session_state["daily_eval_confirm_empty"] = False
            st.session_state["prof_edit_ver"] = st.session_state.get("prof_edit_ver", 0) + 1
            _sync_simulator_from_profile(prof_r, restored.get("macro_target"))
            st.session_state["onboarding_completed"] = True
            st.session_state["active_nav_page"] = "Coach AI"
            st.toast("Data progres berhasil dipulihkan.")
            st.rerun()
        except ValueError as err:
            st.error(str(err))


def render_onboarding_wizard() -> None:
    """Gerbang Onboarding 3 Langkah sebelum memasuki Dashboard Utama."""
    draft = st.session_state["onboarding_draft"]
    step = int(st.session_state.get("onboarding_step", 1))

    st.markdown(f'<span class="fit-wizard-step">Langkah {step} dari 3</span>', unsafe_allow_html=True)
    st.subheader("Kenali Kondisi Tubuh Anda")
    st.progress(step / 3.0)

    if step == 1:
        st.caption("Isi data tubuh dasar Anda terlebih dahulu agar target kalori dan latihan akurat.")
        with st.container(border=True):
            st.markdown("**Langkah 1 — Data Tubuh Dasar**")
            nama_in = st.text_input(
                "Nama Lengkap",
                value=draft.get("nama_lengkap") or "",
                placeholder="Contoh: Budi Santoso",
                key="ob_nama",
            )
            jk_opsi = ["Pria", "Wanita"]
            jk_idx = jk_opsi.index(draft["jenis_kelamin"]) if draft.get("jenis_kelamin") in jk_opsi else None
            jk_in = st.selectbox(
                "Jenis Kelamin",
                options=jk_opsi,
                index=jk_idx,
                placeholder="Pilih jenis kelamin...",
                key="ob_jk",
            )

            c1, c2 = st.columns(2)
            usia_in = c1.number_input(
                "Usia (Tahun)",
                min_value=18,
                max_value=85,
                value=draft.get("usia"),
                step=1,
                placeholder="18 - 85",
                key="ob_usia",
            )
            tinggi_in = c2.number_input(
                "Tinggi Badan (cm)",
                min_value=120.0,
                max_value=230.0,
                value=draft.get("tinggi_cm"),
                step=1.0,
                placeholder="120 - 230",
                key="ob_tinggi",
            )
            st.caption("Perhitungan BMI, BMR, dan target kalori diperuntukkan bagi pengguna dewasa (18+ tahun).")

            c3, c4 = st.columns(2)
            berat_in = c3.number_input(
                "Berat Kini (kg)",
                min_value=30.0,
                max_value=250.0,
                value=draft.get("berat_kg"),
                step=0.5,
                placeholder="30 - 250",
                key="ob_berat",
            )
            target_in = c4.number_input(
                "Target Berat (kg)",
                min_value=30.0,
                max_value=250.0,
                value=draft.get("target_bb_kg"),
                step=0.5,
                placeholder="30 - 250",
                key="ob_target_bb",
            )

            if st.button("Lanjut ke Langkah 2", type="primary", width="stretch", key="ob_next_1"):
                if not nama_in.strip() or not jk_in or usia_in is None or tinggi_in is None or berat_in is None or target_in is None:
                    st.error("Lengkapi seluruh data tubuh dasar di atas sebelum melanjutkan.")
                else:
                    errs_s1 = _validasi_profil_input(nama_in, usia_in, tinggi_in, berat_in, target_in)
                    if errs_s1:
                        for err_msg in errs_s1:
                            st.error(err_msg)
                    else:
                        draft.update({
                            "nama_lengkap": nama_in.strip(),
                            "jenis_kelamin": jk_in,
                            "usia": int(usia_in),
                            "tinggi_cm": float(tinggi_in),
                            "berat_kg": float(berat_in),
                            "target_bb_kg": float(target_in),
                        })
                        st.session_state["onboarding_step"] = 2
                        st.rerun()

    elif step == 2:
        st.caption("Tentukan tujuan berat badan dan maksimal 2 fokus otot utama Anda.")
        with st.container(border=True):
            st.markdown("**Langkah 2 — Tujuan Berat Badan & Fokus Otot**")
            tujuan_kode_opsi = list(TUJUAN_BB_LABELS.keys())
            tujuan_label_opsi = [TUJUAN_BB_LABELS[k] for k in tujuan_kode_opsi]
            tujuan_idx = tujuan_kode_opsi.index(draft["tujuan_bb"]) if draft.get("tujuan_bb") in tujuan_kode_opsi else None
            tujuan_lbl = st.selectbox(
                "Tujuan Berat Badan (pilih 1)",
                options=tujuan_label_opsi,
                index=tujuan_idx,
                placeholder="Pilih tujuan berat badan...",
                key="ob_tujuan_lbl",
            )
            tujuan_kode = tujuan_kode_opsi[tujuan_label_opsi.index(tujuan_lbl)] if tujuan_lbl else None

            berat_kini = float(draft.get("berat_kg") or 0.0)
            target_edit = draft.get("target_bb_kg")
            if tujuan_kode == "jaga" and berat_kini > 0:
                st.info(
                    f"Mode Jaga / Bentuk Badan otomatis menyamakan Target Berat dengan Berat Kini ({fmt_dec(berat_kini)} kg) "
                    "sebagai program berkelanjutan."
                )
                target_edit = berat_kini
            elif tujuan_kode == "turun" and target_edit is not None and float(target_edit) >= berat_kini:
                st.warning("Untuk tujuan Turun Berat Badan, Target Berat harus lebih kecil dari Berat Kini.")
                target_edit = st.number_input(
                    "Sesuaikan Target Berat (kg)",
                    min_value=30.0,
                    max_value=250.0,
                    value=float(target_edit),
                    step=0.5,
                    key="ob_target_fix_turun",
                )
            elif tujuan_kode == "naik" and target_edit is not None and float(target_edit) <= berat_kini:
                st.warning("Untuk tujuan Naik Berat / Otot, Target Berat harus lebih besar dari Berat Kini.")
                target_edit = st.number_input(
                    "Sesuaikan Target Berat (kg)",
                    min_value=30.0,
                    max_value=250.0,
                    value=float(target_edit),
                    step=0.5,
                    key="ob_target_fix_naik",
                )

            st.markdown("**Tujuan Latihan / Fokus Otot** (pilih 1 sampai 2)")
            fokus_in = st.pills(
                "Fokus Otot",
                options=FOKUS_OTOT_OPTIONS,
                selection_mode="multi",
                default=[f for f in (draft.get("fokus_otot") or []) if f in FOKUS_OTOT_OPTIONS],
                label_visibility="collapsed",
                key="ob_fokus_pills",
            )
            if len(fokus_in) > 2:
                st.warning("Pilih maksimal 2 fokus otot saja agar program tetap terarah.")

            b1, b2 = st.columns(2)
            if b1.button("Kembali", width="stretch", key="ob_back_2"):
                st.session_state["onboarding_step"] = 1
                st.rerun()
            if b2.button("Lanjut ke Langkah 3", type="primary", width="stretch", key="ob_next_2"):
                errs_s2 = _validasi_profil_input(
                    draft.get("nama_lengkap", ""),
                    draft.get("usia"),
                    draft.get("tinggi_cm"),
                    berat_kini,
                    target_edit,
                )
                if not tujuan_kode:
                    st.error("Pilih Tujuan Berat Badan terlebih dahulu.")
                elif not (1 <= len(fokus_in) <= 2):
                    st.error("Pilih 1 hingga 2 Fokus Otot.")
                elif tujuan_kode == "turun" and float(target_edit or 0) >= berat_kini:
                    st.error("Target Berat harus lebih kecil dari Berat Kini untuk Turun Berat Badan.")
                elif tujuan_kode == "naik" and float(target_edit or 0) <= berat_kini:
                    st.error("Target Berat harus lebih besar dari Berat Kini untuk Naik Berat / Otot.")
                elif errs_s2:
                    for err_msg in errs_s2:
                        st.error(err_msg)
                else:
                    draft["tujuan_bb"] = tujuan_kode
                    draft["target_bb_kg"] = float(target_edit)
                    draft["fokus_otot"] = list(fokus_in)
                    st.session_state["onboarding_step"] = 3
                    st.rerun()

    else:
        st.caption("Atur kebiasaan olahraga, hari luang, dan aktivitas harian untuk melihat estimasi rencana pribadi Anda.")
        with st.container(border=True):
            st.markdown("**Langkah 3 — Kebiasaan, Hari Luang & Aktivitas**")
            peng_opsi = list(PENGALAMAN_LABELS.values())
            peng_awal = PENGALAMAN_LABELS.get(draft.get("level"))
            peng_idx = peng_opsi.index(peng_awal) if peng_awal in peng_opsi else None
            peng_lbl = st.selectbox(
                "Kebiasaan / Pengalaman Olahraga",
                options=peng_opsi,
                index=peng_idx,
                placeholder="Pilih pengalaman olahraga...",
                key="ob_level",
            )
            level_kode = PENGALAMAN_REVERSE[peng_lbl] if peng_lbl else None

            c1, c2 = st.columns(2)
            frek_in = c1.number_input(
                "Frekuensi Mingguan (kali/minggu)",
                min_value=1,
                max_value=7,
                value=draft.get("frekuensi_mingguan"),
                step=1,
                placeholder="1 - 7",
                key="ob_frek",
            )
            durasi_in = c2.number_input(
                "Waktu per Sesi (Menit)",
                min_value=20,
                max_value=120,
                value=draft.get("durasi_sesi_menit"),
                step=5,
                placeholder="20 - 120",
                key="ob_durasi",
            )

            st.markdown("**Pilihan Hari Luang** (`Sen`–`Min`)")
            hari_in = st.pills(
                "Pilihan Hari Luang",
                options=HARI_URUT,
                selection_mode="multi",
                default=[h for h in (draft.get("hari_luang") or []) if h in HARI_URUT],
                label_visibility="collapsed",
                key="ob_hari_pills",
            )
            hari_terurut = [h for h in HARI_URUT if h in hari_in]
            if frek_in is not None and len(hari_terurut) != int(frek_in):
                st.caption(f"Pilih tepat **{int(frek_in)}** hari luang (terpilih: {len(hari_terurut)}).")

            c3, c4 = st.columns(2)
            inten_opsi = list(INTENSITAS_MET_MAP.keys())
            inten_idx = inten_opsi.index(draft["intensitas"]) if draft.get("intensitas") in inten_opsi else None
            inten_in = c3.selectbox(
                "Target Intensitas",
                options=inten_opsi,
                index=inten_idx,
                placeholder="Pilih intensitas...",
                key="ob_intensitas",
            )

            akt_opsi = list(AKTIVITAS_MAP.keys())
            akt_rev = AKTIVITAS_REVERSE_MAP.get(draft.get("tingkat_aktivitas"))
            akt_idx = akt_opsi.index(akt_rev) if akt_rev in akt_opsi else None
            akt_lbl = c4.selectbox(
                "Aktivitas di Luar Olahraga",
                options=akt_opsi,
                index=akt_idx,
                placeholder="Pilih aktivitas harian...",
                key="ob_aktivitas",
            )
            if akt_lbl:
                st.caption(f"{akt_lbl}: {AKTIVITAS_DESKRIPSI[akt_lbl]}")

        lengkap_step3 = bool(
            level_kode
            and frek_in is not None
            and durasi_in is not None
            and inten_in
            and akt_lbl
            and len(hari_terurut) == int(frek_in)
        )

        rencana_preview = None
        if lengkap_step3:
            calon_profil = {
                **draft,
                "level": level_kode,
                "frekuensi_mingguan": int(frek_in),
                "durasi_sesi_menit": int(durasi_in),
                "hari_luang": hari_terurut,
                "intensitas": inten_in,
                "tingkat_aktivitas": AKTIVITAS_MAP[akt_lbl],
            }
            rencana_preview = hitung_rencana_profil(calon_profil)
            st.markdown(
                f"""
                <div class="fit-hero-card" role="region" aria-label="Ringkasan Rencana Pribadi">
                  <div class="fit-hero-grid">
                    <div class="fit-cell">
                      <p class="fit-cell-label">Energi Dibakar (TDEE)</p>
                      <p class="fit-cell-val">{fmt_int(rencana_preview['tdee_kkal'])} kkal/hari</p>
                      <p class="fit-cell-sub">Termasuk +{fmt_int(rencana_preview['kalori_olahraga_harian'])} kkal/hari dari jadwal olahraga</p>
                    </div>
                    <div class="fit-cell">
                      <p class="fit-cell-label">Jatah Makan (Target Kalori)</p>
                      <p class="fit-cell-val-accent">{fmt_int(rencana_preview['target_kalori_kkal'])} kkal/hari</p>
                      <p class="fit-cell-sub">Protein {fmt_dec(rencana_preview['protein_g'])} g | Karbo {fmt_dec(rencana_preview['karbo_g'])} g | Lemak {fmt_dec(rencana_preview['lemak_g'])} g</p>
                    </div>
                    <div class="fit-cell">
                      <p class="fit-cell-label">Estimasi Tercapai (Estimasi Sederhana)</p>
                      <p class="fit-cell-val">{html.escape(rencana_preview['estimasi_label'])}</p>
                      <p class="fit-cell-sub">Pendekatan linear sederhana (7.700 kkal/kg)</p>
                    </div>
                    <div class="fit-cell">
                      <p class="fit-cell-label">Status BMI Awal</p>
                      <p class="fit-cell-val">{fmt_dec(rencana_preview['bmi'])}</p>
                      <p class="fit-cell-sub">{html.escape(rencana_preview['kategori'])}</p>
                    </div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        b1, b2 = st.columns(2)
        if b1.button("Kembali", width="stretch", key="ob_back_3"):
            draft.update({
                "level": level_kode,
                "frekuensi_mingguan": int(frek_in) if frek_in is not None else None,
                "durasi_sesi_menit": int(durasi_in) if durasi_in is not None else None,
                "hari_luang": hari_terurut,
                "intensitas": inten_in,
                "tingkat_aktivitas": AKTIVITAS_MAP[akt_lbl] if akt_lbl else None,
            })
            st.session_state["onboarding_step"] = 2
            st.rerun()

        if b2.button("Simpan Profil & Susun Rencana", type="primary", width="stretch", key="ob_finish"):
            if not level_kode or frek_in is None or durasi_in is None or not inten_in or not akt_lbl:
                st.error("Lengkapi seluruh pilihan pengalaman, frekuensi, durasi sesi, intensitas, dan aktivitas harian.")
            elif len(hari_terurut) != int(frek_in):
                st.error(f"Jumlah Hari Luang ({len(hari_terurut)}) harus sama dengan Frekuensi Mingguan ({int(frek_in)}).")
            else:
                errs_s3 = _validasi_profil_input(
                    draft["nama_lengkap"],
                    draft["usia"],
                    draft["tinggi_cm"],
                    draft["berat_kg"],
                    draft["target_bb_kg"],
                    durasi_in,
                )
                if errs_s3:
                    for err_msg in errs_s3:
                        st.error(err_msg)
                    st.stop()
                profil_final = {
                    "nama_lengkap": draft["nama_lengkap"],
                    "jenis_kelamin": draft["jenis_kelamin"],
                    "usia": int(draft["usia"]),
                    "tinggi_cm": float(draft["tinggi_cm"]),
                    "berat_kg": float(draft["berat_kg"]),
                    "target_bb_kg": float(draft["target_bb_kg"]),
                    "tujuan_bb": draft["tujuan_bb"],
                    "fokus_otot": list(draft["fokus_otot"]),
                    "level": level_kode,
                    "frekuensi_mingguan": int(frek_in),
                    "durasi_sesi_menit": int(durasi_in),
                    "hari_luang": hari_terurut,
                    "intensitas": inten_in,
                    "tingkat_aktivitas": AKTIVITAS_MAP[akt_lbl],
                    "estimasi_minggu": rencana_preview["estimasi_minggu"] if rencana_preview else None,
                    "berat_awal_kg": float(draft["berat_kg"]),
                    "tanggal_mulai": date.today().isoformat(),
                }
                st.session_state["user_profile"] = profil_final
                st.session_state["macro_target"] = rencana_preview
                st.session_state["bmi_result"] = {
                    "bmi": rencana_preview["bmi"],
                    "kategori": rencana_preview["kategori"],
                    "rekomendasi_intensitas": rencana_preview["rekomendasi_intensitas"],
                    "tinggi_cm": profil_final["tinggi_cm"],
                    "berat_kg": profil_final["berat_kg"],
                }
                _sync_simulator_from_profile(profil_final, rencana_preview)
                ok_j, _ = _susun_jadwal_ke_state()
                st.session_state["onboarding_completed"] = True
                st.session_state["prof_edit_ver"] = st.session_state.get("prof_edit_ver", 0) + 1
                st.session_state["active_nav_page"] = "Profil"
                if ok_j:
                    st.toast("Profil tersimpan! Rencana pribadi & jadwal latihan berhasil disusun.")
                else:
                    st.toast("Profil tersimpan! Estimasi melebihi 52 minggu sehingga jadwal tidak dibuat.")
                st.rerun()

    with st.expander("Sudah punya file cadangan? Muat Data Progres (.json)", expanded=False):
        st.caption("Unggah file `.json` hasil ekspor sebelumnya untuk langsung masuk tanpa mengisi ulang profil.")
        _render_import_progres_ui("ob_import")


init_session_state()

active_provider = (
    st.session_state["custom_provider"]
    if st.session_state["custom_provider"] != "default" and st.session_state["custom_api_key"]
    else "gemini"
)
active_key_for_list = (
    st.session_state["custom_api_key"] if active_provider == st.session_state["custom_provider"] else ""
)
available_models = load_available_models(active_provider, active_key_for_list)
model_lookup = {m["id"]: m for m in available_models}
if st.session_state["selected_model"] != "auto" and st.session_state["selected_model"] not in model_lookup:
    st.session_state["selected_model"] = "auto"


# Header atas
logo_b64 = load_logo_base64()
logo_html = (
    f'<img src="data:image/png;base64,{logo_b64}" class="fit-brand-logo" width="67" height="34" alt="Logo Coach FIT" fetchpriority="high" />'
    if logo_b64
    else ""
)
st.markdown(
    f"""
    <header class="fit-topbar">
      <div class="fit-brand-lockup">
        {logo_html}
        <div>
          <h1 class="fit-brand-title">Coach FIT</h1>
          <p class="fit-brand-sub">Asisten Latihan &amp; Nutrisi Lokal</p>
        </div>
      </div>
    </header>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown('<p class="fit-sidebar-brand">Coach FIT</p>', unsafe_allow_html=True)
    st.caption("Asisten Latihan & Nutrisi Lokal")
    with st.container(key="sb_nav_menu"):
        if st.button(
            "Mulai Sesi Baru",
            icon=":material/edit_square:",
            type="secondary",
            width="stretch",
            key="sb_new_chat",
        ):
            st.session_state["chat_history"] = []
            st.session_state["pending_ai_action"] = None
            st.session_state["active_nav_page"] = "Coach AI"
            st.rerun()

        st.markdown('<p class="fit-sidebar-section">Menu</p>', unsafe_allow_html=True)
        for page_opt in NAV_PAGES:
            is_aktif = st.session_state["active_nav_page"] == page_opt
            if st.button(
                page_opt,
                icon=NAV_ICONS.get(page_opt),
                key=f"sb_nav_{page_opt}",
                width="stretch",
                type="primary" if is_aktif else "secondary",
            ):
                st.session_state["active_nav_page"] = page_opt
                st.rerun()

    st.divider()
    _render_sidebar_ai_settings(active_provider, available_models, model_lookup)

halaman_aktif = st.session_state["active_nav_page"]


# Menu 1: Coach AI (Beranda Langsung)
if halaman_aktif == "Coach AI":
    msg_limit = st.session_state.pop("schedule_limit_dialog_msg", None)
    if msg_limit:
        _tampilkan_dialog_batas_durasi(msg_limit)
    prompt_terpilih = None
    pending_action = st.session_state.get("pending_ai_action")
    total_msgs = len(st.session_state["chat_history"])

    if total_msgs == 0:
        st.markdown(
            """
            <div class="fit-hero-welcome">
              <h2 class="fit-hero-welcome-title">Ada yang ingin dibahas dengan Coach FIT?</h2>
              <p class="fit-hero-welcome-sub">
                Konsultasikan program latihan, target kalori &amp; protein harian, atau catat makanan lokal secara langsung.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.container(horizontal=True, horizontal_alignment="center", wrap=True, gap="small", key="quick_prompts"):
            for qp_idx, (qp_label, qp_prompt) in enumerate(QUICK_CHAT_PROMPTS):
                if st.button(qp_label, key=f"qp_{qp_idx}"):
                    prompt_terpilih = qp_prompt

        if not st.session_state.get("onboarding_completed", False):
            _, col_cta, _ = st.columns([1, 2, 1])
            if col_cta.button("Lengkapi Profil (3 Langkah)", type="primary", width="stretch", key="btn_hero_profile"):
                st.session_state["active_nav_page"] = "Profil"
                st.rerun()
    else:
        for idx, msg in enumerate(st.session_state["chat_history"]):
            avatar = ":material/fitness_center:" if msg["role"] == "assistant" else ":material/person:"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])
                if (
                    idx == total_msgs - 1
                    and msg["role"] == "assistant"
                    and isinstance(pending_action, dict)
                    and pending_action.get("actions")
                ):
                    with st.container(border=True):
                        st.markdown("**Konfirmasi Perubahan Data & Jadwal**")
                        for a in pending_action["actions"]:
                            st.markdown(f"- **{a.get('label', 'Usulan Perubahan')}**: {a.get('detail', '')}")
                        ca1, ca2 = st.columns(2)
                        if ca1.button(
                            "Terapkan Perubahan ke Jadwal & Data",
                            type="primary",
                            width="stretch",
                            key="btn_apply_ai_action",
                        ):
                            ok, msgs = terapkan_pending_ai_action()
                            if ok:
                                st.toast(" ".join(msgs) if msgs else "Perubahan berhasil diterapkan.")
                            elif msgs:
                                st.warning(" ".join(msgs))
                            st.rerun()
                        if ca2.button("Tidak", width="stretch", key="btn_cancel_ai_action"):
                            batalkan_pending_ai_action()
                            st.toast("Usulan perubahan dibatalkan.")
                            st.rerun()

    user_input = st.chat_input("Tulis pesan ke Coach FIT...")
    prompt_aktif = prompt_terpilih or user_input

    if prompt_aktif:
        st.session_state["pending_ai_action"] = None
        riwayat_sebelumnya = list(st.session_state["chat_history"])
        st.session_state["chat_history"].append({"role": "user", "content": prompt_aktif})

        with st.chat_message("user", avatar=":material/person:"):
            st.markdown(prompt_aktif)
        with st.chat_message("assistant", avatar=":material/fitness_center:"):
            with st.status("Coach FIT sedang menganalisis...", expanded=True) as status:
                jawaban = jalankan_agen_fitpulse(
                    pesan_user=prompt_aktif,
                    chat_history=riwayat_sebelumnya,
                    status_container=status,
                    model_pilihan=st.session_state["selected_model"],
                    fallback_models=[m["id"] for m in available_models],
                    custom_provider=(
                        st.session_state["custom_provider"]
                        if st.session_state["custom_provider"] != "default"
                        else None
                    ),
                    custom_api_key=st.session_state["custom_api_key"] or None,
                )
                status.update(label="Analisis selesai", state="complete", expanded=False)

        st.session_state["chat_history"].append({"role": "assistant", "content": jawaban})
        st.rerun()


# Menu 2: Rencana (Hari Ini, Jadwal Latihan, Evaluasi Total)
elif halaman_aktif == "Rencana":
    st.subheader("Rencana Latihan & Aktivitas Harian")
    if not st.session_state.get("onboarding_completed", False):
        _render_empty_profile_state("Rencana", "rencana")
    else:
        tab_hari_ini, tab_jadwal_4w, tab_evaluasi_total = st.tabs(
            ["Hari Ini", "Jadwal Latihan", "Evaluasi Total"]
        )

        with tab_hari_ini:
            jadwal = st.session_state.get("workout_schedule_4w")
            kuota = _hitung_ringkasan_kuota()
            water_ml = int(st.session_state.get("water_ml", 0))

            if jadwal:
                opsi_sesi = [_session_key(s) for s in jadwal]
                if "todo_session_select" not in st.session_state or st.session_state["todo_session_select"] not in opsi_sesi:
                    idx_def = _cari_sesi_aktif_index(jadwal)
                    st.session_state["todo_session_select"] = opsi_sesi[idx_def]
                sesi_terpilih_awal = st.session_state["todo_session_select"]
                idx_s_awal = opsi_sesi.index(sesi_terpilih_awal)
                sesi_obj_awal = jadwal[idx_s_awal]
                todos_awal = _get_or_init_session_todos(sesi_obj_awal)
                if sesi_obj_awal.get("status") == "berhalangan":
                    progres_txt = "Berhalangan"
                else:
                    selesai_awal = sum(1 for t in todos_awal if t.get("done"))
                    progres_txt = f"{selesai_awal}/{len(todos_awal)}"
            else:
                opsi_sesi = []
                idx_s_awal = 0
                todos_awal = []
                progres_txt = "Belum ada"

            # 1. Kartu Ringkasan Hari Ini (Kalori, Makro, Log Makan, Tambah Makanan, Air Putih)
            with st.container(border=True):
                st.markdown("**Ringkasan Hari Ini**")
                kal_lbl = "Sisa Kalori" if kuota["sisa_kal"] >= 0 else "Lebih Kalori"
                kal_val = (
                    f"{fmt_int(kuota['sisa_kal'])} kkal"
                    if kuota["sisa_kal"] >= 0
                    else f"+{fmt_int(abs(kuota['sisa_kal']))} kkal"
                )
                pro_lbl = "Sisa Protein" if kuota["sisa_pro"] >= 0 else "Protein Tercapai"
                pro_val = (
                    f"{fmt_dec(kuota['sisa_pro'])} g"
                    if kuota["sisa_pro"] >= 0
                    else f"+{fmt_dec(abs(kuota['sisa_pro']))} g"
                )
                render_kpi_grid(
                    [
                        {"label": "Latihan", "value": progres_txt},
                        {"label": kal_lbl, "value": kal_val},
                        {"label": pro_lbl, "value": pro_val},
                        {"label": "Air Putih", "value": f"{fmt_int(water_ml)} ml"},
                    ],
                    cols_desktop=4,
                )

                if kuota["sisa_kal"] < 0:
                    st.warning(f"Asupan hari ini melewati target sebesar {fmt_int(abs(kuota['sisa_kal']))} kkal.")

                rasio_kal = min(max(kuota["terpakai_kal"] / max(kuota["target_kal"], 1.0), 0.0), 1.0)
                st.progress(rasio_kal, text=f"Kalori: {fmt_int(kuota['terpakai_kal'])} / {fmt_int(kuota['target_kal'])} kkal")
                st.caption(
                    f"Protein: {fmt_dec(kuota['terpakai_pro'])} / {fmt_dec(kuota['target_pro'])} g  |  "
                    f"Karbo: {fmt_dec(kuota['terpakai_kar'])} / {fmt_dec(kuota['target_kar'])} g  |  "
                    f"Lemak: {fmt_dec(kuota['terpakai_lem'])} / {fmt_dec(kuota['target_lem'])} g"
                )

                rasio_air = min(max(water_ml / WATER_TARGET_ML, 0.0), 1.0)
                st.progress(rasio_air, text=f"Air Putih: {fmt_int(water_ml)} / 2.000 ml")

                col_water, col_food_btn = st.columns([6.5, 3.5], vertical_alignment="center")
                with col_water:
                    render_water_buttons("rencana", "Reset Air")
                with col_food_btn:
                    _render_popover_tambah_makanan("rencana")

                with st.expander("+ Tambah Makanan Baru", expanded=False):
                    _render_form_custom_food("rencana", show_list=False)

                log_makan = st.session_state["daily_intake_log"]
                if log_makan:
                    st.divider()
                    st.markdown(f"**Riwayat Makan Hari Ini ({len(log_makan)} item)**")
                    for idx, item in enumerate(log_makan):
                        c_txt, c_del = st.columns([7.4, 2.6])
                        if "jumlah_satuan" in item and "satuan" in item:
                            takaran_txt = f"{fmt_dec(item['jumlah_satuan'])} {item['satuan']}"
                        else:
                            takaran_txt = f"{fmt_dec(item.get('porsi', 1))}x"
                        c_txt.caption(
                            f"**{item.get('nama_makanan', '-')}** ({takaran_txt}) | "
                            f"{fmt_int(item.get('kalori_kkal', 0))} kkal, {fmt_dec(item.get('protein_g', 0))} g P"
                        )
                        if c_del.button("Hapus", width="stretch", key=f"del_log_{idx}", help="Hapus item ini"):
                            st.session_state["daily_intake_log"].pop(idx)
                            st.rerun()

                    if st.button("Reset log makan", width="stretch", key="btn_reset_makan"):
                        st.session_state["daily_intake_log"] = []
                        st.rerun()
                else:
                    st.caption("Belum ada makanan dicatat hari ini.")

            # 2. Checklist Sesi Aktif & Mode Berhalangan / Kurang Fit
            with st.container(border=True):
                st.markdown("**Checklist Sesi Aktif**")
                jadwal = st.session_state.get("workout_schedule_4w")
                dur_info_hi = hitung_durasi_jadwal(_profil_aman().get("estimasi_minggu"))
                if not jadwal:
                    if dur_info_hi["melebihi_batas"]:
                        st.warning(PESAN_BATAS_DURASI)
                    else:
                        st.caption("Belum ada jadwal latihan. Susun jadwal agar checklist harian terisi.")
                        if st.button("Susun Jadwal Otomatis", type="primary", width="stretch", key="btn_auto_schedule_today"):
                            ok, msg_j = _susun_jadwal_ke_state()
                            if ok:
                                st.toast(msg_j)
                                st.rerun()
                            else:
                                st.error(msg_j)
                    sesi_aktif = None
                    todos = []
                else:
                    tgl_mulai_r = _profil_aman().get("tanggal_mulai")
                    status_tag_map = {
                        "berhalangan": " [Berhalangan]",
                        "pemulihan_ringan": " [Pemulihan Ringan]",
                    }
                    session_labels = {
                        _session_key(s): (
                            f"{_session_key(s)} "
                            f"({format_tanggal_id(hitung_tanggal_sesi(tgl_mulai_r, s['minggu'], s['hari']))})"
                            f"{status_tag_map.get(s.get('status', ''), '')}"
                        )
                        for s in jadwal
                    }
                    minggu_tersedia = sorted({s["minggu"] for s in jadwal})
                    if "todo_week_filter" not in st.session_state or st.session_state["todo_week_filter"] not in minggu_tersedia:
                        st.session_state["todo_week_filter"] = sesi_obj_awal["minggu"]
                    minggu_terpilih = st.selectbox(
                        "Minggu",
                        options=minggu_tersedia,
                        format_func=lambda m: f"Minggu {m}",
                        key="todo_week_filter",
                    )
                    opsi_sesi_minggu = [_session_key(s) for s in jadwal if s["minggu"] == minggu_terpilih]
                    if st.session_state.get("todo_session_select") not in opsi_sesi_minggu:
                        st.session_state["todo_session_select"] = opsi_sesi_minggu[0]
                    sesi_terpilih_lbl = st.selectbox(
                        "Sesi aktif",
                        options=opsi_sesi_minggu,
                        format_func=lambda k: session_labels.get(k, k),
                        key="todo_session_select",
                    )
                    idx_s = opsi_sesi.index(sesi_terpilih_lbl)
                    sesi_aktif = jadwal[idx_s]
                    todos = _get_or_init_session_todos(sesi_aktif)
                    st_sesi_now = sesi_aktif.get("status", "normal")
                    tgl_aktif_lbl = format_tanggal_id(
                        hitung_tanggal_sesi(tgl_mulai_r, sesi_aktif["minggu"], sesi_aktif["hari"])
                    )
                    badge_aktif = ""
                    if st_sesi_now == "berhalangan":
                        badge_aktif = "<span class='fit-badge-red'>[Berhalangan]</span>"
                    elif st_sesi_now == "pemulihan_ringan":
                        badge_aktif = "<span class='fit-badge-amber'>[Pemulihan Ringan]</span>"
                    st.markdown(
                        f"<p style='font-size:0.84rem;color:#475569;margin:0 0 0.45rem 0;'>"
                        f"Estimasi tanggal: <b>{html.escape(tgl_aktif_lbl)}</b>{badge_aktif}</p>",
                        unsafe_allow_html=True,
                    )

                    if st_sesi_now == "berhalangan":
                        st.error(sesi_aktif.get("catatan_status") or "Sesi ditandai berhalangan.")
                    elif st_sesi_now == "pemulihan_ringan":
                        st.warning(sesi_aktif.get("catatan_status") or "Sesi diringankan.")

                    semua_gerakan_selesai = sesi_gerakan_selesai(todos)
                    if st_sesi_now in ("berhalangan", "pemulihan_ringan"):
                        if st.button("Batalkan Status (Undo)", type="primary", width="stretch", key="btn_undo_status"):
                            if _pulihkan_snapshot_sesi(jadwal, idx_s, sesi_terpilih_lbl):
                                st.toast(f"Status {sesi_terpilih_lbl} dikembalikan ke kondisi semula.")
                                st.rerun()
                    else:
                        b_col1, b_col2 = st.columns(2)
                        if b_col1.button(
                            "Berhalangan",
                            width="stretch",
                            key="btn_skip_berhalangan",
                            disabled=semua_gerakan_selesai,
                        ):
                            _simpan_snapshot_sesi(sesi_terpilih_lbl, sesi_aktif, todos)
                            jadwal_baru, pesan_adj = sesuaikan_jadwal_halangan(jadwal, idx_s, "berhalangan")
                            st.session_state["workout_schedule_4w"] = jadwal_baru
                            st.session_state["todos_by_session"][sesi_terpilih_lbl] = []
                            if idx_s == 0:
                                st.session_state["daily_todos"] = []
                            st.toast(pesan_adj)
                            st.rerun()
                        if b_col2.button(
                            "Kurang Fit / Ringankan Sesi",
                            width="stretch",
                            key="btn_skip_ringan",
                            disabled=semua_gerakan_selesai,
                        ):
                            _simpan_snapshot_sesi(sesi_terpilih_lbl, sesi_aktif, todos)
                            jadwal_baru, pesan_adj = sesuaikan_jadwal_halangan(jadwal, idx_s, "ringan")
                            st.session_state["workout_schedule_4w"] = jadwal_baru
                            st.session_state["todos_by_session"][sesi_terpilih_lbl] = _muat_todo_dari_sesi(jadwal_baru[idx_s])
                            if idx_s == 0:
                                st.session_state["daily_todos"] = st.session_state["todos_by_session"][sesi_terpilih_lbl]
                            st.toast(pesan_adj)
                            st.rerun()
                        if semua_gerakan_selesai:
                            st.caption("Seluruh gerakan pada sesi ini telah selesai sehingga status sesi terkunci.")

                    if st_sesi_now == "berhalangan":
                        st.info("Checklist latihan dikunci karena sesi ini ditandai Berhalangan. Klik 'Batalkan Status (Undo)' jika ingin mengaktifkannya kembali.")
                    else:
                        selesai_cnt = sum(1 for t in todos if t.get("done"))
                        pct_done = round(selesai_cnt / max(len(todos), 1) * 100)
                        st.progress(selesai_cnt / max(len(todos), 1), text=f"Progres: {selesai_cnt}/{len(todos)} ({pct_done}%)")
                        daftar_gerakan = sesi_aktif.get("daftar_gerakan", [])
                        for idx, todo in enumerate(todos):
                            todo_id = todo.get("id", idx)
                            is_nutrisi = str(todo_id).startswith("todo_nutrisi_")
                            video_url = (
                                str(daftar_gerakan[idx].get("video_url") or "").strip()
                                if not is_nutrisi and idx < len(daftar_gerakan)
                                else ""
                            )
                            target_col = st
                            if video_url:
                                target_col, c_vid = st.columns([7.8, 2.2], vertical_alignment="center")
                                c_vid.link_button("Tonton Video", video_url, width="stretch")
                            target_col.checkbox(
                                todo["task"],
                                value=bool(todo.get("done", False)),
                                key=f"chk_{sesi_terpilih_lbl}_{todo_id}",
                                on_change=_toggle_todo,
                                args=(sesi_terpilih_lbl, idx),
                            )

            # 3. Evaluasi Harian On-Demand (Dipicu Tombol) & Analitis
            with st.container(border=True):
                st.markdown("**Evaluasi Harian (Analitis)**")
                if st.button("Hasilkan Evaluasi Hari Ini", type="primary", width="stretch", key="btn_generate_daily_eval"):
                    if not st.session_state["daily_intake_log"] or water_ml == 0:
                        st.session_state["daily_eval_confirm_empty"] = True
                    else:
                        st.session_state["daily_eval_confirm_empty"] = False
                        prof_eval = _profil_aman()
                        makro_eval = st.session_state.get("macro_target") or _hitung_baseline_makro(prof_eval)
                        st.session_state["daily_evaluation_result"] = buat_evaluasi_harian_analitis(
                            profil=prof_eval,
                            makro=makro_eval,
                            kuota=kuota,
                            water_ml=water_ml,
                            sesi_aktif=sesi_aktif,
                            todos=todos,
                            water_target_ml=WATER_TARGET_ML,
                        )

                if st.session_state.get("daily_eval_confirm_empty", False):
                    with st.container(border=True):
                        st.warning(
                            "Catatan makanan hari ini masih kosong atau air putih masih 0 ml. "
                            "Ingin mencatat asupan dulu atau tetap lanjutkan evaluasi?"
                        )
                        evc1, evc2 = st.columns(2)
                        if evc1.button("Catat dulu", width="stretch", key="btn_eval_log_first"):
                            st.session_state["daily_eval_confirm_empty"] = False
                            st.rerun()
                        if evc2.button("Memang tidak makan/minum hari ini", type="primary", width="stretch", key="btn_eval_confirm_empty"):
                            st.session_state["daily_eval_confirm_empty"] = False
                            prof_eval = _profil_aman()
                            makro_eval = st.session_state.get("macro_target") or _hitung_baseline_makro(prof_eval)
                            st.session_state["daily_evaluation_result"] = buat_evaluasi_harian_analitis(
                                profil=prof_eval,
                                makro=makro_eval,
                                kuota=kuota,
                                water_ml=water_ml,
                                sesi_aktif=sesi_aktif,
                                todos=todos,
                                water_target_ml=WATER_TARGET_ML,
                                konfirmasi_kosong=True,
                            )
                            st.rerun()

                eval_res = st.session_state.get("daily_evaluation_result")
                if not eval_res:
                    st.caption(
                        "Klik **Hasilkan Evaluasi Hari Ini** di atas untuk melihat analisis gerakan belum selesai, "
                        "neraca energi/hidrasi, dan langkah konkret besok."
                    )
                else:
                    st.markdown(
                        f"1. **Analisis Latihan:** {eval_res['analisis_latihan']}\n"
                        f"2. **Neraca Energi & Hidrasi:** {eval_res['neraca_energi']}\n"
                        f"3. **Langkah Konkret Besok:** {eval_res['langkah_besok']}"
                    )

        with tab_jadwal_4w:
            jadwal = st.session_state.get("workout_schedule_4w")
            prof_j = _profil_aman()
            dur_info_j = hitung_durasi_jadwal(prof_j.get("estimasi_minggu"))
            est_txt = (
                f"Estimasi total program: **{fmt_dec(prof_j['estimasi_minggu'])} minggu**."
                if prof_j.get("estimasi_minggu")
                else "Mode: **Program Berkelanjutan (Maintenance)**."
            )
            st.caption(
                f"Menampilkan jadwal **{dur_info_j['label']}** sesuai hari luang ({', '.join(prof_j['hari_luang'])}). "
                + est_txt
            )

            if dur_info_j["melebihi_batas"] and not jadwal:
                st.warning(PESAN_BATAS_DURASI)
            elif not jadwal:
                st.info("Belum ada jadwal latihan tersusun. Klik tombol di bawah untuk membuat jadwal sesuai profil Anda.")
                if st.button("Susun Jadwal Otomatis", type="primary", width="stretch", key="btn_auto_schedule"):
                    ok, msg_j = _susun_jadwal_ke_state()
                    if ok:
                        st.toast(msg_j)
                        st.rerun()
                    else:
                        st.error(msg_j)
            else:
                if dur_info_j["melebihi_batas"]:
                    st.warning(PESAN_BATAS_DURASI)
                semua_minggu = sorted({sesi["minggu"] for sesi in jadwal})
                total_minggu_j = max(semua_minggu)
                sesi_aktif_unduh = jadwal[_cari_sesi_aktif_index(jadwal)]
                blok_aktif = (sesi_aktif_unduh["minggu"] - 1) // 4
                blok_start = blok_aktif * 4 + 1

                jumlah_blok = math.ceil(total_minggu_j / 4)
                opsi_periode = [
                    f"Bulan {b + 1} (Minggu {b * 4 + 1}–{min((b + 1) * 4, total_minggu_j)})"
                    for b in range(jumlah_blok)
                ]
                opsi_semua_lbl = f"Semua ({total_minggu_j} Minggu)"
                opsi_periode.append(opsi_semua_lbl)
                if st.session_state.get("jadwal_period_filter") not in opsi_periode:
                    st.session_state["jadwal_period_filter"] = opsi_periode[min(blok_aktif, len(opsi_periode) - 1)]

                periode_terpilih = st.selectbox(
                    "Tampilkan Periode",
                    options=opsi_periode,
                    key="jadwal_period_filter",
                )
                if periode_terpilih == opsi_semua_lbl:
                    minggu_tampil = semua_minggu
                else:
                    idx_blok = opsi_periode.index(periode_terpilih)
                    m_awal = idx_blok * 4 + 1
                    minggu_tampil = [m for m in semua_minggu if m_awal <= m < m_awal + 4]

                opsi_unduh = ["Hari Ini", "Minggu Ini", "Bulan Aktif (4 Minggu)", opsi_semua_lbl]
                if st.session_state.get("jadwal_export_range") not in opsi_unduh:
                    st.session_state["jadwal_export_range"] = opsi_unduh[2]
                rentang_unduh = st.radio(
                    "Rentang Unduh Jadwal",
                    options=opsi_unduh,
                    index=2,
                    horizontal=True,
                    key="jadwal_export_range",
                )
                if rentang_unduh == "Hari Ini":
                    jadwal_unduh = [sesi_aktif_unduh]
                elif rentang_unduh == "Minggu Ini":
                    jadwal_unduh = [s for s in jadwal if s["minggu"] == sesi_aktif_unduh["minggu"]]
                elif rentang_unduh == "Bulan Aktif (4 Minggu)":
                    jadwal_unduh = [s for s in jadwal if blok_start <= s["minggu"] < blok_start + 4]
                else:
                    jadwal_unduh = jadwal

                dl1, dl2 = st.columns(2)
                dl1.download_button(
                    "Unduh Jadwal (HTML / PDF)",
                    data=_buat_jadwal_html(jadwal_unduh, prof_j),
                    file_name="rencana_latihan_fitpulse.html",
                    mime="text/html",
                    width="stretch",
                )
                dl2.download_button(
                    "Unduh Jadwal (.csv)",
                    data=_buat_jadwal_csv(jadwal_unduh, prof_j),
                    file_name="rencana_latihan_fitpulse.csv",
                    mime="text/csv",
                    width="stretch",
                )
                for idx_m, minggu_ke in enumerate(minggu_tampil):
                    sesi_minggu = [s for s in jadwal if s["minggu"] == minggu_ke]
                    with st.expander(f"Minggu {minggu_ke}", expanded=(idx_m == 0)):
                        for sesi in sesi_minggu:
                            st_kode = sesi.get("status", "")
                            if st_kode == "berhalangan":
                                badge_html = "<span class='fit-badge-red'>[Berhalangan]</span>"
                            elif st_kode == "pemulihan_ringan":
                                badge_html = "<span class='fit-badge-amber'>[Pemulihan Ringan]</span>"
                            else:
                                badge_html = ""
                            tgl_sesi_lbl = format_tanggal_id(
                                hitung_tanggal_sesi(prof_j.get("tanggal_mulai"), sesi["minggu"], sesi["hari"])
                            )
                            st.markdown(
                                f"**{html.escape(str(sesi['hari']))}** — {html.escape(tgl_sesi_lbl)} "
                                f"({html.escape(str(sesi.get('fokus', '')))}){badge_html}",
                                unsafe_allow_html=True,
                            )
                            if sesi.get("catatan_status"):
                                st.caption(sesi["catatan_status"])
                            df_sesi = pd.DataFrame(sesi.get("daftar_gerakan", []))
                            if not df_sesi.empty:
                                kolom_tampil = [
                                    c
                                    for c in ["gerakan", "kelompok_otot", "set", "repetisi", "istirahat_detik"]
                                    if c in df_sesi.columns
                                ]
                                col_cfg = {}
                                if (
                                    "video_url" in df_sesi.columns
                                    and df_sesi["video_url"].fillna("").astype(str).str.strip().ne("").any()
                                ):
                                    kolom_tampil.append("video_url")
                                    col_cfg["video_url"] = st.column_config.LinkColumn(
                                        "Video Tutorial", display_text="Tonton Video"
                                    )
                                st.dataframe(
                                    df_sesi[kolom_tampil],
                                    width="stretch",
                                    hide_index=True,
                                    column_config=col_cfg or None,
                                )

        with tab_evaluasi_total:
            prof_tot = _profil_aman()
            makro_tot = st.session_state.get("macro_target") or _hitung_baseline_makro(prof_tot)
            hist_list = st.session_state.get("progress_history") or []
            ev_tot = hitung_evaluasi_total(prof_tot, makro_tot, hist_list)

            with st.container(border=True):
                st.markdown("**Check-in Progres Berkala**")
                st.caption("Catat berat badan terkini secara berkala untuk membandingkan laju aktual terhadap rencana di Profil.")
                with st.form("form_checkin_bb", clear_on_submit=True):
                    fc1, fc2 = st.columns(2)
                    tgl_ci = fc1.date_input("Tanggal Check-in", value=date.today(), key="ci_tgl")
                    bb_ci = fc2.number_input(
                        "Berat Badan Saat Ini (kg)",
                        min_value=30.0,
                        max_value=250.0,
                        value=float(ev_tot["berat_terkini_kg"]),
                        step=0.1,
                        key="ci_bb",
                    )
                    cat_ci = st.text_input(
                        "Catatan Progres (opsional)",
                        placeholder="Contoh: lingkar pinggang mengecil, stamina lari meningkat",
                        key="ci_catatan",
                    )
                    if st.form_submit_button("Simpan Check-in Progres", type="primary", width="stretch"):
                        st.session_state["progress_history"].append({
                            "tanggal": tgl_ci.isoformat(),
                            "berat_kg": round(float(bb_ci), 1),
                            "catatan": cat_ci.strip(),
                        })
                        st.toast(f"Check-in {fmt_dec(bb_ci)} kg ({tgl_ci.isoformat()}) tersimpan.")
                        st.rerun()

            laju_akt_txt = (
                f"{fmt_dec(ev_tot['laju_aktual_mingguan'], 2, signed=True)} kg/mgg"
                if ev_tot["laju_aktual_mingguan"] is not None
                else "Butuh >= 2 tanggal"
            )
            render_kpi_grid(
                [
                    {
                        "label": "Perubahan Berat Badan",
                        "value": f"{fmt_dec(ev_tot['perubahan_kg'], 1, signed=True)} kg",
                        "sub": f"Awal {fmt_dec(ev_tot['berat_awal_kg'])} kg -> Kini {fmt_dec(ev_tot['berat_terkini_kg'])} kg",
                    },
                    {
                        "label": "Pencapaian Target",
                        "value": ev_tot["pencapaian_label"],
                        "sub": f"Target Profil: {fmt_dec(ev_tot['target_bb_kg'])} kg",
                    },
                    {
                        "label": "Laju Mingguan (Aktual vs Rencana)",
                        "value": laju_akt_txt,
                        "sub": f"Rencana: {fmt_dec(ev_tot['laju_rencana_mingguan'], 2, signed=True)} kg/mgg",
                    },
                ],
                cols_desktop=3,
            )

            st.plotly_chart(
                buat_grafik_progres_berat(
                    ev_tot["riwayat_terurut"],
                    ev_tot["berat_awal_kg"],
                    ev_tot["target_bb_kg"],
                ),
                width="stretch",
                config={"displayModeBar": False},
            )

            if hist_list:
                with st.container(border=True):
                    st.markdown(f"**Riwayat Check-in ({len(hist_list)} entri)**")
                    for idx, entry in enumerate(hist_list):
                        hc1, hc2 = st.columns([7.8, 2.2])
                        cat_str = f" — {entry['catatan']}" if entry.get("catatan") else ""
                        hc1.caption(f"**{entry.get('tanggal', '-')}**: {fmt_dec(entry.get('berat_kg', 0))} kg{cat_str}")
                        if hc2.button("Hapus", width="stretch", key=f"del_ci_{idx}"):
                            st.session_state["progress_history"].pop(idx)
                            st.rerun()


# Menu 3: Simulator Proyeksi Berat Badan & Kalori (100% Pure Sandbox)
elif halaman_aktif == "Simulator":
    st.subheader("Simulator Proyeksi Berat Badan & Kalori")
    if not st.session_state.get("onboarding_completed", False):
        _render_empty_profile_state("Simulator", "simulator")
    else:
        st.caption(
            "Simulasikan skenario durasi, asupan kalori, dan jadwal latihan (mode eksperimen murni "
            "tanpa mengubah target harian maupun jadwal utama di Profil)."
        )

        profil = _profil_aman()
        sim_berat_awal = float(profil["berat_kg"])
        sim_target_bb = float(profil["target_bb_kg"])
        sim_akt_kode = profil["tingkat_aktivitas"]
        sim_akt_label = AKTIVITAS_REVERSE_MAP.get(sim_akt_kode, "Sedang")

        with st.container(border=True):
            st.markdown("**Parameter Profil Aktif (Sumber: Profil)**")
            st.caption(
                f"BB Kini: **{fmt_dec(sim_berat_awal)} kg**  |  "
                f"Target BB: **{fmt_dec(sim_target_bb)} kg**  |  "
                f"Aktivitas Harian: **{sim_akt_label}**  |  "
                f"Pengalaman: **{profil['level']}**"
            )

            st.divider()
            st.markdown("**Skenario Asupan, Durasi & Latihan**")
            sim_durasi_mgg = st.number_input(
                "Durasi Simulasi (minggu)",
                min_value=2,
                max_value=52,
                step=1,
                key="sim_durasi_minggu",
            )
            sim_kalori = st.slider(
                "Asupan Kalori (kkal/hari)",
                min_value=1000,
                max_value=4500,
                step=50,
                key="tab2_cal_slider",
            )
            sl1, sl2 = st.columns(2)
            sim_durasi = sl1.slider("Durasi / Sesi (menit)", min_value=0, max_value=120, step=5, key="sim_durasi_sesi")
            sim_frek = sl2.slider("Frekuensi (hari/minggu)", min_value=0, max_value=7, step=1, key="sim_frek")

            sr1, sr2 = st.columns(2, vertical_alignment="bottom")
            sim_intensitas = sr1.selectbox("Intensitas Latihan", list(INTENSITAS_MET_MAP.keys()), key="sim_intensitas")
            sr2.button("Reset ke Profil Asli", width="stretch", key="btn_sim_reset", on_click=_reset_simulator_to_profile)

        kal_sesi_gross = hitung_kalori_olahraga(INTENSITAS_MET_MAP[sim_intensitas], sim_berat_awal, sim_durasi, net=False)
        kal_sesi_net = hitung_kalori_olahraga(INTENSITAS_MET_MAP[sim_intensitas], sim_berat_awal, sim_durasi, net=True)
        kal_olahraga_harian = (kal_sesi_net * sim_frek) / 7.0

        sim_makro = hitung_bmr_tdee_makro(
            berat_kg=sim_berat_awal,
            tinggi_cm=profil["tinggi_cm"],
            usia=profil["usia"],
            jenis_kelamin=profil["jenis_kelamin"],
            tingkat_aktivitas=sim_akt_kode,
            target_bb_kg=sim_target_bb,
            durasi_minggu=sim_durasi_mgg,
            kalori_olahraga_harian=kal_olahraga_harian,
            tujuan_bb=profil["tujuan_bb"],
            level=profil["level"],
        )
        sim_proyeksi = simulasi_proyeksi_bb(
            berat_awal_kg=sim_berat_awal,
            target_bb_kg=sim_target_bb,
            tdee_kkal=sim_makro["tdee_kkal"],
            target_kalori_kkal=float(sim_kalori),
            durasi_minggu=max(int(sim_durasi_mgg), 4),
        )
        sim_df = pd.DataFrame(sim_proyeksi["proyeksi"])
        sim_p, sim_k, sim_l = hitung_pembagian_makro(
            sim_berat_awal,
            float(sim_kalori),
            tujuan_bb=profil["tujuan_bb"],
            tingkat_aktivitas=sim_akt_kode,
            level=profil["level"],
            tinggi_cm=profil["tinggi_cm"],
        )

        defisit_sim = sim_makro["tdee_kkal"] - sim_kalori
        surplus_sim = sim_kalori - sim_makro["tdee_kkal"]
        laju_mingguan = sim_proyeksi["perubahan_mingguan_kg"]
        selisih_bb = sim_target_bb - sim_berat_awal
        if abs(selisih_bb) < 0.1:
            est_waktu_txt = "Maintenance (Seimbang)" if abs(surplus_sim) <= 150 else f"Tren {fmt_dec(laju_mingguan, 2, signed=True)} kg/mgg"
        elif laju_mingguan == 0 or (selisih_bb * laju_mingguan) <= 0:
            est_waktu_txt = "Tidak tercapai"
        else:
            est_waktu_txt = f"{fmt_dec(abs(selisih_bb / laju_mingguan))} minggu"

        st.markdown(
            f"""
            <div class="fit-hero-card" role="region" aria-label="Hasil Proyeksi Simulasi">
              <div class="fit-hero-grid">
                <div class="fit-cell">
                  <p class="fit-cell-label">Estimasi Waktu Target (Estimasi Sederhana)</p>
                  <p class="fit-cell-val-accent">{html.escape(est_waktu_txt)}</p>
                </div>
                <div class="fit-cell">
                  <p class="fit-cell-label">Laju Perubahan BB</p>
                  <p class="fit-cell-val">{fmt_dec(laju_mingguan, 2, signed=True)} kg/minggu</p>
                </div>
                <div class="fit-cell">
                  <p class="fit-cell-label">TDEE Aktif</p>
                  <p class="fit-cell-val">{fmt_int(sim_makro['tdee_kkal'])} kkal/hari</p>
                </div>
                <div class="fit-cell">
                  <p class="fit-cell-label">Estimasi Energi / Sesi</p>
                  <p class="fit-cell-val">{fmt_int(kal_sesi_gross)} kkal</p>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        alasan_blokir: list[str] = []
        min_kal_ref = batas_kalori_minimum(profil["jenis_kelamin"])
        if sim_kalori < min_kal_ref:
            alasan_blokir.append(
                f"Asupan simulasi ({fmt_int(sim_kalori)} kkal/hari) berada di bawah batas minimum referensi umum "
                f"untuk {profil['jenis_kelamin']} ({fmt_int(min_kal_ref)} kkal/hari; referensi 1.200 kkal Wanita / "
                "1.500 kkal Pria). Kebutuhan aman tetap bersifat individual—naikkan asupan simulasi agar kebutuhan gizi tercukupi."
            )
        if defisit_sim > 1000:
            alasan_blokir.append(
                f"Defisit kalori simulasi mencapai {fmt_int(defisit_sim)} kkal/hari (melebihi batas referensi 1.000 kkal/hari)."
            )
        if sim_target_bb < sim_berat_awal - 0.05 and sim_kalori >= sim_makro["tdee_kkal"]:
            alasan_blokir.append(
                "Arah target belum sesuai: target berat badan lebih rendah dari berat awal, namun kalori simulasi masih sama atau di atas kebutuhan harian (TDEE)."
            )
        if sim_target_bb > sim_berat_awal + 0.05 and sim_kalori <= sim_makro["tdee_kkal"]:
            alasan_blokir.append(
                "Arah target belum sesuai: target berat badan lebih tinggi dari berat awal, namun kalori simulasi masih sama atau di bawah kebutuhan harian (TDEE)."
            )

        for err_msg in alasan_blokir:
            st.error(err_msg)

        if surplus_sim > 750:
            st.warning(
                f"Surplus kalori ({fmt_int(surplus_sim)} kkal/hari) melebihi +750 kkal/hari sehingga berisiko menambah lemak berlebih."
            )
        if abs(laju_mingguan) > 1.0:
            st.warning(
                f"Laju perubahan berat badan ({fmt_dec(laju_mingguan, 2, signed=True)} kg/minggu) melebihi 1 kg/minggu."
            )

        st.plotly_chart(buat_grafik_proyeksi_bb(sim_df, sim_target_bb), width="stretch", config={"displayModeBar": False})
        st.caption(
            "Simulasi menggunakan pendekatan linear sederhana (7.700 kkal/kg). "
            "Hasil aktual dapat berbeda karena adaptasi metabolik, komposisi tubuh, dan konsistensi."
        )
        st.caption(
            "Coach FIT bersifat edukatif berbasis estimasi, bukan saran medis. Rekomendasi penurunan berat badan otomatis "
            "tidak ditujukan bagi remaja <18 tahun, ibu hamil/menyusui, atau pengguna dengan kondisi medis khusus maupun gangguan makan."
        )
        st.plotly_chart(buat_grafik_donat_makro(sim_p, sim_k, sim_l), width="stretch", config={"displayModeBar": False})

        with st.container(border=True):
            st.markdown("**Rekomendasi Gerakan untuk Sesi Simulasi**")
            rek = rekomendasikan_gerakan_sesi(
                durasi_menit=sim_durasi,
                intensitas=sim_intensitas,
                level=profil["level"],
                tingkat_aktivitas=sim_akt_kode,
                fokus_otot=profil["fokus_otot"],
            )
            gerakan_list = rek.get("gerakan", [])
            if not gerakan_list:
                st.info("Durasi sesi saat ini 0 menit. Naikkan durasi latihan di atas untuk melihat daftar gerakan.")
            else:
                st.caption(
                    f"Intensitas {rek['label_met']} | {len(gerakan_list)} gerakan disarankan "
                    f"({profil['level']} • fokus {', '.join(profil['fokus_otot'])})."
                )
                df_rek = pd.DataFrame(gerakan_list)
                kol_rek = ["gerakan", "kelompok_otot", "nilai_met", "set_x_rep", "istirahat_detik"]
                rename_rek = {
                    "gerakan": "Gerakan",
                    "kelompok_otot": "Kelompok Otot",
                    "nilai_met": "MET",
                    "set_x_rep": "Set x Rep",
                    "istirahat_detik": "Istirahat (dtk)",
                    "video_url": "Video Tutorial",
                }
                cfg_rek = {
                    "MET": st.column_config.NumberColumn("MET", format="%.1f"),
                }
                if "video_url" in df_rek.columns and df_rek["video_url"].fillna("").astype(str).str.strip().ne("").any():
                    kol_rek.append("video_url")
                    cfg_rek["video_url"] = st.column_config.LinkColumn("Video Tutorial", display_text="Tonton Video")

                st.dataframe(
                    df_rek[kol_rek].rename(columns=rename_rek),
                    width="stretch",
                    hide_index=True,
                    column_config=cfg_rek,
                )


# Menu 4: Katalog (Database Makanan & Katalog Gerakan)
elif halaman_aktif == "Katalog":
    st.subheader("Katalog Makanan & Gerakan")
    tab_makanan, tab_gerakan = st.tabs(["Database Makanan", "Katalog Gerakan"])

    with tab_makanan:
        df_makanan = _opsi_makanan_lengkap()
        if df_makanan.empty:
            st.info("Database makanan belum tersedia.")
        else:
            df_makanan = df_makanan.copy()
            df_makanan["kategori_label"] = df_makanan["kategori"].map(
                lambda x: KATEGORI_MAKANAN_MAP.get(str(x).lower().strip(), str(x).title())
            )

            f1, f2 = st.columns(2)
            cari_makanan = f1.text_input("Cari makanan", placeholder="Contoh: nasi putih, ayam panggang, tempe...")
            daftar_kategori = list(KATEGORI_MAKANAN_MAP.values())
            pilih_kategori = f2.multiselect(
                "Filter Kategori",
                options=daftar_kategori,
                default=[],
                placeholder="Semua kategori",
            )
            urut_protein = st.toggle("Urutkan rasio protein tertinggi", value=False)

            df_view = df_makanan.copy()
            if pilih_kategori:
                df_view = df_view[df_view["kategori_label"].isin(pilih_kategori)]
            if cari_makanan.strip():
                df_view = df_view[
                    df_view["nama_makanan"].str.contains(cari_makanan.strip(), case=False, na=False)
                ]

            if df_view.empty:
                st.info("Tidak ada makanan yang cocok dengan pencarian atau filter. Kosongkan filter untuk melihat semua menu.")
            else:
                ukuran_std = df_view["porsi_standar"].map(lambda x: parse_ukuran_porsi(str(x))[0]).replace(0, pd.NA)
                df_view["rasio_protein_100g"] = (df_view["protein_g"] / ukuran_std * 100.0).fillna(0.0).round(2)

                if urut_protein:
                    df_view = df_view.sort_values("rasio_protein_100g", ascending=False)

                kolom_tampil = [
                    "nama_makanan",
                    "kategori_label",
                    "porsi_standar",
                    "kalori_kkal",
                    "protein_g",
                    "karbo_g",
                    "lemak_g",
                ]
                rename_map = {
                    "nama_makanan": "Nama Makanan",
                    "kategori_label": "Kategori",
                    "porsi_standar": "Porsi Standar",
                    "kalori_kkal": "Kalori (kkal)",
                    "protein_g": "Protein (g)",
                    "karbo_g": "Karbo (g)",
                    "lemak_g": "Lemak (g)",
                    "rasio_protein_100g": "Protein / 100 g (ml)",
                }
                if urut_protein:
                    kolom_tampil.append("rasio_protein_100g")

                st.caption(f"Menampilkan {len(df_view)} dari {len(df_makanan)} menu makanan & minuman")
                st.dataframe(
                    df_view[kolom_tampil].rename(columns=rename_map),
                    width="stretch",
                    hide_index=True,
                )

                with st.expander("Tambah Makanan / Minuman Kustom", expanded=False):
                    _render_form_custom_food("katalog", show_list=True)

                metrik_opsi = _metrik_nutrisi_tersedia(df_makanan)
                label_metrik_pilih = st.selectbox(
                    "Urutkan Top 10 berdasarkan",
                    options=list(metrik_opsi.keys()),
                    key="db_top10_metrik",
                )
                kolom_metrik, satuan_metrik = metrik_opsi[label_metrik_pilih]

                is_minuman = df_view["kategori"].str.lower().str.strip() == "minuman"
                df_makan_saja = df_view[~is_minuman]
                df_minum_saja = df_view[is_minuman]

                tab_makan, tab_minum = st.tabs(["Top 10 Makanan (per 100 g)", "Top 10 Minuman (per 100 ml)"])
                with tab_makan:
                    if df_makan_saja.empty:
                        st.info("Tidak ada item makanan pada filter saat ini.")
                    else:
                        st.plotly_chart(
                            buat_grafik_eksplorasi_makanan(df_makan_saja, kolom_metrik, label_metrik_pilih, satuan_metrik, "g"),
                            width="stretch",
                            config={"displayModeBar": False},
                        )
                with tab_minum:
                    if df_minum_saja.empty:
                        st.info("Tidak ada item minuman pada filter saat ini.")
                    else:
                        st.plotly_chart(
                            buat_grafik_eksplorasi_makanan(df_minum_saja, kolom_metrik, label_metrik_pilih, satuan_metrik, "ml"),
                            width="stretch",
                            config={"displayModeBar": False},
                        )

    with tab_gerakan:
        df_latihan = pd.DataFrame(load_exercises())
        if df_latihan.empty:
            st.info("Database gerakan belum tersedia.")
        else:
            otot_opsi = sorted(df_latihan["kelompok_otot"].dropna().unique().tolist())
            level_opsi = [lvl for lvl in ["Pemula", "Menengah", "Lanjutan"] if lvl in df_latihan["level"].unique()]
            inten_opsi = sorted(df_latihan["intensitas"].dropna().str.title().unique().tolist())

            g1, g2, g3 = st.columns(3)
            pilih_otot = g1.multiselect("Kelompok Otot", otot_opsi, default=[], placeholder="Semua otot")
            pilih_level = g2.multiselect("Level", level_opsi, default=[], placeholder="Semua level")
            pilih_inten = g3.multiselect("Intensitas", inten_opsi, default=[], placeholder="Semua intensitas")

            df_latihan_view = df_latihan.copy()
            df_latihan_view["intensitas_label"] = df_latihan_view["intensitas"].astype(str).str.title()
            if pilih_otot:
                df_latihan_view = df_latihan_view[df_latihan_view["kelompok_otot"].isin(pilih_otot)]
            if pilih_level:
                df_latihan_view = df_latihan_view[df_latihan_view["level"].isin(pilih_level)]
            if pilih_inten:
                df_latihan_view = df_latihan_view[df_latihan_view["intensitas_label"].isin(pilih_inten)]

            if df_latihan_view.empty:
                st.info("Tidak ada gerakan yang cocok dengan filter yang dipilih. Kosongkan filter untuk melihat semua gerakan.")
            else:
                df_latihan_view["set_x_rep"] = (
                    df_latihan_view["set_default"].astype(str) + " set x " + df_latihan_view["rep_default"].astype(str)
                )
                kolom_gerakan = [
                    "nama_gerakan",
                    "kelompok_otot",
                    "level",
                    "intensitas_label",
                    "nilai_met",
                    "set_x_rep",
                    "istirahat_detik",
                ]
                rename_gerakan = {
                    "nama_gerakan": "Gerakan",
                    "kelompok_otot": "Kelompok Otot",
                    "level": "Level",
                    "intensitas_label": "Intensitas",
                    "nilai_met": "MET",
                    "set_x_rep": "Set x Rep",
                    "istirahat_detik": "Istirahat (dtk)",
                    "video_url": "Video Tutorial",
                }
                col_cfg_ex = {
                    "MET": st.column_config.NumberColumn(
                        "MET",
                        format="%.1f",
                        help="Metabolic Equivalent of Task: kelipatan pembakaran kalori dibanding kondisi istirahat.",
                    ),
                }
                if (
                    "video_url" in df_latihan_view.columns
                    and df_latihan_view["video_url"].fillna("").astype(str).str.strip().ne("").any()
                ):
                    kolom_gerakan.append("video_url")
                    col_cfg_ex["video_url"] = st.column_config.LinkColumn("Video Tutorial", display_text="Tonton Video")

                st.caption(
                    f"Menampilkan {len(df_latihan_view)} dari {len(df_latihan)} gerakan. "
                    "MET: tingkat pembakaran energi dibanding saat duduk diam (1 MET)."
                )
                st.dataframe(
                    df_latihan_view[kolom_gerakan].rename(columns=rename_gerakan),
                    width="stretch",
                    hide_index=True,
                    column_config=col_cfg_ex,
                )

                with st.container(border=True):
                    st.markdown("**Panduan Teknik Lengkap**")
                    gerakan_terpilih = st.selectbox(
                        "Pilih gerakan untuk membaca teknik lengkap",
                        options=df_latihan_view["nama_gerakan"].tolist(),
                        key="ex_detail_select",
                    )
                    detail = df_latihan_view[df_latihan_view["nama_gerakan"] == gerakan_terpilih].iloc[0]
                    profil_terisi = bool(st.session_state.get("onboarding_completed", False))
                    berat_user = float(_profil_aman()["berat_kg"]) if profil_terisi else 65.0
                    est_15m = hitung_kalori_olahraga(float(detail["nilai_met"]), berat_user, 15.0, net=False)
                    alat_txt = ", ".join(detail["alat"]) if isinstance(detail["alat"], list) else str(detail["alat"])

                    kpi_est = {"label": "Estimasi Energi 15 Menit", "value": f"{fmt_int(est_15m)} kkal"}
                    if not profil_terisi:
                        kpi_est["sub"] = "Asumsi 65 kg"
                    render_kpi_grid(
                        [
                            {"label": "Kelompok Otot", "value": str(detail["kelompok_otot"])},
                            {"label": "Level & Alat", "value": f"{detail['level']} ({alat_txt})"},
                            {"label": "Nilai MET", "value": fmt_dec(detail["nilai_met"])},
                            kpi_est,
                        ],
                        cols_desktop=4,
                    )

                    st.caption(f"Set & Istirahat: {detail['set_x_rep']} (istirahat {int(detail['istirahat_detik'])} dtk)")
                    st.write(detail["catatan_teknik"])
                    if detail.get("form_cues"):
                        st.caption(f"Tips Form: {detail['form_cues']}")
                    if detail.get("video_url"):
                        st.link_button("Tonton Tutorial Gerakan", str(detail["video_url"]).strip())
                    if detail.get("referensi_met"):
                        st.caption(f"Referensi MET: {detail['referensi_met']}")


# Menu 5: Profil (Single Source of Truth)
elif halaman_aktif == "Profil":
    st.subheader("Profil & Target Harian")

    if not st.session_state.get("onboarding_completed", False):
        render_onboarding_wizard()
    else:
        prof = _profil_aman()
        makro_now = st.session_state.get("macro_target") or _hitung_baseline_makro(prof)
        bmi_res = st.session_state.get("bmi_result") or hitung_bmi(prof["berat_kg"], prof["tinggi_cm"])
        kuota = _hitung_ringkasan_kuota()
        water_ml = int(st.session_state.get("water_ml", 0))
        est_label = (
            f"{fmt_dec(prof['estimasi_minggu'])} minggu"
            if prof.get("estimasi_minggu")
            else "Program Berkelanjutan (Maintenance)"
        )

        with st.container(border=True):
            st.markdown("**Ringkasan Profil Terkini**")
            st.caption(
                f"{prof['nama_lengkap'] or 'Pengguna'} | "
                f"Berat {fmt_dec(prof['berat_kg'])} kg -> Target {fmt_dec(prof['target_bb_kg'])} kg ({est_label}) | "
                f"{prof['level']}"
            )

            for p_msg in makro_now.get("peringatan", []):
                st.warning(p_msg)

            p_bmi, p_stat = st.columns(2)
            p_bmi.metric(
                "Skor BMI",
                fmt_dec(bmi_res["bmi"]),
                help="Body Mass Index (BMI): indeks rasio berat badan terhadap kuadrat tinggi badan untuk melihat status gizi.",
            )
            with p_stat:
                kat = bmi_res["kategori"]
                if "Normal" in kat:
                    st.success(f"Status: {kat}")
                elif "Obesitas" in kat:
                    st.error(f"Status: {kat}")
                else:
                    st.warning(f"Status: {kat}")

            st.write(bmi_res["rekomendasi_intensitas"])

            render_kpi_grid(
                [
                    {
                        "label": "BMR",
                        "value": f"{fmt_int(makro_now['bmr_kkal'])} kkal",
                        "help": "Basal Metabolic Rate: energi dasar yang dibakar tubuh saat istirahat total.",
                    },
                    {
                        "label": "TDEE Harian",
                        "value": f"{fmt_int(makro_now['tdee_kkal'])} kkal",
                        "help": "Total Daily Energy Expenditure: total kebutuhan energi harian setelah dikalikan aktivitas & olahraga.",
                    },
                    {
                        "label": "Target Kalori",
                        "value": f"{fmt_int(makro_now['target_kalori_kkal'])} kkal",
                        "help": "Target asupan kalori harian yang disesuaikan dengan tujuan berat badan Anda.",
                    },
                    {
                        "label": "Protein",
                        "value": f"{fmt_dec(makro_now['protein_g'])} g",
                        "help": "Makronutrisi utama pembangun dan pemulih jaringan otot.",
                    },
                    {
                        "label": "Karbohidrat",
                        "value": f"{fmt_dec(makro_now['karbo_g'])} g",
                        "help": "Sumber energi utama untuk aktivitas harian dan performa latihan.",
                    },
                    {
                        "label": "Lemak",
                        "value": f"{fmt_dec(makro_now['lemak_g'])} g",
                        "help": "Cadangan energi dan penunjang fungsi hormon tubuh.",
                    },
                ],
                cols_desktop=3,
            )

            st.caption(
                f"Estimasi durasi target (Estimasi Sederhana): **{est_label}** | "
                f"Asupan hari ini: {fmt_int(kuota['terpakai_kal'])} / {fmt_int(kuota['target_kal'])} kkal | "
                f"Air Putih {fmt_int(water_ml)} / 2.000 ml"
            )
            st.caption(
                "Simulasi menggunakan pendekatan linear sederhana (7.700 kkal/kg). "
                "Hasil aktual dapat berbeda karena adaptasi metabolik, komposisi tubuh, dan konsistensi."
            )

            st.download_button(
                "Unduh Ringkasan (.md)",
                data=_buat_ringkasan_markdown(),
                file_name="ringkasan_fitpulse.md",
                mime="text/markdown",
                width="stretch",
            )
            st.caption(
                "Data tersimpan selama sesi aktif. Coach FIT bersifat edukatif berbasis estimasi, bukan saran medis. "
                "Rekomendasi penurunan berat badan otomatis tidak ditujukan bagi remaja <18 tahun, ibu hamil/menyusui, "
                "atau pengguna dengan kondisi medis khusus maupun gangguan makan."
            )

        with st.container(border=True):
            st.markdown("**Cadangan & Pemulihan Progres (.json)**")
            st.caption(
                "Simpan seluruh progres Anda (profil, target makro, log makan, air putih, jadwal, checklist, riwayat check-in, dan menu kustom) "
                "agar dapat dipulihkan kembali kapan saja."
            )
            st.download_button(
                "Unduh Data Progres (.json)",
                data=ekspor_progres_json(st.session_state),
                file_name="progres_coach_fit.json",
                mime="application/json",
                width="stretch",
                key="btn_download_progress_json",
            )
            _render_import_progres_ui("prof_import")

        ver = int(st.session_state.get("prof_edit_ver", 0))
        with st.container(border=True):
            st.markdown("**Edit Profil & Preferensi Latihan**")
            nama_edit = st.text_input("Nama Lengkap", value=prof["nama_lengkap"], key=f"prof_nama_v{ver}")

            c_bmi1, c_bmi2 = st.columns(2)
            tinggi_input = c_bmi1.number_input(
                "Tinggi Badan (cm)",
                min_value=120.0,
                max_value=230.0,
                value=float(prof["tinggi_cm"]),
                step=1.0,
                key=f"bmi_input_tinggi_v{ver}",
            )
            berat_input = c_bmi2.number_input(
                "Berat Badan Sekarang (kg)",
                min_value=30.0,
                max_value=250.0,
                value=float(prof["berat_kg"]),
                step=0.5,
                key=f"bmi_input_berat_v{ver}",
            )

            jk_idx = 0 if prof["jenis_kelamin"] == "Pria" else 1
            jenis_kelamin = st.radio(
                "Jenis Kelamin",
                ["Pria", "Wanita"],
                index=jk_idx,
                horizontal=True,
                key=f"prof_jk_v{ver}",
            )

            tujuan_kode_opsi = list(TUJUAN_BB_LABELS.keys())
            tujuan_label_opsi = [TUJUAN_BB_LABELS[k] for k in tujuan_kode_opsi]
            tujuan_awal = prof["tujuan_bb"] if prof["tujuan_bb"] in tujuan_kode_opsi else "turun"
            tujuan_lbl = st.selectbox(
                "Tujuan Berat Badan",
                options=tujuan_label_opsi,
                index=tujuan_kode_opsi.index(tujuan_awal),
                key=f"prof_tujuan_v{ver}",
            )
            tujuan_kode = tujuan_kode_opsi[tujuan_label_opsi.index(tujuan_lbl)]

            c_t1, c_t2 = st.columns(2)
            usia = c_t1.number_input(
                "Usia (tahun)",
                min_value=18,
                max_value=85,
                value=max(18, min(85, int(prof["usia"]))),
                step=1,
                key=f"prof_usia_v{ver}",
            )
            if tujuan_kode == "jaga":
                target_bb_kg = float(berat_input)
                c_t2.number_input(
                    "Target Berat Badan (kg)",
                    min_value=30.0,
                    max_value=250.0,
                    value=float(berat_input),
                    step=0.5,
                    disabled=True,
                    help="Otomatis mengikuti Berat Kini pada mode Jaga / Bentuk Badan.",
                    key=f"prof_target_bb_jaga_v{ver}",
                )
            else:
                target_bb_kg = c_t2.number_input(
                    "Target Berat Badan (kg)",
                    min_value=30.0,
                    max_value=250.0,
                    value=float(prof["target_bb_kg"]),
                    step=0.5,
                    key=f"prof_target_bb_v{ver}",
                )
            st.caption("Perhitungan BMI, BMR, dan target kalori diperuntukkan bagi pengguna dewasa (18+ tahun).")

            st.markdown("**Fokus Otot (maksimal 2)**")
            fokus_edit = st.pills(
                "Fokus Otot",
                options=FOKUS_OTOT_OPTIONS,
                selection_mode="multi",
                default=[f for f in prof["fokus_otot"] if f in FOKUS_OTOT_OPTIONS] or ["Seluruh Tubuh"],
                label_visibility="collapsed",
                key=f"prof_fokus_pills_v{ver}",
            )

            c_t3, c_t4 = st.columns(2)
            peng_opsi = list(PENGALAMAN_LABELS.values())
            peng_awal = PENGALAMAN_LABELS.get(prof["level"], peng_opsi[0])
            peng_lbl_edit = c_t3.selectbox(
                "Pengalaman Latihan",
                options=peng_opsi,
                index=peng_opsi.index(peng_awal),
                key=f"prof_level_v{ver}",
            )
            level_edit = PENGALAMAN_REVERSE[peng_lbl_edit]

            inten_opsi = list(INTENSITAS_MET_MAP.keys())
            inten_awal = prof["intensitas"] if prof["intensitas"] in inten_opsi else "Sedang"
            inten_edit = c_t4.selectbox(
                "Target Intensitas",
                options=inten_opsi,
                index=inten_opsi.index(inten_awal),
                key=f"prof_intensitas_v{ver}",
            )

            c_t5, c_t6 = st.columns(2)
            frek_edit = c_t5.number_input(
                "Frekuensi Mingguan (kali/minggu)",
                min_value=1,
                max_value=7,
                value=int(prof["frekuensi_mingguan"]),
                step=1,
                key=f"prof_frek_v{ver}",
            )
            durasi_sesi_edit = c_t6.number_input(
                "Waktu per Sesi (menit)",
                min_value=20,
                max_value=120,
                value=max(20, min(120, int(prof["durasi_sesi_menit"]))),
                step=5,
                key=f"prof_durasi_sesi_v{ver}",
            )

            st.markdown("**Hari Luang (`Sen`–`Min`)**")
            hari_edit = st.pills(
                "Hari Luang",
                options=HARI_URUT,
                selection_mode="multi",
                default=[h for h in prof["hari_luang"] if h in HARI_URUT],
                label_visibility="collapsed",
                key=f"prof_hari_pills_v{ver}",
            )
            hari_edit_urut = [h for h in HARI_URUT if h in hari_edit]

            akt_label_awal = AKTIVITAS_REVERSE_MAP.get(prof["tingkat_aktivitas"], "Sedang")
            akt_opsi = list(AKTIVITAS_MAP.keys())
            akt_label = st.selectbox(
                "Aktivitas Harian di Luar Olahraga",
                akt_opsi,
                index=akt_opsi.index(akt_label_awal),
                key=f"prof_aktivitas_v{ver}",
            )
            st.caption(
                "Keterangan Aktivitas Harian:\n"
                f"- **Sedenter:** {AKTIVITAS_DESKRIPSI['Sedenter']}\n"
                f"- **Ringan:** {AKTIVITAS_DESKRIPSI['Ringan']}\n"
                f"- **Sedang:** {AKTIVITAS_DESKRIPSI['Sedang']}\n"
                f"- **Berat:** {AKTIVITAS_DESKRIPSI['Berat']}"
            )

            st.info(f"Estimasi Durasi Target (Estimasi Sederhana): **{est_label}**")

            b_save, b_cancel = st.columns([3, 1])
            if b_save.button("Simpan Profil & Sinkronkan Jadwal", type="primary", width="stretch", key=f"btn_cek_simpan_v{ver}"):
                errs_prof = _validasi_profil_input(
                    nama_edit,
                    usia,
                    tinggi_input,
                    berat_input,
                    target_bb_kg,
                    durasi_sesi_edit,
                )
                if errs_prof:
                    for err_msg in errs_prof:
                        st.error(err_msg)
                elif not (1 <= len(fokus_edit) <= 2):
                    st.error("Pilih 1 hingga 2 Fokus Otot.")
                elif len(hari_edit_urut) != int(frek_edit):
                    st.error(f"Jumlah Hari Luang ({len(hari_edit_urut)}) harus sesuai dengan Frekuensi Mingguan ({int(frek_edit)}).")
                elif tujuan_kode == "turun" and float(target_bb_kg) >= float(berat_input):
                    st.error("Untuk tujuan Turun Berat Badan, Target Berat harus lebih kecil dari Berat Kini.")
                elif tujuan_kode == "naik" and float(target_bb_kg) <= float(berat_input):
                    st.error("Untuk tujuan Naik Berat / Otot, Target Berat harus lebih besar dari Berat Kini.")
                else:
                    profil_baru = {
                        "nama_lengkap": nama_edit.strip(),
                        "tinggi_cm": float(tinggi_input),
                        "berat_kg": float(berat_input),
                        "jenis_kelamin": jenis_kelamin,
                        "usia": int(usia),
                        "tujuan_bb": tujuan_kode,
                        "target_bb_kg": float(target_bb_kg),
                        "fokus_otot": list(fokus_edit),
                        "level": level_edit,
                        "frekuensi_mingguan": int(frek_edit),
                        "durasi_sesi_menit": int(durasi_sesi_edit),
                        "hari_luang": hari_edit_urut,
                        "intensitas": inten_edit,
                        "tingkat_aktivitas": AKTIVITAS_MAP[akt_label],
                        "berat_awal_kg": prof["berat_awal_kg"],
                        "tanggal_mulai": prof.get("tanggal_mulai") or date.today().isoformat(),
                    }
                    rencana_baru = hitung_rencana_profil(profil_baru)
                    profil_baru["estimasi_minggu"] = rencana_baru["estimasi_minggu"]
                    st.session_state["user_profile"] = profil_baru
                    st.session_state["bmi_result"] = {
                        "bmi": rencana_baru["bmi"],
                        "kategori": rencana_baru["kategori"],
                        "rekomendasi_intensitas": rencana_baru["rekomendasi_intensitas"],
                        "tinggi_cm": float(tinggi_input),
                        "berat_kg": float(berat_input),
                    }
                    st.session_state["macro_target"] = rencana_baru
                    _sync_simulator_from_profile(profil_baru, rencana_baru)
                    ok_j, _ = _susun_jadwal_ke_state()
                    st.session_state["prof_edit_ver"] = ver + 1
                    if ok_j:
                        st.toast("Profil diperbarui; target harian, Simulator, dan jadwal latihan disinkronkan.")
                    else:
                        st.toast("Profil & target harian diperbarui; estimasi > 52 minggu sehingga jadwal tidak dibuat.")
                    st.rerun()

            if b_cancel.button("Batal", width="stretch", key=f"btn_cancel_prof_v{ver}"):
                st.session_state["prof_edit_ver"] = ver + 1
                st.toast("Perubahan sementara dibatalkan.")
                st.rerun()
