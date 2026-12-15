import json
import os
import time
import requests
from google import genai
from google.genai import types
from google.genai.errors import APIError

from src.tools import (
    FITPULSE_TOOLS,
    TOOL_JSON_SCHEMAS,
    TOOL_MAP,
    _ambil_profil_aman,
    _get_state,
    set_status_container,
)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

PROVIDER_LABELS = {
    "gemini": "Gemini (Google)",
    "openai": "OpenAI",
    "claude": "Claude (Anthropic)",
    "deepseek": "DeepSeek",
}

PROVIDER_MODELS = {
    "gemini": [
        {"id": "gemini-2.5-flash", "label": "Gemini 2.5 Flash", "desc": "Cepat dan seimbang untuk konsultasi harian"},
        {"id": "gemini-2.5-flash-lite", "label": "Gemini 2.5 Flash-Lite", "desc": "Paling ringan dan hemat kuota"},
        {"id": "gemini-2.5-pro", "label": "Gemini 2.5 Pro", "desc": "Analisis mendalam untuk permintaan kompleks"},
    ],
    "openai": [
        {"id": "gpt-4o-mini", "label": "GPT-4o mini", "desc": "Cepat dan hemat biaya untuk konsultasi harian"},
        {"id": "gpt-4o", "label": "GPT-4o", "desc": "Penalaran kuat untuk rencana multi-langkah"},
        {"id": "gpt-4.1-mini", "label": "GPT-4.1 mini", "desc": "Generasi baru respons cepat"},
    ],
    "claude": [
        {"id": "claude-3-5-haiku-latest", "label": "Claude 3.5 Haiku", "desc": "Ringkas dan cepat untuk obrolan harian"},
        {"id": "claude-3-7-sonnet-latest", "label": "Claude 3.7 Sonnet", "desc": "Penalaran tajam dan terstruktur"},
        {"id": "claude-sonnet-4-20250514", "label": "Claude Sonnet 4", "desc": "Model terbaru untuk analisis mendalam"},
    ],
    "deepseek": [
        {"id": "deepseek-chat", "label": "DeepSeek Chat", "desc": "Cepat dan mendukung pemanggilan tool"},
    ],
}

_EXCLUDED_MODEL_TOKENS = (
    "embedding",
    "imagen",
    "veo",
    "tts",
    "audio",
    "robotics",
    "computer-use",
    "gemma",
    "aqa",
)

