import base64
import html
import json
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
    buat_grafik_proyeksi_bb,
)
from src.engine import (
    BASE_DIR,
    EXERCISES_JSON_PATH,
    MAKANAN_CSV_PATH,
    buat_jadwal_latihan_4_minggu,
    hitung_bmi,
    hitung_bmr_tdee_makro,
    hitung_kalori_olahraga,
    hitung_nutrisi_per_ukuran,
    hitung_pembagian_makro,
    parse_ukuran_porsi,
    rekomendasikan_gerakan_sesi,
    sesuaikan_jadwal_halangan,
    simulasi_proyeksi_bb,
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
    section[data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"] {
        display: none !important;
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
    .fit-dark-strip {
        background-color: var(--fit-navy);
        color: var(--fit-surface);
        border-radius: var(--fit-radius);
        padding: 0.85rem 1rem;
        margin: 0.45rem 0 0.75rem 0;
        box-shadow: 0 2px 8px rgba(0, 34, 88, 0.12);
    }
    .fit-strip-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.65rem 0.9rem;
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
        .fit-dark-strip,
        .fit-hero-card {
            padding: 0.85rem 0.95rem;
        }
        .fit-hero-grid {
            gap: 0.7rem 0.85rem;
        }
        .fit-kpi-grid--4 {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .st-key-chat_box,
        .st-key-chat_box > div {
            max-height: clamp(360px, 52dvh, 440px);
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
        .st-key-top_nav_wrap {
            position: relative;
            max-width: 100%;
            overflow: hidden;
        }
        .st-key-top_nav_wrap [data-testid="stButtonGroup"] {
            width: 100% !important;
            max-width: 100% !important;
            overflow-x: auto !important;
            overflow-y: hidden !important;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
            padding: 2px 0 4px 0;
            mask-image: linear-gradient(to right, #000 0%, #000 91%, transparent 100%);
            -webkit-mask-image: linear-gradient(to right, #000 0%, #000 91%, transparent 100%);
        }
        .st-key-top_nav_wrap [data-testid="stButtonGroup"]::-webkit-scrollbar {
            display: none;
        }
        .st-key-top_nav_wrap [data-testid="stButtonGroup"] > div,
        .st-key-top_nav_wrap [data-testid="stButtonGroup"] [role="radiogroup"] {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            width: max-content !important;
            min-width: max-content !important;
            gap: 5px !important;
            padding-right: 16px;
        }
        .st-key-top_nav_wrap [data-testid="stButtonGroup"] button {
            flex: 0 0 auto !important;
            width: auto !important;
            min-height: 44px;
            padding: 0.45rem 0.6rem !important;
            font-size: 0.82rem !important;
            white-space: nowrap !important;
            border-radius: 999px !important;
        }
        .fit-dark-strip {
            padding: 0.55rem 0.65rem;
            margin: 0.35rem 0 0.55rem 0;
            border-radius: var(--fit-radius-sm);
        }
        .fit-strip-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.45rem;
            align-items: start;
        }
        .fit-strip-grid .fit-cell-label {
            font-size: 0.66rem;
            margin-bottom: 0.1rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .fit-strip-grid .fit-cell-val,
        .fit-strip-grid .fit-cell-val-accent {
            font-size: 0.84rem;
            line-height: 1.2;
        }
        .fit-strip-grid .fit-cell-sub {
            display: none;
        }
        .fit-hero-card {
            padding: 0.8rem 0.85rem;
        }
        .st-key-chat_box {
            height: clamp(235px, 37dvh, 315px) !important;
            max-height: clamp(235px, 37dvh, 315px) !important;
            overflow-y: auto !important;
            overflow-x: hidden !important;
            border: 1px solid var(--fit-border) !important;
            border-radius: var(--fit-radius-sm) !important;
            background-color: var(--fit-surface) !important;
            padding: 0.45rem 0.55rem !important;
            -webkit-overflow-scrolling: touch;
        }
        .st-key-chat_box > div,
        .st-key-chat_box [data-testid="stVerticalBlockBorderWrapper"] {
            height: auto !important;
            max-height: none !important;
            overflow: visible !important;
            border: none !important;
            padding: 0 !important;
        }
        .st-key-chat_box [data-testid="stChatMessage"] {
            padding: 0.4rem 0.5rem !important;
            gap: 0.45rem !important;
        }
        .st-key-chat_box [data-testid="stChatMessageContent"] p,
        .st-key-chat_box [data-testid="stChatMessageContent"] li {
            font-size: 0.82rem !important;
            line-height: 1.38 !important;
            margin-bottom: 0.3rem !important;
        }
        .st-key-chat_box [data-testid="stCaptionContainer"] p {
            font-size: 0.72rem !important;
            margin-bottom: 0.2rem !important;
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
    "Sedenter": "sedentary",
    "Ringan": "ringan",
    "Sedang": "sedang",
    "Berat": "berat",
}
AKTIVITAS_REVERSE_MAP = {v: k for k, v in AKTIVITAS_MAP.items()}
AKTIVITAS_DESKRIPSI = {
    "Sedenter": "Banyak duduk atau kerja meja, jarang berjalan jauh.",
    "Ringan": "Aktivitas harian ringan atau jalan santai 1 sampai 3 hari per minggu.",
    "Sedang": "Cukup aktif bergerak atau olahraga rutin 3 sampai 5 hari per minggu.",
    "Berat": "Pekerjaan fisik lapangan atau latihan intens 6 sampai 7 hari per minggu.",
}
INTENSITAS_MET_MAP = {"Ringan": 3.5, "Sedang": 5.5, "Berat": 8.0}

KATEGORI_MAKANAN_MAP = {
    "lauk protein": "Protein",
    "karbohidrat": "Karbohidrat",
    "menu lengkap": "Menu Lengkap",
    "menu warung": "Menu Warung",
    "camilan": "Camilan",
    "minuman": "Minuman",
}

NTT_FOOD_NAMES = {
    "Jagung Bose Kupang",
    "Se'i Sapi Panggang",
    "Ikan Kuah Asam NTT",
    "Lawar Ikan Teri NTT",
    "Rumpu Rampe Daun Pepaya",
    "Kolo Nasi Bakar Bambu",
    "Ubi Nuabosi Rebus",
    "Jagung Titi Flores",
    "Kacang Turis Rebus",
    "Kue Rambut Jawada",
}

BYOK_PROVIDER_OPTIONS = {
    "Bawaan Aplikasi (Default)": "default",
    "Gemini (Google AI Studio)": "gemini",
    "OpenAI": "openai",
    "Claude (Anthropic)": "claude",
    "DeepSeek": "deepseek",
}
BYOK_PROVIDER_REVERSE = {v: k for k, v in BYOK_PROVIDER_OPTIONS.items()}

NAV_PAGES = [
    "Coach AI",
    "Rencana",
    "Simulator",
    "Katalog",
    "Profil",
]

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
    return pd.read_csv(MAKANAN_CSV_PATH)


@st.cache_data
def load_exercises() -> list[dict]:
    with open(EXERCISES_JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data(ttl=3600)
def load_available_models(provider: str, custom_key: str) -> list[dict]:
    return ambil_daftar_model(provider=provider, custom_api_key=custom_key or None)


def _hitung_cal_slider_default(prof: dict) -> int:
    kal_ol_def = (
        hitung_kalori_olahraga(INTENSITAS_MET_MAP["Sedang"], prof["berat_kg"], 45) * 3
    ) / 7.0
    saran_sim = hitung_bmr_tdee_makro(
        berat_kg=prof["berat_kg"],
        tinggi_cm=prof["tinggi_cm"],
        usia=prof["usia"],
        jenis_kelamin=prof["jenis_kelamin"],
        tingkat_aktivitas=prof["tingkat_aktivitas"],
        target_bb_kg=prof["target_bb_kg"],
        durasi_minggu=prof["durasi_minggu"],
        kalori_olahraga_harian=kal_ol_def,
    )
    cal_val = _round_to_step(saran_sim["target_kalori_kkal"], step=50)
    if saran_sim["tdee_kkal"] - cal_val > 1000:
        cal_val = min(4500, cal_val + 50)
    return cal_val


def _hitung_baseline_makro(profil: dict) -> dict:
    bmi_res = hitung_bmi(profil["berat_kg"], profil["tinggi_cm"])
    makro_res = hitung_bmr_tdee_makro(
        berat_kg=profil["berat_kg"],
        tinggi_cm=profil["tinggi_cm"],
        usia=profil["usia"],
        jenis_kelamin=profil["jenis_kelamin"],
        tingkat_aktivitas=profil["tingkat_aktivitas"],
        target_bb_kg=profil["target_bb_kg"],
        durasi_minggu=profil["durasi_minggu"],
    )
    return {**bmi_res, **makro_res}


def _buat_ringkasan_markdown() -> str:
    prof = st.session_state["user_profile"]
    makro = st.session_state["macro_target"]
    log_makan = st.session_state["daily_intake_log"]
    jadwal = st.session_state["workout_schedule_4w"]
    water_ml = int(st.session_state.get("water_ml", 0))

    lines = [
        "# Ringkasan Program Coach FIT (Flobamora Intelligent Trainer)",
        "",
        "## Profil & Target Harian",
        f"- Berat Badan: {fmt_dec(prof['berat_kg'])} kg -> Target: {fmt_dec(prof['target_bb_kg'])} kg ({prof['durasi_minggu']} minggu)",
        f"- Tinggi / Usia / Gender: {fmt_dec(prof['tinggi_cm'])} cm / {prof['usia']} th / {prof['jenis_kelamin']}",
        f"- Lokasi & Level: {prof['lokasi_latihan']} ({prof['level']}) | Tidur: {fmt_dec(prof['jam_tidur'])} jam/hari",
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

    lines.extend(["", "## Jadwal Latihan 4 Minggu"])
    if not jadwal:
        lines.append("- Belum ada jadwal latihan tersusun.")
    else:
        for sesi in jadwal:
            lines.append(f"### Minggu {sesi['minggu']} - {sesi['hari']} ({sesi.get('fokus', '')})")
            for g in sesi.get("daftar_gerakan", []):
                lines.append(
                    f"- {g['gerakan']} ({g['kelompok_otot']}): {g['set']} set x {g['repetisi']} (istirahat {g['istirahat_detik']} dtk)"
                )
    return "\n".join(lines) + "\n"


def _session_key(sesi: dict) -> str:
    return f"Minggu {sesi['minggu']} - {sesi['hari']}"


def _muat_todo_dari_sesi(sesi: dict) -> list[dict]:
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
    """Mengembalikan peta label -> (nama_kolom, satuan) dari kolom numerik yang tersedia di CSV."""
    peta_bawaan = [
        ("protein_g", "Protein", "g"),
        ("kalori_kkal", "Kalori", "kkal"),
        ("karbo_g", "Karbohidrat", "g"),
        ("lemak_g", "Lemak", "g"),
    ]
    hasil: dict[str, tuple[str, str]] = {}
    terpakai = set()
    for col, label, satuan in peta_bawaan:
        if col in df.columns:
            hasil[label] = (col, satuan)
            terpakai.add(col)
    for col in df.select_dtypes(include="number").columns:
        if col not in terpakai and not col.startswith("rasio_"):
            satuan = "kkal" if col.endswith("_kkal") else ("mg" if col.endswith("_mg") else "g")
            label = col.rsplit("_", 1)[0].replace("_", " ").title() if "_" in col else col.title()
            hasil[label] = (col, satuan)
    return hasil


def _buat_jadwal_html(jadwal: list[dict], profil: dict) -> str:
    """Membuat dokumen HTML siap cetak (Print-to-PDF) untuk jadwal latihan 4 minggu."""
    status_label = {
        "digeser": "Digeser",
        "pemulihan_ringan": "Pemulihan Ringan",
        "istirahat_sakit": "Istirahat (Sakit)",
    }
    sections = []
    for sesi in jadwal:
        st_kode = sesi.get("status", "")
        badge = f" <span class='badge'>[{html.escape(status_label.get(st_kode, st_kode))}]</span>" if st_kode else ""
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
            f"<h3>Minggu {int(sesi['minggu'])} - {html.escape(str(sesi['hari']))} "
            f"<small>({html.escape(str(sesi.get('fokus', '')))})</small>{badge}</h3>"
            f"{catatan}"
            f"<table><thead><tr><th>Gerakan</th><th>Otot</th><th>Set x Rep</th><th>Istirahat</th><th>Video</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>"
        )

    return (
        "<!DOCTYPE html><html lang='id'><head><meta charset='utf-8'>"
        "<title>Rencana Latihan - Coach FIT</title>"
        "<style>"
        "body{font-family:system-ui,-apple-system,sans-serif;color:#002258;background:#F8FAFC;max-width:900px;margin:24px auto;padding:0 16px;}"
        "h1{color:#002258;margin-bottom:4px;} .meta{color:#475569;font-size:14px;margin-bottom:20px;}"
        ".card{background:#FFFFFF;border:1px solid #E2E8F0;border-radius:10px;padding:14px 16px;margin-bottom:14px;page-break-inside:avoid;}"
        "h3{margin:0 0 8px 0;font-size:16px;color:#002258;} small{color:#475569;font-weight:400;}"
        ".badge{font-size:12px;color:#0F57A9;font-weight:600;} .note{font-size:13px;color:#B45309;margin:4px 0 8px 0;}"
        "table{width:100%;border-collapse:collapse;font-size:13px;} th,td{border-bottom:1px solid #E2E8F0;padding:6px 8px;text-align:left;}"
        "th{background:#F8FAFC;color:#002258;} @media print{body{margin:0;background:#FFFFFF;} .no-print{display:none;}}"
        "</style></head><body>"
        "<button class='no-print' onclick='window.print()' style='float:right;padding:8px 14px;background:#0F57A9;color:#fff;border:none;border-radius:6px;cursor:pointer;'>Cetak / Simpan PDF</button>"
        "<h1>Rencana Latihan Coach FIT</h1>"
        f"<div class='meta'>Lokasi: {html.escape(str(profil.get('lokasi_latihan', '-')))} | "
        f"Level: {html.escape(str(profil.get('level', '-')))} | "
        f"Berat: {fmt_dec(profil.get('berat_kg', 0))} kg &rarr; Target: {fmt_dec(profil.get('target_bb_kg', 0))} kg</div>"
        f"{''.join(sections)}</body></html>"
    )


def _buat_jadwal_csv(jadwal: list[dict]) -> str:
    """Mengekspor seluruh sesi dan gerakan jadwal latihan menjadi string CSV."""
    rows = []
    for sesi in jadwal:
        for g in sesi.get("daftar_gerakan", []):
            rows.append({
                "minggu": sesi.get("minggu"),
                "hari": sesi.get("hari"),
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
    if "user_profile" not in st.session_state:
        st.session_state["user_profile"] = {
            "jenis_kelamin": "Pria",
            "usia": 22,
            "tinggi_cm": 170.0,
            "berat_kg": 72.0,
            "target_bb_kg": 65.0,
            "tingkat_aktivitas": "sedang",
            "level": "Pemula",
            "durasi_minggu": 8,
            "lokasi_latihan": "Home",
            "jam_tidur": 7.0,
        }

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = [
            {
                "role": "assistant",
                "content": (
                    "Apa kabar! Saya Coach FIT, siap membantu latihan dan nutrisimu. "
                    "Pastikan datamu sudah sesuai di menu Profil, lalu pilih salah satu contoh di bawah atau tulis targetmu."
                ),
            }
        ]

    if "macro_target" not in st.session_state:
        st.session_state["macro_target"] = _hitung_baseline_makro(st.session_state["user_profile"])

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

    if "selected_model" not in st.session_state:
        st.session_state["selected_model"] = "auto"

    if "custom_provider" not in st.session_state:
        st.session_state["custom_provider"] = "default"

    if "custom_api_key" not in st.session_state:
        st.session_state["custom_api_key"] = ""

    if "bmi_result" not in st.session_state:
        st.session_state["bmi_result"] = None

    if "tab2_cal_slider" not in st.session_state:
        st.session_state["tab2_cal_slider"] = _hitung_cal_slider_default(st.session_state["user_profile"])

    # State Fase 2
    if "water_ml" not in st.session_state:
        st.session_state["water_ml"] = 0

    if "active_nav_page" not in st.session_state:
        st.session_state["active_nav_page"] = "Coach AI"

    prof = st.session_state["user_profile"]
    if "sim_berat_kg" not in st.session_state:
        st.session_state["sim_berat_kg"] = float(prof["berat_kg"])
    if "sim_target_bb_kg" not in st.session_state:
        st.session_state["sim_target_bb_kg"] = float(prof["target_bb_kg"])
    if "sim_aktivitas" not in st.session_state:
        st.session_state["sim_aktivitas"] = AKTIVITAS_REVERSE_MAP.get(prof["tingkat_aktivitas"], "Sedang")
    if "sim_durasi_minggu" not in st.session_state:
        st.session_state["sim_durasi_minggu"] = int(prof["durasi_minggu"])
    if "sim_durasi_sesi" not in st.session_state:
        st.session_state["sim_durasi_sesi"] = 45
    if "sim_frek" not in st.session_state:
        st.session_state["sim_frek"] = 3
    if "sim_intensitas" not in st.session_state:
        st.session_state["sim_intensitas"] = "Sedang"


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
    prof = st.session_state["user_profile"]
    st.session_state["sim_berat_kg"] = float(prof["berat_kg"])
    st.session_state["sim_target_bb_kg"] = float(prof["target_bb_kg"])
    st.session_state["sim_aktivitas"] = AKTIVITAS_REVERSE_MAP.get(prof["tingkat_aktivitas"], "Sedang")
    st.session_state["sim_durasi_minggu"] = int(prof["durasi_minggu"])
    st.session_state["sim_durasi_sesi"] = 45
    st.session_state["sim_frek"] = 3
    st.session_state["sim_intensitas"] = "Sedang"
    st.session_state["tab2_cal_slider"] = _hitung_cal_slider_default(prof)


def _sync_tidur_dari_rencana() -> None:
    val = float(st.session_state.get("rencana_tidur_input", st.session_state["user_profile"].get("jam_tidur", 7.0)))
    st.session_state["user_profile"]["jam_tidur"] = val


def _clear_byok_session() -> None:
    st.session_state["custom_provider"] = "default"
    st.session_state["custom_api_key"] = ""
    st.session_state["selected_model"] = "auto"
    st.session_state["byok_key_input"] = ""


def _hitung_ringkasan_kuota() -> dict:
    makro = st.session_state["macro_target"]
    log_makan = st.session_state["daily_intake_log"]
    target_kal = float(makro.get("target_kalori_kkal", 2000))
    target_pro = float(makro.get("protein_g", 100))
    target_kar = float(makro.get("karbo_g", 200))
    target_lem = float(makro.get("lemak_g", 55))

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
        if sesi.get("status") not in ("digeser", "istirahat_sakit"):
            return idx
    return 0


def _susun_jadwal_ke_state(jam_tidur: float | None = None) -> tuple[bool, str]:
    prof_cur = st.session_state["user_profile"]
    tidur_val = float(prof_cur["jam_tidur"]) if jam_tidur is None else float(jam_tidur)
    res_j = buat_jadwal_latihan_4_minggu(
        lokasi=prof_cur["lokasi_latihan"],
        level=prof_cur["level"],
        jam_tidur=tidur_val,
    )
    if res_j.get("status") == "sukses":
        st.session_state["workout_schedule_4w"] = res_j["jadwal"]
        todos_map = {_session_key(s): _muat_todo_dari_sesi(s) for s in res_j["jadwal"]}
        st.session_state["todos_by_session"] = todos_map
        st.session_state["daily_todos"] = list(todos_map.values())[0] if todos_map else []
        return True, res_j.get("catatan_pemulihan", "Jadwal 4 minggu berhasil disusun.")
    return False, res_j.get("pesan", "Gagal menyusun jadwal latihan.")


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


# Header atas & Top Navigation Bar (Zero Sidebar)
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

with st.container(key="top_nav_wrap"):
    pilihan_nav = st.segmented_control(
        "Navigasi Utama",
        options=NAV_PAGES,
        default=st.session_state["active_nav_page"],
        required=True,
        label_visibility="collapsed",
        key="top_nav_control",
        width="stretch",
        wrap=True,
    )
if pilihan_nav is not None:
    st.session_state["active_nav_page"] = pilihan_nav
halaman_aktif = st.session_state["active_nav_page"]


# Menu 1: Coach AI (Beranda Langsung)
if halaman_aktif == "Coach AI":
    kuota = _hitung_ringkasan_kuota()
    water_ml = int(st.session_state.get("water_ml", 0))
    jadwal_aktif = st.session_state.get("workout_schedule_4w") or []
    prof_cur = st.session_state["user_profile"]

    if jadwal_aktif:
        idx_fokus = _cari_sesi_aktif_index(jadwal_aktif)
        sesi_fokus = jadwal_aktif[idx_fokus]
        fokus_judul = f"Minggu {sesi_fokus['minggu']} {sesi_fokus['hari']}"
        fokus_sub = str(sesi_fokus.get("fokus", "Sesi Latihan"))
    else:
        fokus_judul = f"{fmt_dec(prof_cur['berat_kg'])} -> {fmt_dec(prof_cur['target_bb_kg'])} kg"
        fokus_sub = f"{prof_cur['lokasi_latihan']} ({prof_cur['level']})"

    if kuota["sisa_kal"] >= 0:
        sisa_kal_txt = f"{fmt_int(kuota['sisa_kal'])} kkal"
    else:
        sisa_kal_txt = f"+{fmt_int(abs(kuota['sisa_kal']))} kkal (lebih)"

    if kuota["sisa_pro"] >= 0:
        sisa_pro_txt = f"Sisa Protein {fmt_dec(kuota['sisa_pro'])} g"
    else:
        sisa_pro_txt = f"Protein +{fmt_dec(abs(kuota['sisa_pro']))} g"

    st.markdown(
        f"""
        <div class="fit-dark-strip" role="region" aria-label="Ringkasan Kuota Hari Ini">
          <div class="fit-strip-grid">
            <div class="fit-cell">
              <p class="fit-cell-label">Fokus Hari Ini</p>
              <p class="fit-cell-val">{html.escape(fokus_judul)}</p>
              <p class="fit-cell-sub">{html.escape(fokus_sub)}</p>
            </div>
            <div class="fit-cell">
              <p class="fit-cell-label">Sisa Kalori / Protein</p>
              <p class="fit-cell-val-accent">{html.escape(sisa_kal_txt)}</p>
              <p class="fit-cell-sub">{html.escape(sisa_pro_txt)}</p>
            </div>
            <div class="fit-cell">
              <p class="fit-cell-label">Air Putih</p>
              <p class="fit-cell-val">{fmt_int(water_ml)} / 2.000 ml</p>
              <p class="fit-cell-sub">{min(round(water_ml / WATER_TARGET_ML * 100), 100)}% target harian</p>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("Kuota Hari Ini", expanded=False):
        m1, m2 = st.columns(2)
        with m1:
            if kuota["sisa_kal"] >= 0:
                st.metric("Sisa Kalori", f"{fmt_int(kuota['sisa_kal'])} kkal")
            else:
                st.metric("Melebihi Kuota", f"{fmt_int(abs(kuota['sisa_kal']))} kkal")
            st.caption(f"Terpakai {fmt_int(kuota['terpakai_kal'])} / {fmt_int(kuota['target_kal'])}")
        with m2:
            if kuota["sisa_pro"] >= 0:
                st.metric("Sisa Protein", f"{fmt_dec(kuota['sisa_pro'])} g")
            else:
                st.metric("Target Protein Tercapai", f"+{fmt_dec(abs(kuota['sisa_pro']))} g")
            st.caption(f"Terpakai {fmt_dec(kuota['terpakai_pro'])} / {fmt_dec(kuota['target_pro'])} g")

        if kuota["sisa_kal"] < 0:
            st.warning(f"Asupan hari ini melewati target sebesar {fmt_int(abs(kuota['sisa_kal']))} kkal.")

        rasio_kal = min(max(kuota["terpakai_kal"] / max(kuota["target_kal"], 1.0), 0.0), 1.0)
        st.progress(rasio_kal, text=f"Asupan: {fmt_int(kuota['terpakai_kal'])} / {fmt_int(kuota['target_kal'])} kkal")
        st.caption(
            f"Karbo: {fmt_dec(kuota['terpakai_kar'])} / {fmt_dec(kuota['target_kar'])} g  |  "
            f"Lemak: {fmt_dec(kuota['terpakai_lem'])} / {fmt_dec(kuota['target_lem'])} g"
        )

        st.divider()
        st.markdown("**Pelacak Air Putih**")
        rasio_air = min(max(water_ml / WATER_TARGET_ML, 0.0), 1.0)
        st.progress(rasio_air, text=f"Air Putih: {fmt_int(water_ml)} / 2.000 ml")
        render_water_buttons("coach", "Reset")

        st.divider()
        log_makan = st.session_state["daily_intake_log"]
        if log_makan:
            st.markdown(f"**Riwayat Makan ({len(log_makan)} item)**")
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

        with st.popover("Tambah Makanan", width="stretch"):
            df_db_makan = load_makanan()
            nama_opsi = df_db_makan["nama_makanan"].tolist()
            m_nama = st.selectbox("Pilih Makanan / Minuman", options=nama_opsi, key="kuota_pilih_makan")
            baris_makan = df_db_makan[df_db_makan["nama_makanan"] == m_nama].iloc[0]
            berat_std, satuan_m = parse_ukuran_porsi(baris_makan["porsi_standar"])
            m_jumlah = st.number_input(
                f"Jumlah ({satuan_m}), standar: {baris_makan['porsi_standar']}",
                min_value=1.0,
                max_value=2000.0,
                value=float(berat_std),
                step=10.0,
                key=f"kuota_jml_{m_nama}",
            )
            hitung_preview = hitung_nutrisi_per_ukuran(baris_makan, m_jumlah)
            st.caption(
                f"Estimasi: {fmt_int(hitung_preview['kalori_kkal'])} kkal | "
                f"P {fmt_dec(hitung_preview['protein_g'])} g | "
                f"K {fmt_dec(hitung_preview['karbo_g'])} g | "
                f"L {fmt_dec(hitung_preview['lemak_g'])} g"
            )
            if st.button("Simpan ke Log", type="primary", width="stretch", key="btn_man_save"):
                st.session_state["daily_intake_log"].append(hitung_preview)
                st.rerun()
            st.caption("Menu belum ada? Tulis di chat Coach FIT untuk saran padanan terdekat.")

    if len(st.session_state["chat_history"]) > 1:
        with st.container(horizontal=True, horizontal_alignment="right", key="clear_chat_row"):
            if st.button("Bersihkan chat", key="btn_clear_chat"):
                st.session_state["chat_history"] = [st.session_state["chat_history"][0]]
                st.rerun()

    prompt_terpilih = None
    chat_box = st.container(height=420, key="chat_box")
    with chat_box:
        hanya_pesan_awal = len(st.session_state["chat_history"]) == 1
        for idx, msg in enumerate(st.session_state["chat_history"]):
            avatar = ":material/fitness_center:" if msg["role"] == "assistant" else ":material/person:"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])
                if idx == 0 and msg["role"] == "assistant" and hanya_pesan_awal:
                    st.caption("Pilih pertanyaan cepat untuk memulai:")
                    with st.container(horizontal=True, wrap=True, gap="small", key="quick_prompts"):
                        for qp_idx, (qp_label, qp_prompt) in enumerate(QUICK_CHAT_PROMPTS):
                            if st.button(qp_label, key=f"qp_{qp_idx}"):
                                prompt_terpilih = qp_prompt

    user_input = st.chat_input("Tulis pesan ke Coach FIT...")
    prompt_aktif = prompt_terpilih or user_input

    if prompt_aktif:
        riwayat_sebelumnya = list(st.session_state["chat_history"])
        st.session_state["chat_history"].append({"role": "user", "content": prompt_aktif})

        with chat_box:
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


# Menu 2: Rencana (Hari Ini & Jadwal 4 Minggu)
elif halaman_aktif == "Rencana":
    st.subheader("Rencana Latihan & Pemulihan")
    tab_hari_ini, tab_jadwal_4w = st.tabs(["Hari Ini", "Jadwal 4 Minggu"])

    with tab_hari_ini:
        jadwal = st.session_state["workout_schedule_4w"]
        kuota = _hitung_ringkasan_kuota()
        water_ml = int(st.session_state.get("water_ml", 0))

        if jadwal:
            opsi_sesi = [_session_key(s) for s in jadwal]
            if "todo_session_select" not in st.session_state or st.session_state["todo_session_select"] not in opsi_sesi:
                idx_def = _cari_sesi_aktif_index(jadwal)
                st.session_state["todo_session_select"] = opsi_sesi[idx_def]
            sesi_terpilih_awal = st.session_state["todo_session_select"]
            idx_s_awal = opsi_sesi.index(sesi_terpilih_awal)
            todos_awal = _get_or_init_session_todos(jadwal[idx_s_awal])
            selesai_awal = sum(1 for t in todos_awal if t.get("done"))
            progres_txt = f"{selesai_awal}/{len(todos_awal)}"
        else:
            opsi_sesi = []
            idx_s_awal = 0
            todos_awal = []
            selesai_awal = 0
            progres_txt = "Belum ada"

        # 1. Kartu Ringkasan Hari Ini
        with st.container(border=True):
            st.markdown("**Ringkasan Hari Ini**")
            kal_lbl = "Sisa Kalori" if kuota["sisa_kal"] >= 0 else "Lebih Kalori"
            kal_val = (
                f"{fmt_int(kuota['sisa_kal'])} kkal"
                if kuota["sisa_kal"] >= 0
                else f"+{fmt_int(abs(kuota['sisa_kal']))} kkal"
            )
            render_kpi_grid(
                [
                    {"label": "Latihan", "value": progres_txt},
                    {"label": kal_lbl, "value": kal_val},
                    {"label": "Air Putih", "value": f"{fmt_int(water_ml)} ml"},
                ],
                cols_desktop=3,
            )

            render_water_buttons("rencana", "Reset Air")

        # 2. Check-in Tidur Reaktif
        with st.container(border=True):
            st.markdown("**Check-in Tidur Reaktif**")
            if "rencana_tidur_input" not in st.session_state:
                st.session_state["rencana_tidur_input"] = float(st.session_state["user_profile"].get("jam_tidur", 7.0))

            tidur_sekarang = st.number_input(
                "Tidur semalam (jam)",
                min_value=2.0,
                max_value=14.0,
                step=0.5,
                key="rencana_tidur_input",
                on_change=_sync_tidur_dari_rencana,
            )
            st.session_state["user_profile"]["jam_tidur"] = float(tidur_sekarang)

            if tidur_sekarang < 6.0:
                st.warning(
                    f"Durasi tidur {fmt_dec(tidur_sekarang)} jam (< 6 jam). "
                    "Kurang tidur meningkatkan risiko kelelahan otot; disarankan mengurangi volume set sesi ini."
                )
                if jadwal:
                    if st.button("Ringankan Sesi Ini", type="primary", width="stretch", key="btn_sleep_ringan"):
                        jadwal_baru, pesan_adj = sesuaikan_jadwal_halangan(jadwal, idx_s_awal, "ringan")
                        st.session_state["workout_schedule_4w"] = jadwal_baru
                        st.session_state["todos_by_session"][opsi_sesi[idx_s_awal]] = _muat_todo_dari_sesi(jadwal_baru[idx_s_awal])
                        if idx_s_awal == 0:
                            st.session_state["daily_todos"] = st.session_state["todos_by_session"][opsi_sesi[0]]
                        st.toast(pesan_adj)
                        st.rerun()
                else:
                    if st.button("Susun Jadwal Ramah Kurang Tidur", type="primary", width="stretch", key="btn_sleep_build"):
                        ok, msg_j = _susun_jadwal_ke_state(jam_tidur=tidur_sekarang)
                        if ok:
                            st.toast(msg_j)
                            st.rerun()
                        else:
                            st.error(msg_j)
            elif tidur_sekarang > 9.5:
                st.info(
                    "Durasi tidur melebihi 9,5 jam. Apakah tubuh terasa kurang fit? "
                    "Pilih mode pemulihan bila perlu."
                )
                if jadwal:
                    sc1, sc2 = st.columns(2)
                    if sc1.button("Ringankan Sesi Ini", width="stretch", key="btn_oversleep_ringan"):
                        jadwal_baru, pesan_adj = sesuaikan_jadwal_halangan(jadwal, idx_s_awal, "ringan")
                        st.session_state["workout_schedule_4w"] = jadwal_baru
                        st.session_state["todos_by_session"][opsi_sesi[idx_s_awal]] = _muat_todo_dari_sesi(jadwal_baru[idx_s_awal])
                        if idx_s_awal == 0:
                            st.session_state["daily_todos"] = st.session_state["todos_by_session"][opsi_sesi[0]]
                        st.toast(pesan_adj)
                        st.rerun()
                    if sc2.button("Istirahat Total / Sakit", width="stretch", key="btn_oversleep_sakit"):
                        jadwal_baru, pesan_adj = sesuaikan_jadwal_halangan(jadwal, idx_s_awal, "sakit")
                        st.session_state["workout_schedule_4w"] = jadwal_baru
                        st.toast(pesan_adj)
                        st.rerun()
            else:
                st.caption("Durasi tidur berada pada rentang pemulihan normal (6 sampai 9,5 jam).")

        # 3. Checklist Sesi Aktif & Mode Berhalangan / Sakit
        with st.container(border=True):
            st.markdown("**Checklist Sesi Aktif**")
            jadwal = st.session_state["workout_schedule_4w"]
            if not jadwal:
                st.caption("Belum ada jadwal latihan 4 minggu. Susun jadwal terlebih dahulu agar checklist harian terisi.")
                if st.button("Susun Jadwal Otomatis (4 Minggu)", type="primary", width="stretch", key="btn_auto_schedule_today"):
                    ok, msg_j = _susun_jadwal_ke_state()
                    if ok:
                        st.toast(msg_j)
                        st.rerun()
                    else:
                        st.error(msg_j)
                sesi_aktif = None
                todos = []
            else:
                sesi_terpilih_lbl = st.selectbox(
                    "Sesi aktif",
                    options=opsi_sesi,
                    key="todo_session_select",
                )
                idx_s = opsi_sesi.index(sesi_terpilih_lbl)
                sesi_aktif = jadwal[idx_s]
                todos = _get_or_init_session_todos(sesi_aktif)

                if sesi_aktif.get("catatan_status"):
                    if sesi_aktif.get("status") == "istirahat_sakit":
                        st.warning(sesi_aktif["catatan_status"])
                    else:
                        st.info(sesi_aktif["catatan_status"])

                with st.popover("Berhalangan / Sakit?", width="stretch"):
                    st.caption("Pilih kondisi hari ini agar jadwal menyesuaikan:")
                    if st.button("Sibuk / Geser Jadwal", width="stretch", key="btn_skip_geser"):
                        jadwal_baru, pesan_adj = sesuaikan_jadwal_halangan(jadwal, idx_s, "geser")
                        st.session_state["workout_schedule_4w"] = jadwal_baru
                        st.toast(pesan_adj)
                        st.rerun()
                    if st.button("Kurang Fit / Ringankan Sesi", width="stretch", key="btn_skip_ringan"):
                        jadwal_baru, pesan_adj = sesuaikan_jadwal_halangan(jadwal, idx_s, "ringan")
                        st.session_state["workout_schedule_4w"] = jadwal_baru
                        st.session_state["todos_by_session"][sesi_terpilih_lbl] = _muat_todo_dari_sesi(jadwal_baru[idx_s])
                        if idx_s == 0:
                            st.session_state["daily_todos"] = st.session_state["todos_by_session"][sesi_terpilih_lbl]
                        st.toast(pesan_adj)
                        st.rerun()
                    if st.button("Sakit / Istirahat Total", width="stretch", key="btn_skip_sakit"):
                        jadwal_baru, pesan_adj = sesuaikan_jadwal_halangan(jadwal, idx_s, "sakit")
                        st.session_state["workout_schedule_4w"] = jadwal_baru
                        st.toast(pesan_adj)
                        st.rerun()

                selesai_cnt = sum(1 for t in todos if t.get("done"))
                pct_done = round(selesai_cnt / max(len(todos), 1) * 100)
                st.progress(selesai_cnt / max(len(todos), 1), text=f"Progres: {selesai_cnt}/{len(todos)} ({pct_done}%)")
                for idx, todo in enumerate(todos):
                    todo_id = todo.get("id", idx)
                    st.checkbox(
                        todo["task"],
                        value=bool(todo.get("done", False)),
                        key=f"chk_{sesi_terpilih_lbl}_{todo_id}",
                        on_change=_toggle_todo,
                        args=(sesi_terpilih_lbl, idx),
                    )

        # 4. Ringkasan Evaluasi Harian Otomatis (3 Poin)
        with st.container(border=True):
            st.markdown("**Evaluasi Harian Otomatis**")
            if jadwal and sesi_aktif is not None:
                selesai_eval = sum(1 for t in todos if t.get("done"))
                total_eval = len(todos)
                st_sesi = sesi_aktif.get("status", "normal")
                cat_sesi = sesi_aktif.get("catatan_status") or "Volume latihan berjalan sesuai jadwal."
                poin_latihan = (
                    f"{selesai_eval} dari {total_eval} tugas sesi {_session_key(sesi_aktif)} selesai "
                    f"(status: {st_sesi}). {cat_sesi}"
                )
            else:
                poin_latihan = "Belum ada sesi latihan aktif. Susun jadwal 4 minggu agar progres latihan dapat dipantau."

            poin_energi = (
                f"Kalori masuk {fmt_int(kuota['terpakai_kal'])} / {fmt_int(kuota['target_kal'])} kkal, "
                f"protein {fmt_dec(kuota['terpakai_pro'])} / {fmt_dec(kuota['target_pro'])} g, "
                f"air putih {fmt_int(water_ml)} / 2.000 ml."
            )

            saran_besok = []
            if tidur_sekarang < 6.0:
                saran_besok.append("prioritaskan tidur 7 sampai 8 jam malam ini dan pertahankan intensitas ringan")
            if water_ml < WATER_TARGET_ML:
                saran_besok.append(f"tambahkan {fmt_int(WATER_TARGET_ML - water_ml)} ml air putih untuk mencapai 2.000 ml")
            if kuota["sisa_kal"] < 0:
                saran_besok.append("seimbangkan porsi makan besok karena asupan hari ini melebihi target")
            elif kuota["sisa_pro"] > 20 and kuota["terpakai_kal"] > 0:
                saran_besok.append("tambahkan sumber protein (ikan, telur, atau tempe) agar target protein terpenuhi")
            if not saran_besok:
                saran_besok.append("pertahankan ritme hidrasi, asupan protein, dan jam tidur yang sudah terjaga")
            poin_besok = "Saran mikro besok: " + "; ".join(saran_besok) + "."

            st.markdown(
                f"1. **Evaluasi Latihan:** {poin_latihan}\n"
                f"2. **Neraca Energi & Hidrasi:** {poin_energi}\n"
                f"3. **Penyesuaian Mikro Besok:** {poin_besok}"
            )

    with tab_jadwal_4w:
        jadwal = st.session_state["workout_schedule_4w"]
        if not jadwal:
            st.info("Belum ada jadwal latihan tersusun. Klik tombol di bawah untuk membuat jadwal 4 minggu sesuai profil Anda.")
            if st.button("Susun Jadwal Otomatis (4 Minggu)", type="primary", width="stretch", key="btn_auto_schedule"):
                ok, msg_j = _susun_jadwal_ke_state()
                if ok:
                    st.toast(msg_j)
                    st.rerun()
                else:
                    st.error(msg_j)
        else:
            dl1, dl2 = st.columns(2)
            dl1.download_button(
                "Unduh Jadwal (HTML / PDF)",
                data=_buat_jadwal_html(jadwal, st.session_state["user_profile"]),
                file_name="rencana_latihan_fitpulse.html",
                mime="text/html",
                width="stretch",
            )
            dl2.download_button(
                "Unduh Jadwal (.csv)",
                data=_buat_jadwal_csv(jadwal),
                file_name="rencana_latihan_fitpulse.csv",
                mime="text/csv",
                width="stretch",
            )
            status_tag_map = {
                "digeser": "Digeser",
                "pemulihan_ringan": "Pemulihan Ringan",
                "istirahat_sakit": "Istirahat Sakit",
            }
            for minggu_ke in sorted({sesi["minggu"] for sesi in jadwal}):
                sesi_minggu = [s for s in jadwal if s["minggu"] == minggu_ke]
                with st.expander(f"Minggu {minggu_ke}", expanded=(minggu_ke == 1)):
                    for sesi in sesi_minggu:
                        st_kode = sesi.get("status", "")
                        tag = f" `[{status_tag_map.get(st_kode, st_kode)}]`" if st_kode else ""
                        st.markdown(f"**{sesi['hari']}** ({sesi.get('fokus', '')}){tag}")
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


# Menu 3: Simulator Penurunan Berat Badan
elif halaman_aktif == "Simulator":
    st.subheader("Simulator Penurunan Berat Badan")
    st.caption("Simulasikan perubahan berat badan dan rekomendasi latihan tanpa mengubah profil asli.")

    profil = st.session_state["user_profile"]
    if float(profil["target_bb_kg"]) >= float(profil["berat_kg"]):
        st.info(
            "Simulator ini difokuskan untuk simulasi defisit dan penurunan berat badan. "
            "Anda tetap bebas mengatur parameter BB Awal, Target BB, dan kalori simulasi di bawah."
        )

    with st.container(border=True):
        st.markdown("**Profil Simulasi (Editable)**")
        st.caption("Sesuaikan berat badan dan target durasi untuk melihat skenario berbeda.")
        sc1, sc2 = st.columns(2)
        sim_berat_awal = sc1.number_input(
            "BB Awal (kg)",
            min_value=30.0,
            max_value=200.0,
            step=0.5,
            key="sim_berat_kg",
        )
        sim_target_bb = sc2.number_input(
            "Target BB (kg)",
            min_value=30.0,
            max_value=200.0,
            step=0.5,
            key="sim_target_bb_kg",
        )

        sc3, sc4 = st.columns(2)
        akt_opsi = list(AKTIVITAS_MAP.keys())
        sim_akt_label = sc3.selectbox("Aktivitas Harian", options=akt_opsi, key="sim_aktivitas")
        sim_durasi_mgg = sc4.number_input(
            "Durasi Target (minggu)",
            min_value=2,
            max_value=52,
            step=1,
            key="sim_durasi_minggu",
        )

        st.divider()
        st.markdown("**Asupan & Latihan Harian**")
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

    sim_akt_kode = AKTIVITAS_MAP.get(sim_akt_label, "sedang")
    kal_per_sesi = hitung_kalori_olahraga(INTENSITAS_MET_MAP[sim_intensitas], sim_berat_awal, sim_durasi)
    kal_olahraga_harian = (kal_per_sesi * sim_frek) / 7.0

    sim_makro = hitung_bmr_tdee_makro(
        berat_kg=sim_berat_awal,
        tinggi_cm=profil["tinggi_cm"],
        usia=profil["usia"],
        jenis_kelamin=profil["jenis_kelamin"],
        tingkat_aktivitas=sim_akt_kode,
        target_bb_kg=sim_target_bb,
        durasi_minggu=sim_durasi_mgg,
        kalori_olahraga_harian=kal_olahraga_harian,
    )
    sim_proyeksi = simulasi_proyeksi_bb(
        berat_awal_kg=sim_berat_awal,
        target_bb_kg=sim_target_bb,
        tdee_kkal=sim_makro["tdee_kkal"],
        target_kalori_kkal=float(sim_kalori),
        durasi_minggu=max(int(sim_durasi_mgg), 8),
    )
    sim_df = pd.DataFrame(sim_proyeksi["proyeksi"])
    sim_p, sim_k, sim_l = hitung_pembagian_makro(sim_berat_awal, float(sim_kalori))

    selisih_sim = sim_makro["tdee_kkal"] - sim_kalori
    laju_mingguan = sim_proyeksi["perubahan_mingguan_kg"]
    selisih_bb = sim_target_bb - sim_berat_awal
    if abs(selisih_bb) < 0.1:
        est_waktu_txt = "Target tercapai"
    elif laju_mingguan == 0 or (selisih_bb * laju_mingguan) <= 0:
        est_waktu_txt = "Tidak tercapai"
    else:
        est_waktu_txt = f"{fmt_dec(abs(selisih_bb / laju_mingguan))} minggu"

    st.markdown(
        f"""
        <div class="fit-hero-card" role="region" aria-label="Hasil Proyeksi Simulasi">
          <div class="fit-hero-grid">
            <div class="fit-cell">
              <p class="fit-cell-label">Estimasi Waktu Target</p>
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
              <p class="fit-cell-label">Kalori Terbakar / Sesi</p>
              <p class="fit-cell-val">{fmt_int(kal_per_sesi)} kkal</p>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Hard Guardrail (menonaktifkan tombol Terapkan ke Target Harian)
    alasan_blokir: list[str] = []
    if sim_kalori < 1200:
        alasan_blokir.append(
            f"Asupan simulasi ({fmt_int(sim_kalori)} kkal/hari) berada di bawah batas aman minimum 1.200 kkal/hari."
        )
    if selisih_sim > 1000:
        alasan_blokir.append(
            f"Defisit kalori simulasi mencapai {fmt_int(selisih_sim)} kkal/hari (melebihi batas aman 1.000 kkal/hari)."
        )
    if sim_target_bb < sim_berat_awal and sim_kalori >= sim_makro["tdee_kkal"]:
        alasan_blokir.append(
            "Arah target tidak sesuai: Target BB lebih rendah dari BB Awal, tetapi kalori simulasi >= TDEE."
        )

    for err_msg in alasan_blokir:
        st.error(err_msg)

    if sim_kalori >= 1200 and profil["jenis_kelamin"] == "Pria" and sim_kalori < 1500:
        st.warning(
            f"Asupan {fmt_int(sim_kalori)} kkal/hari berada di bawah batas aman umum untuk Pria (1.500 kkal/hari)."
        )
    if abs(laju_mingguan) > 1.0:
        st.warning(
            f"Laju perubahan berat badan ({fmt_dec(laju_mingguan, 2, signed=True)} kg/minggu) melebihi 1 kg/minggu."
        )

    if st.button(
        "Terapkan ke Target Harian",
        type="primary",
        width="stretch",
        disabled=bool(alasan_blokir),
        key="btn_apply_sim",
    ):
        bmi_cur = hitung_bmi(sim_berat_awal, profil["tinggi_cm"])
        st.session_state["macro_target"] = {
            **bmi_cur,
            **sim_makro,
            "target_kalori_kkal": int(sim_kalori),
            "protein_g": sim_p,
            "karbo_g": sim_k,
            "lemak_g": sim_l,
        }
        st.session_state["projection_df"] = sim_df
        st.success("Target simulasi diterapkan ke Coach AI.")

    st.plotly_chart(buat_grafik_proyeksi_bb(sim_df, sim_target_bb), width="stretch", config={"displayModeBar": False})
    st.plotly_chart(buat_grafik_donat_makro(sim_p, sim_k, sim_l), width="stretch", config={"displayModeBar": False})

    with st.container(border=True):
        st.markdown("**Rekomendasi Gerakan untuk Sesi Ini**")
        rek = rekomendasikan_gerakan_sesi(
            durasi_menit=sim_durasi,
            intensitas=sim_intensitas,
            lokasi=profil["lokasi_latihan"],
            level=profil["level"],
        )
        gerakan_list = rek.get("gerakan", [])
        if not gerakan_list:
            st.info("Durasi sesi saat ini 0 menit. Naikkan durasi latihan di atas untuk melihat daftar gerakan.")
        else:
            st.caption(
                f"Intensitas {rek['label_met']} | {len(gerakan_list)} gerakan disarankan "
                f"untuk {profil['lokasi_latihan']} ({profil['level']})."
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
        df_makanan = load_makanan().copy()
        df_makanan["kategori_label"] = df_makanan["kategori"].map(
            lambda x: KATEGORI_MAKANAN_MAP.get(str(x).lower().strip(), str(x).title())
        )

        f1, f2 = st.columns(2)
        cari_makanan = f1.text_input("Cari makanan", placeholder="Contoh: se'i sapi, jagung bose, tempe...")
        daftar_kategori = ["Protein", "Karbohidrat", "Menu Lengkap", "Menu Warung", "Camilan", "Minuman"]
        pilih_kategori = f2.multiselect(
            "Filter Kategori",
            options=daftar_kategori,
            default=[],
            placeholder="Semua kategori",
        )
        f3, f4 = st.columns(2)
        urut_protein = f3.toggle("Rasio protein", value=False)
        khusus_ntt = f4.toggle("Kuliner NTT", value=False)

        df_view = df_makanan.copy()
        if pilih_kategori:
            df_view = df_view[df_view["kategori_label"].isin(pilih_kategori)]
        if khusus_ntt:
            df_view = df_view[df_view["nama_makanan"].isin(NTT_FOOD_NAMES)]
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

            st.caption(f"Menampilkan {len(df_view)} dari {len(df_makanan)} menu makanan lokal & NTT")
            st.dataframe(
                df_view[kolom_tampil].rename(columns=rename_map),
                width="stretch",
                hide_index=True,
            )

            with st.container(border=True):
                st.markdown("**Catat Cepat ke Log Hari Ini**")
                q1, q2 = st.columns([6.5, 3.5])
                pilihan_nama = q1.selectbox(
                    "Pilih Makanan",
                    options=df_view["nama_makanan"].tolist(),
                    key="db_pilih_makanan",
                )
                baris_db = df_view[df_view["nama_makanan"] == pilihan_nama].iloc[0]
                std_db, sat_db = parse_ukuran_porsi(baris_db["porsi_standar"])
                jumlah_catat = q2.number_input(
                    f"Jumlah ({sat_db})",
                    min_value=1.0,
                    max_value=2000.0,
                    value=float(std_db),
                    step=10.0,
                    key=f"db_jumlah_{pilihan_nama}",
                )
                if st.button("Catat ke Log", type="primary", width="stretch", key="btn_catat_cepat"):
                    item_log = hitung_nutrisi_per_ukuran(baris_db, jumlah_catat)
                    st.session_state["daily_intake_log"].append(item_log)
                    st.success(f"{item_log['nama_makanan']} ({fmt_dec(jumlah_catat)} {sat_db}) ditambahkan ke log Coach AI.")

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

        otot_opsi = sorted(df_latihan["kelompok_otot"].dropna().unique().tolist())
        lokasi_opsi = sorted(df_latihan["lokasi"].dropna().unique().tolist())
        level_opsi = sorted(df_latihan["level"].dropna().unique().tolist())

        g1, g2 = st.columns(2)
        pilih_otot = g1.multiselect("Kelompok Otot", otot_opsi, default=[], placeholder="Semua otot")
        pilih_lokasi = g2.multiselect("Lokasi", lokasi_opsi, default=[], placeholder="Semua lokasi")
        pilih_level = st.multiselect("Level", level_opsi, default=[], placeholder="Semua level")

        df_latihan_view = df_latihan.copy()
        if pilih_otot:
            df_latihan_view = df_latihan_view[df_latihan_view["kelompok_otot"].isin(pilih_otot)]
        if pilih_lokasi:
            df_latihan_view = df_latihan_view[df_latihan_view["lokasi"].isin(pilih_lokasi)]
        if pilih_level:
            df_latihan_view = df_latihan_view[df_latihan_view["level"].isin(pilih_level)]

        if df_latihan_view.empty:
            st.info("Tidak ada gerakan yang cocok dengan filter yang dipilih. Kosongkan filter untuk melihat semua gerakan.")
        else:
            df_latihan_view["set_x_rep"] = (
                df_latihan_view["set_default"].astype(str) + " set x " + df_latihan_view["rep_default"].astype(str)
            )
            kolom_gerakan = [
                "nama_gerakan",
                "kelompok_otot",
                "lokasi",
                "level",
                "nilai_met",
                "set_x_rep",
                "istirahat_detik",
                "catatan_teknik",
            ]
            rename_gerakan = {
                "nama_gerakan": "Gerakan",
                "kelompok_otot": "Kelompok Otot",
                "lokasi": "Lokasi",
                "level": "Level",
                "nilai_met": "MET",
                "set_x_rep": "Set x Rep",
                "istirahat_detik": "Istirahat (dtk)",
                "catatan_teknik": "Catatan Teknik",
                "video_url": "Video Tutorial",
            }
            col_cfg_ex = {
                "MET": st.column_config.NumberColumn(
                    "MET",
                    format="%.1f",
                    help="Metabolic Equivalent of Task: kelipatan pembakaran kalori dibanding kondisi istirahat.",
                ),
                "Catatan Teknik": st.column_config.TextColumn("Catatan Teknik", width="large"),
            }
            if (
                "video_url" in df_latihan_view.columns
                and df_latihan_view["video_url"].fillna("").astype(str).str.strip().ne("").any()
            ):
                kolom_gerakan.append("video_url")
                col_cfg_ex["video_url"] = st.column_config.LinkColumn("Video Tutorial", display_text="Tonton Video")

            st.caption(
                f"Menampilkan {len(df_latihan_view)} dari {len(df_latihan)} gerakan. "
                "MET (Metabolic Equivalent of Task): tingkat pembakaran energi dibanding saat duduk diam (1 MET)."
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
                berat_user = float(st.session_state["user_profile"]["berat_kg"])
                est_15m = hitung_kalori_olahraga(float(detail["nilai_met"]), berat_user, 15.0)

                render_kpi_grid(
                    [
                        {"label": "Kelompok Otot", "value": str(detail["kelompok_otot"])},
                        {"label": "Lokasi & Level", "value": f"{detail['lokasi']} ({detail['level']})"},
                        {"label": "Nilai MET", "value": fmt_dec(detail["nilai_met"])},
                        {"label": "Estimasi 15 Menit", "value": f"{fmt_int(est_15m)} kkal"},
                    ],
                    cols_desktop=4,
                )

                st.caption(f"Set & Istirahat: {detail['set_x_rep']} (istirahat {int(detail['istirahat_detik'])} dtk)")
                st.write(detail["catatan_teknik"])
                if "video_url" in detail and pd.notna(detail["video_url"]) and str(detail["video_url"]).strip():
                    st.link_button("Tonton Tutorial Gerakan", str(detail["video_url"]).strip())
                if "referensi_met" in detail and pd.notna(detail["referensi_met"]):
                    st.caption(f"Referensi MET: {detail['referensi_met']}")


# Menu 5: Profil (Ringkasan Profil & Form Edit Data Fisik)
elif halaman_aktif == "Profil":
    st.subheader("Profil & Target Harian")

    prof = st.session_state["user_profile"]
    makro_now = st.session_state["macro_target"]
    bmi_res = st.session_state.get("bmi_result") or hitung_bmi(prof["berat_kg"], prof["tinggi_cm"])
    kuota = _hitung_ringkasan_kuota()
    water_ml = int(st.session_state.get("water_ml", 0))

    with st.container(border=True):
        st.markdown("**Ringkasan Profil Terkini**")
        st.caption(
            f"Berat {fmt_dec(prof['berat_kg'])} kg -> Target {fmt_dec(prof['target_bb_kg'])} kg "
            f"({prof['durasi_minggu']} minggu) | {prof['lokasi_latihan']} ({prof['level']})"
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
                    "help": "Total Daily Energy Expenditure: total kebutuhan energi harian setelah dikalikan aktivitas.",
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
            "Panduan singkat: BMI mengukur keseimbangan berat terhadap tinggi badan; "
            "BMR adalah energi tubuh saat istirahat; TDEE adalah total kalori bakar harian beserta aktivitas; "
            "Target Kalori adalah batas asupan menuju target berat badan; Makronutrisi membagi target itu ke Protein, Karbohidrat, dan Lemak."
        )
        st.caption(
            f"Progres hari ini: Asupan {fmt_int(kuota['terpakai_kal'])} / {fmt_int(kuota['target_kal'])} kkal "
            f"| Air Putih {fmt_int(water_ml)} / 2.000 ml"
        )

        st.download_button(
            "Unduh Ringkasan (.md)",
            data=_buat_ringkasan_markdown(),
            file_name="ringkasan_fitpulse.md",
            mime="text/markdown",
            width="stretch",
        )
        st.caption("Data tersimpan selama sesi aktif. Bersifat edukatif, bukan saran medis.")

    with st.container(border=True):
        st.markdown("**Edit Data Fisik & Preferensi Latihan**")
        c_bmi1, c_bmi2 = st.columns(2)
        tinggi_input = c_bmi1.number_input(
            "Tinggi Badan (cm)",
            min_value=120.0,
            max_value=220.0,
            value=float(prof["tinggi_cm"]),
            step=1.0,
            key="bmi_input_tinggi",
        )
        berat_input = c_bmi2.number_input(
            "Berat Badan Sekarang (kg)",
            min_value=30.0,
            max_value=200.0,
            value=float(prof["berat_kg"]),
            step=0.5,
            key="bmi_input_berat",
        )

        jk_idx = 0 if prof["jenis_kelamin"] == "Pria" else 1
        jenis_kelamin = st.radio("Jenis Kelamin", ["Pria", "Wanita"], index=jk_idx, horizontal=True)

        c_t1, c_t2 = st.columns(2)
        usia = c_t1.number_input("Usia (tahun)", min_value=14, max_value=80, value=int(prof["usia"]), step=1)
        target_bb_kg = c_t2.number_input(
            "Target Berat Badan (kg)",
            min_value=30.0,
            max_value=200.0,
            value=float(prof["target_bb_kg"]),
            step=0.5,
        )

        akt_label_awal = AKTIVITAS_REVERSE_MAP.get(prof["tingkat_aktivitas"], "Sedang")
        akt_opsi = list(AKTIVITAS_MAP.keys())
        akt_label = st.selectbox("Aktivitas Harian", akt_opsi, index=akt_opsi.index(akt_label_awal))
        st.caption(
            "Keterangan Aktivitas Harian:\n"
            f"- **Sedenter:** {AKTIVITAS_DESKRIPSI['Sedenter']}\n"
            f"- **Ringan:** {AKTIVITAS_DESKRIPSI['Ringan']}\n"
            f"- **Sedang:** {AKTIVITAS_DESKRIPSI['Sedang']}\n"
            f"- **Berat:** {AKTIVITAS_DESKRIPSI['Berat']}"
        )

        c_t3, c_t4 = st.columns(2)
        lvl_opsi = ["Pemula", "Menengah"]
        lvl_awal = prof["level"] if prof["level"] in lvl_opsi else "Pemula"
        level = c_t3.selectbox("Pengalaman Latihan", lvl_opsi, index=lvl_opsi.index(lvl_awal))

        lok_opsi = ["Home", "Gym"]
        lok_awal = prof.get("lokasi_latihan", "Home")
        lokasi_latihan = c_t4.selectbox(
            "Lokasi Latihan", lok_opsi, index=lok_opsi.index(lok_awal if lok_awal in lok_opsi else "Home")
        )

        c_t5, c_t6 = st.columns(2)
        jam_tidur = c_t5.number_input(
            "Tidur (jam/hari)",
            min_value=4.0,
            max_value=10.0,
            value=float(prof.get("jam_tidur", 7.0)),
            step=0.5,
        )
        durasi_minggu = c_t6.number_input(
            "Durasi Target (minggu)",
            min_value=2,
            max_value=24,
            value=int(prof.get("durasi_minggu", 8)),
            step=1,
        )

        if st.button("Cek & Simpan Profil", type="primary", width="stretch", key="btn_cek_simpan"):
            st.session_state["user_profile"].update(
                {
                    "tinggi_cm": float(tinggi_input),
                    "berat_kg": float(berat_input),
                    "jenis_kelamin": jenis_kelamin,
                    "usia": int(usia),
                    "target_bb_kg": float(target_bb_kg),
                    "tingkat_aktivitas": AKTIVITAS_MAP[akt_label],
                    "level": level,
                    "lokasi_latihan": lokasi_latihan,
                    "jam_tidur": float(jam_tidur),
                    "durasi_minggu": int(durasi_minggu),
                }
            )
            hasil_bmi = hitung_bmi(float(berat_input), float(tinggi_input))
            st.session_state["bmi_result"] = {
                **hasil_bmi,
                "tinggi_cm": float(tinggi_input),
                "berat_kg": float(berat_input),
            }
            baseline = _hitung_baseline_makro(st.session_state["user_profile"])
            st.session_state["macro_target"] = baseline
            st.session_state["tab2_cal_slider"] = _hitung_cal_slider_default(st.session_state["user_profile"])
            st.session_state["sim_berat_kg"] = float(berat_input)
            st.session_state["sim_target_bb_kg"] = float(target_bb_kg)
            st.session_state["sim_aktivitas"] = akt_label
            st.session_state["sim_durasi_minggu"] = int(durasi_minggu)
            st.session_state["rencana_tidur_input"] = float(jam_tidur)
            st.toast("Profil berhasil diperbarui dan target harian disesuaikan.")
            st.rerun()

    cur_id = st.session_state["selected_model"]
    cur_label = "Otomatis" if (cur_id == "auto" or cur_id not in model_lookup) else model_lookup[cur_id]["label"]
    prov_tag = PROVIDER_LABELS[active_provider]

    with st.expander("Mesin AI & API Key Sendiri (Opsional)", expanded=False):
        bar_info, bar_model = st.columns([5.2, 4.8])
        with bar_info:
            st.caption(f"Penyedia aktif: {prov_tag}")
        with bar_model:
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
            "Pilih asal penyedia API key terlebih dahulu sebelum memasukkan key. "
            "Key hanya disimpan di memori sesi browser ini dan tidak dikirim ke pihak lain."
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
            bc1, bc2 = st.columns(2)
            if bc1.button("Aktifkan API Key", type="primary", width="stretch", key="btn_byok_apply"):
                valid, pesan_val = validasi_format_api_key(prov_kode, input_key)
                if not valid:
                    st.error(pesan_val)
                else:
                    st.session_state["custom_provider"] = prov_kode
                    st.session_state["custom_api_key"] = input_key.strip()
                    st.session_state["selected_model"] = "auto"
                    st.success(pesan_val)
                    st.rerun()

            bc2.button("Hapus Key Sesi", width="stretch", key="btn_byok_clear", on_click=_clear_byok_session)