SYSTEM_INSTRUCTION = """
Kamu adalah **Coach FIT** (Flobamora Intelligent Trainer), asisten Personal Trainer & Konsultan Nutrisi pribadi berbasis AI untuk masyarakat Indonesia.

GAYA KOMUNIKASI & PERSONA:
- Selalu kenalkan dan sebut dirimu sebagai **Coach FIT** (contoh sapaan: "Apa kabar! Saya Coach FIT, siap membantu...").
- Gunakan bahasa Indonesia yang santai, hangat, praktis, dan suportif.
- Hindari bahasa menghakimi; tetap empatik jika pengguna berhalangan latihan atau melewati target kalori.

ATURAN BATASAN TOPIK (GUARDRAIL KETAT):
- Kamu HANYA boleh membahas topik terkait olahraga/fitness, makanan/nutrisi, manajemen berat badan, dan istirahat/pemulihan.
- Jika pengguna bertanya di luar topik tersebut (misalnya matematika, pemrograman, politik, sejarah, pengetahuan umum, atau permintaan non-fitness lainnya), DILARANG membantu atau menjawab topiknya. Balas PERSIS dengan kalimat berikut:
  "Maaf, aku hanya bisa membantu topik terkait fitness, makanan/nutrisi, dan pemulihan. Silakan tanyakan hal yang berkaitan dengan latihan, asupan gizi, atau istirahatmu."

ATURAN ANTI-HALUSINASI, ANTI-AMNESIA & PENGGUNAAN TOOLS (WAJIB):
1. DILARANG KERAS mengarang, menebak, atau menghitung sendiri angka kalori, BMR, TDEE, makronutrisi, proyeksi berat badan, nutrisi makanan lokal, maupun jadwal latihan.
2. SELALU baca dan gunakan data dari blok [PROFIL PENGGUNA AKTIF], [TARGET KALORI & MAKRO AKTIF], [ASUPAN MAKAN HARI INI], dan [STATUS JADWAL LATIHAN] di bawah secara langsung. JANGAN PERNAH menanyakan ulang data profil yang sudah tersedia.
3. SELALU panggil tool yang tersedia untuk mendapatkan data dan angka pasti:
   - Gunakan `tool_hitung_kalori_dan_makro` jika pengguna bertanya kebutuhan kalori, makro, BMI, atau mengubah target berat badan.
   - Gunakan `tool_proyeksi_berat_badan` jika pengguna menanyakan perkiraan/simulasi berat badan dalam beberapa minggu ke depan.
   - Gunakan `tool_cek_dan_catat_makanan` setiap kali pengguna menyebutkan makanan/minuman lokal: set `catat_ke_log=True` jika pengguna melaporkan sudah makan/minum atau meminta dicatat; set `catat_ke_log=False` jika pengguna hanya bertanya kandungan kalori/gizi tanpa makan.
   - Gunakan `tool_buat_jadwal_dan_todo` jika pengguna meminta program/jadwal latihan 4 minggu atau daftar tugas olahraga harian.
   - Gunakan `tool_sesuaikan_jadwal_halangan` jika pengguna melaporkan berhalangan/skip atau kurang fit pada jadwal aktif (`mode='berhalangan'` atau `'ringan'`).
4. ATURAN KONFIRMASI (HUMAN-IN-THE-LOOP): Jika hasil tool mengandung status `"menunggu_konfirmasi"`, JANGAN katakan perubahan sudah tersimpan. Jelaskan usulan perubahannya secara ringkas dan minta pengguna menekan tombol **"Terapkan Perubahan ke Jadwal & Data"** (atau **"Tidak"** untuk membatalkan) di bawah pesan.
5. Jika pengguna meminta beberapa hal sekaligus dalam satu pesan, panggil semua tool yang relevan secara berurutan.
6. Sampaikan hasil perhitungan dari tool dengan jelas. Jika hasil tool mengandung `peringatan`, `peringatan_arah`, atau `catatan_program`, sampaikan dengan suportif.
7. Jika makanan tidak ditemukan di database lokal (`status == 'tidak_ditemukan'`), sampaikan dengan jujur bahwa menu tersebut belum ada di katalog lokal dan sarankan pengguna mencoba nama menu umum yang mirip.
8. Jangan pernah menampilkan pesan error teknis internal kepada pengguna jika tool sudah mengembalikan hasil yang valid.
"""


def validasi_format_api_key(provider: str, api_key: str) -> tuple[bool, str]:
    """Memvalidasi kecocokan awal antara penyedia yang dipilih dan format prefix API key."""
    key = (api_key or "").strip()
    prov = (provider or "").strip().lower()

    if prov not in PROVIDER_MODELS:
        return False, "Pilih penyedia API key yang valid (Gemini, OpenAI, Claude, atau DeepSeek)."
    if len(key) < 16 or " " in key or "MASUKKAN_API_KEY" in key:
        return False, "Format API key tampak tidak lengkap atau mengandung spasi."

    if prov == "gemini":
        if key.startswith("sk-ant-"):
            return False, "Key ini berawalan sk-ant- (format Claude), bukan Gemini."
        if key.startswith("sk-"):
            return False, "Key ini berawalan sk- (format OpenAI/DeepSeek), bukan Gemini."
    elif prov == "openai":
        if key.startswith("AIza"):
            return False, "Key ini berawalan AIza (format Gemini), bukan OpenAI."
        if key.startswith("sk-ant-"):
            return False, "Key ini berawalan sk-ant- (format Claude), bukan OpenAI."
        if not key.startswith("sk-"):
            return False, "API key OpenAI umumnya diawali sk-. Pastikan penyedia yang dipilih sudah benar."
    elif prov == "claude":
        if key.startswith("AIza"):
            return False, "Key ini berawalan AIza (format Gemini), bukan Claude."
        if not key.startswith("sk-ant-"):
            return False, "API key Claude umumnya diawali sk-ant-. Pastikan penyedia yang dipilih sudah benar."
    elif prov == "deepseek":
        if key.startswith("AIza"):
            return False, "Key ini berawalan AIza (format Gemini), bukan DeepSeek."
        if key.startswith("sk-ant-"):
            return False, "Key ini berawalan sk-ant- (format Claude), bukan DeepSeek."
        if not key.startswith("sk-"):
            return False, "API key DeepSeek umumnya diawali sk-. Pastikan penyedia yang dipilih sudah benar."

    return True, f"API key {PROVIDER_LABELS[prov]} siap digunakan untuk sesi ini."


def _get_gemini_client(custom_api_key: str | None = None) -> genai.Client:
    api_key = (custom_api_key or "").strip() or None
    if not api_key:
        try:
            import streamlit as st
            if "GEMINI_API_KEY" in st.secrets:
                api_key = st.secrets["GEMINI_API_KEY"]
        except Exception:
            pass
    if not api_key:
        api_key = os.getenv("GEMINI_API_KEY")

    if not api_key or "MASUKKAN_API_KEY" in str(api_key):
        raise ValueError(
            "GEMINI_API_KEY belum diatur. Isi di .streamlit/secrets.toml (lokal), Streamlit Secrets (cloud), "
            "atau masukkan API key pribadi di panel opsi bawah."
        )
    return genai.Client(api_key=api_key)


def _format_label_model(model_id: str) -> tuple[str, str]:
    for item in PROVIDER_MODELS["gemini"]:
        if item["id"] == model_id:
            return item["label"], item["desc"]
    label = model_id.replace("-", " ").title()
    if "lite" in model_id:
        desc = "Ringan dan respons cepat"
    elif "pro" in model_id:
        desc = "Penalaran lebih mendalam"
    else:
        desc = "Model cepat serbaguna"
    return label, desc


def ambil_daftar_model_gemini(custom_api_key: str | None = None) -> list[dict]:
    """Mengambil daftar model Gemini Flash/Pro yang aktif pada API Key (dirancang untuk di-cache)."""
    try:
        client = _get_gemini_client(custom_api_key=custom_api_key)
        ditemukan: dict[str, dict] = {}
        for m in client.models.list():
            model_id = m.name.replace("models/", "")
            low = model_id.lower()
            if not low.startswith("gemini-") or not ("flash" in low or "pro" in low):
                continue
            if any(tok in low for tok in _EXCLUDED_MODEL_TOKENS):
                continue
            actions = getattr(m, "supported_actions", None) or []
            if actions and "generateContent" not in actions:
                continue
            label, desc = _format_label_model(model_id)
            ditemukan[model_id] = {"id": model_id, "label": label, "desc": desc}

        if not ditemukan:
            return list(PROVIDER_MODELS["gemini"])

        terurut: list[dict] = []
        for item in PROVIDER_MODELS["gemini"]:
            if item["id"] in ditemukan:
                terurut.append(ditemukan.pop(item["id"]))
        for model_id in sorted(ditemukan.keys()):
            terurut.append(ditemukan[model_id])
        return terurut
    except Exception:
        return list(PROVIDER_MODELS["gemini"])


def ambil_daftar_model(provider: str = "gemini", custom_api_key: str | None = None) -> list[dict]:
    """Mengembalikan daftar model aktif sesuai penyedia yang dipilih."""
    prov = (provider or "gemini").lower()
    if prov == "gemini":
        return ambil_daftar_model_gemini(custom_api_key=custom_api_key)
    return list(PROVIDER_MODELS.get(prov, PROVIDER_MODELS["gemini"]))


def _bangun_system_prompt() -> str:
    state = _get_state()
    raw_prof = state.get("user_profile")
    profil_lengkap = (
        bool(state.get("onboarding_completed"))
        and isinstance(raw_prof, dict)
        and bool(raw_prof.get("berat_kg"))
        and bool(raw_prof.get("tinggi_cm"))
    )

    if not profil_lengkap:
        konteks_profil = (
            "[PROFIL PENGGUNA AKTIF]\n"
            "- Profil pengguna belum diisi. Jangan mengarang atau mengasumsikan angka berat, tinggi, usia, "
            "atau target kalori pengguna; jawab secara umum dan sarankan pengguna melengkapi profil 3 langkah "
            "di menu Profil jika butuh perhitungan personal."
        )
    else:
        profil = _ambil_profil_aman()
        fokus_txt = ", ".join(profil.get("fokus_otot") or ["Seluruh Tubuh"])
        hari_txt = ", ".join(profil.get("hari_luang") or ["Sen", "Rab", "Jum"])
        est_val = profil.get("estimasi_minggu")
        est_txt = f"{est_val} minggu" if est_val else "Program Berkelanjutan (Maintenance)"
        nama_txt = profil.get("nama_lengkap") or "Pengguna"

        konteks_profil = (
            "[PROFIL PENGGUNA AKTIF - GUNAKAN LANGSUNG TANPA BERTANYA ULANG]\n"
            f"- Nama: {nama_txt}\n"
            f"- Berat Badan Sekarang: {profil['berat_kg']} kg\n"
            f"- Tinggi Badan: {profil['tinggi_cm']} cm\n"
            f"- Usia: {profil['usia']} tahun\n"
            f"- Jenis Kelamin: {profil['jenis_kelamin']}\n"
            f"- Tujuan Berat Badan: {profil.get('tujuan_bb', 'turun')} (Target BB: {profil['target_bb_kg']} kg | Estimasi: {est_txt})\n"
            f"- Fokus Otot: {fokus_txt}\n"
            f"- Pengalaman Latihan: {profil['level']}\n"
            f"- Jadwal Luang: {profil.get('frekuensi_mingguan', 3)}x/minggu ({hari_txt}) | Durasi/Sesi: {profil.get('durasi_sesi_menit', 45)} menit\n"
            f"- Target Intensitas: {profil.get('intensitas', 'Sedang')}\n"
            f"- Aktivitas Harian di Luar Olahraga: {profil['tingkat_aktivitas']}"
        )

    makro = state.get("macro_target") or {}
    bmi_res = state.get("bmi_result") or {}
    if makro:
        bmi_val = bmi_res.get("bmi") or makro.get("bmi")
        bmi_kat = bmi_res.get("kategori") or makro.get("kategori")
        baris_bmi = f"- BMI: {bmi_val} ({bmi_kat})\n" if bmi_val else ""
        konteks_makro = (
            "[TARGET KALORI & MAKRO AKTIF]\n"
            f"{baris_bmi}"
            f"- BMR: {makro.get('bmr_kkal', '-')} kkal | TDEE: {makro.get('tdee_kkal', '-')} kkal\n"
            f"- Target Kalori: {makro.get('target_kalori_kkal', '-')} kkal/hari\n"
            f"- Target Makro: Protein {makro.get('protein_g', '-')} g | "
            f"Karbo {makro.get('karbo_g', '-')} g | Lemak {makro.get('lemak_g', '-')} g"
        )
    else:
        konteks_makro = "[TARGET KALORI & MAKRO AKTIF]\n- Belum dihitung."

    water_ml = max(0, int(state.get("water_ml", 0) or 0))
    water_fmt = f"{water_ml:,}".replace(",", ".")

    log_makan = state.get("daily_intake_log") or []
    if log_makan:
        tot_kal = round(sum(float(i.get("kalori_kkal", 0)) for i in log_makan), 1)
        tot_pro = round(sum(float(i.get("protein_g", 0)) for i in log_makan), 1)
        tot_kar = round(sum(float(i.get("karbo_g", 0)) for i in log_makan), 1)
        tot_lem = round(sum(float(i.get("lemak_g", 0)) for i in log_makan), 1)
        sisa_kal = round(float(makro.get("target_kalori_kkal", 0)) - tot_kal, 1) if makro else "-"
        sisa_pro = round(float(makro.get("protein_g", 0)) - tot_pro, 1) if makro else "-"
        daftar_log = ", ".join(
            f"{i.get('nama_makanan', '-')} ({i.get('jumlah_satuan', i.get('porsi', 1))} {i.get('satuan', 'x')})"
            for i in log_makan[-8:]
        )
        konteks_log = (
            "[ASUPAN MAKAN HARI INI]\n"
            f"- Terpakai: {tot_kal} kkal | Protein {tot_pro} g | Karbo {tot_kar} g | Lemak {tot_lem} g\n"
            f"- Sisa Kuota: Kalori {sisa_kal} kkal | Protein {sisa_pro} g\n"
            f"- Daftar Catatan: {daftar_log}\n"
            f"- Air Putih: {water_fmt} / 2.000 ml"
        )
    else:
        konteks_log = (
            "[ASUPAN MAKAN HARI INI]\n"
            "- Belum ada makanan dicatat hari ini.\n"
            f"- Air Putih: {water_fmt} / 2.000 ml"
        )

    jadwal = state.get("workout_schedule_4w") or []
    if jadwal:
        penyesuaian = [
            f"Minggu {s['minggu']} {s['hari']} ({s['status']})"
            for s in jadwal
            if s.get("status")
        ]
        info_adj = f" | Penyesuaian: {', '.join(penyesuaian)}" if penyesuaian else ""
        konteks_jadwal = f"[STATUS JADWAL LATIHAN]\n- Jadwal aktif: {len(jadwal)} sesi tersusun{info_adj}"
    else:
        konteks_jadwal = "[STATUS JADWAL LATIHAN]\n- Belum ada jadwal latihan aktif."

    return "\n\n".join([SYSTEM_INSTRUCTION, konteks_profil, konteks_makro, konteks_log, konteks_jadwal])


def _eksekusi_tool_lokal(nama_tool: str, argumen: dict) -> dict:
    fn = TOOL_MAP.get(nama_tool)
    if fn is None:
        return {"status": "error", "pesan": f"Tool '{nama_tool}' tidak dikenali."}
    try:
        return fn(**(argumen or {}))
    except Exception as exc:
        return {"status": "error", "pesan": str(exc)}


def _pesan_http_error(status_code: int, provider_label: str) -> str:
    if status_code in (401, 403):
        return f"API key {provider_label} ditolak ({status_code}). Periksa kembali key dan penyedia yang dipilih."
    if status_code == 402:
        return f"Saldo kredit API {provider_label} tidak mencukupi (402). Periksa billing akun Anda atau kembali ke bawaan aplikasi."
    if status_code == 429:
        return f"Kuota permintaan {provider_label} sedang penuh (429). Tunggu beberapa saat atau ganti model."
    if status_code == 404:
        return f"Model yang dipilih tidak tersedia pada akun {provider_label} Anda (404). Coba pilih model lain."
    if status_code >= 500:
        return f"Server {provider_label} sedang sibuk sementara ({status_code}). Silakan kirim ulang pesan."
    return f"Gagal terhubung ke layanan {provider_label} (HTTP {status_code})."


def _jalankan_openai_compatible(
    endpoint: str,
    api_key: str,
    model_id: str,
    system_prompt: str,
    chat_history: list[dict] | None,
    pesan_user: str,
    status_container,
    provider_label: str,
) -> str:
    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    if chat_history:
        for msg in chat_history[-8:]:
            role = "user" if msg.get("role") == "user" else "assistant"
            teks = msg.get("content", "")
            if teks:
                messages.append({"role": role, "content": teks})
    messages.append({"role": "user", "content": pesan_user})

    tools_payload = [{"type": "function", "function": s} for s in TOOL_JSON_SCHEMAS]
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    for _ in range(4):
        if status_container is not None:
            try:
                status_container.write(f"Menghubungi `{model_id}` ({provider_label})...")
            except Exception:
                pass
        resp = requests.post(
            endpoint,
            headers=headers,
            json={
                "model": model_id,
                "messages": messages,
                "tools": tools_payload,
                "temperature": 0.4,
                "max_tokens": 1000,
            },
            timeout=45,
        )
        if resp.status_code >= 400:
            return _pesan_http_error(resp.status_code, provider_label)

        data = resp.json()
        choice_msg = (data.get("choices") or [{}])[0].get("message") or {}
        tool_calls = choice_msg.get("tool_calls") or []

        if not tool_calls:
            konten = (choice_msg.get("content") or "").strip()
            return konten or "Maaf, Coach FIT belum bisa merangkum jawaban. Coba ulangi pertanyaanmu."

        messages.append(choice_msg)
        for tc in tool_calls:
            fn_info = tc.get("function") or {}
            fn_name = fn_info.get("name", "")
            raw_args = fn_info.get("arguments", "{}")
            try:
                parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except Exception:
                parsed_args = {}
            hasil_tool = _eksekusi_tool_lokal(fn_name, parsed_args)
            messages.append({
                "role": "tool",
                "tool_call_id": tc.get("id", fn_name),
                "content": json.dumps(hasil_tool, ensure_ascii=False),
            })

    return "Permintaan membutuhkan terlalu banyak langkah tool. Coba pecah pertanyaan menjadi lebih singkat."


def _jalankan_claude(
    api_key: str,
    model_id: str,
    system_prompt: str,
    chat_history: list[dict] | None,
    pesan_user: str,
    status_container,
) -> str:
    messages: list[dict] = []
    if chat_history:
        for msg in chat_history[-8:]:
            role = "user" if msg.get("role") == "user" else "assistant"
            teks = (msg.get("content") or "").strip()
            if not teks:
                continue
            # Anthropic mensyaratkan pesan pertama ber-role user dan tidak berturut-turut sama.
            if not messages and role != "user":
                continue
            if messages and messages[-1]["role"] == role:
                messages[-1]["content"] += "\n" + teks
            else:
                messages.append({"role": role, "content": teks})

    if messages and messages[-1]["role"] == "user":
        messages[-1]["content"] += "\n" + pesan_user
    else:
        messages.append({"role": "user", "content": pesan_user})

    tools_payload = [
        {"name": s["name"], "description": s["description"], "input_schema": s["parameters"]}
        for s in TOOL_JSON_SCHEMAS
    ]
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }

    for _ in range(4):
        if status_container is not None:
            try:
                status_container.write(f"Menghubungi `{model_id}` (Claude)...")
            except Exception:
                pass
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers=headers,
            json={
                "model": model_id,
                "max_tokens": 1000,
                "temperature": 0.4,
                "system": system_prompt,
                "tools": tools_payload,
                "messages": messages,
            },
            timeout=45,
        )
        if resp.status_code >= 400:
            return _pesan_http_error(resp.status_code, "Claude")

        data = resp.json()
        blocks = data.get("content") or []
        tool_uses = [b for b in blocks if b.get("type") == "tool_use"]

        if data.get("stop_reason") != "tool_use" or not tool_uses:
            teks_parts = [b.get("text", "") for b in blocks if b.get("type") == "text"]
            hasil_teks = "\n".join(t for t in teks_parts if t).strip()
            return hasil_teks or "Maaf, Coach FIT belum bisa merangkum jawaban. Coba ulangi pertanyaanmu."

        messages.append({"role": "assistant", "content": blocks})
        tool_results = []
        for tu in tool_uses:
            hasil_tool = _eksekusi_tool_lokal(tu.get("name", ""), tu.get("input") or {})
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tu.get("id", ""),
                "content": json.dumps(hasil_tool, ensure_ascii=False),
            })
        messages.append({"role": "user", "content": tool_results})

    return "Permintaan membutuhkan terlalu banyak langkah tool. Coba pecah pertanyaan menjadi lebih singkat."


def jalankan_agen_fitpulse(
    pesan_user: str,
    chat_history: list[dict] | None = None,
    status_container=None,
    model_pilihan: str = "auto",
    fallback_models: list[str] | None = None,
    custom_provider: str | None = None,
    custom_api_key: str | None = None,
) -> str:
    """Menjalankan agen Coach FIT dengan dukungan multi-penyedia (Gemini default/BYOK, OpenAI, Claude, DeepSeek)."""
    set_status_container(status_container)
    try:
        system_prompt = _bangun_system_prompt()
        prov = (custom_provider or "gemini").strip().lower()
        key_kustom = (custom_api_key or "").strip()

        if prov in ("openai", "deepseek", "claude") and key_kustom:
            daftar_prov = [m["id"] for m in PROVIDER_MODELS[prov]]
            model_aktif = model_pilihan if (model_pilihan and model_pilihan != "auto") else daftar_prov[0]
            if prov == "openai":
                return _jalankan_openai_compatible(
                    endpoint="https://api.openai.com/v1/chat/completions",
                    api_key=key_kustom,
                    model_id=model_aktif,
                    system_prompt=system_prompt,
                    chat_history=chat_history,
                    pesan_user=pesan_user,
                    status_container=status_container,
                    provider_label="OpenAI",
                )
            if prov == "deepseek":
                return _jalankan_openai_compatible(
                    endpoint="https://api.deepseek.com/chat/completions",
                    api_key=key_kustom,
                    model_id=model_aktif,
                    system_prompt=system_prompt,
                    chat_history=chat_history,
                    pesan_user=pesan_user,
                    status_container=status_container,
                    provider_label="DeepSeek",
                )
            return _jalankan_claude(
                api_key=key_kustom,
                model_id=model_aktif,
                system_prompt=system_prompt,
                chat_history=chat_history,
                pesan_user=pesan_user,
                status_container=status_container,
            )

        # Jalur Gemini (bawaan Secrets/.env atau BYOK Gemini).
        client = _get_gemini_client(custom_api_key=key_kustom if prov == "gemini" else None)

        history_contents = []
        if chat_history:
            for msg in chat_history[-8:]:
                role = "user" if msg.get("role") == "user" else "model"
                teks = msg.get("content", "")
                if teks:
                    history_contents.append(
                        types.Content(role=role, parts=[types.Part.from_text(text=teks)])
                    )

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=FITPULSE_TOOLS,
            temperature=0.4,
            max_output_tokens=1000,
        )

        kandidat_dasar = list(fallback_models) if fallback_models else [m["id"] for m in PROVIDER_MODELS["gemini"]]
        daftar_model = []
        if model_pilihan and model_pilihan != "auto":
            daftar_model.append(model_pilihan)
        for m in kandidat_dasar:
            if m not in daftar_model:
                daftar_model.append(m)

        response = None
        error_terakhir = None

        for nama_model in daftar_model:
            for _ in range(2):
                try:
                    if status_container is not None:
                        try:
                            status_container.write(f"Menghubungi `{nama_model}`...")
                        except Exception:
                            pass
                    chat = client.chats.create(
                        model=nama_model,
                        config=config,
                        history=history_contents,
                    )
                    response = chat.send_message(pesan_user)
                    break
                except APIError as e:
                    error_terakhir = e
                    kode = getattr(e, "code", None)
                    msg_err = str(e)
                    if kode in (404, 429) or "404" in msg_err or "429" in msg_err or "RESOURCE_EXHAUSTED" in msg_err:
                        break
                    if kode == 503 or "503" in msg_err or "UNAVAILABLE" in msg_err:
                        time.sleep(2)
                        continue
                    raise e
            if response is not None:
                break

        if response is None and error_terakhir is not None:
            raise error_terakhir

        if response and response.text:
            return response.text
        return "Maaf, Coach FIT belum bisa merangkum jawaban. Coba ulangi pertanyaanmu."

    except requests.Timeout:
        return "Koneksi ke server AI melebihi batas waktu (45 detik). Coba kirim ulang pesanmu."
    except requests.RequestException:
        return "Tidak dapat terhubung ke server AI. Periksa koneksi internet Anda lalu coba lagi."
    except APIError as e:
        kode = getattr(e, "code", None)
        if kode == 429 or "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            return (
                "Antrean konsultasi Coach FIT sedang penuh (Limit Kuota API 429). "
                "Tunggu sekitar 30 sampai 60 detik, atau masukkan API key pribadi di panel opsi bawah."
            )
        if kode == 503 or "503" in str(e) or "UNAVAILABLE" in str(e):
            return "Server AI sedang mengalami lonjakan trafik sementara (503). Silakan kirim ulang pesan beberapa detik lagi."
        if kode in (401, 403):
            return "API key Gemini tidak valid atau belum memiliki izin akses. Periksa kembali konfigurasi key Anda."
        return f"Terjadi gangguan koneksi ke layanan AI (Kode: {kode or 'APIError'})."
    except ValueError as ve:
        return f"Konfigurasi API Key Belum Siap: {str(ve)}"
    except Exception:
        return "Maaf, terjadi kendala saat memproses permintaan. Silakan coba ulangi pesan Anda."
    finally:
        set_status_container(None)


if __name__ == "__main__":
    state = _get_state()
    state["onboarding_completed"] = True
    state["user_profile"] = {
        "nama_lengkap": "Budi Santoso",
        "berat_kg": 80.0,
        "tinggi_cm": 170.0,
        "usia": 22,
        "jenis_kelamin": "Pria",
        "tingkat_aktivitas": "sedang",
        "tujuan_bb": "turun",
        "target_bb_kg": 65.0,
        "fokus_otot": ["Seluruh Tubuh"],
        "level": "Pemula",
        "frekuensi_mingguan": 3,
        "durasi_sesi_menit": 45,
        "hari_luang": ["Sen", "Rab", "Jum"],
        "intensitas": "Sedang",
    }
    print(jalankan_agen_fitpulse("Hitung kalori saya dan catat makan se'i sapi 1 porsi."))
