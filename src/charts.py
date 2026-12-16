import pandas as pd
import plotly.graph_objects as go

from src.engine import parse_ukuran_porsi


def buat_grafik_proyeksi_bb(projection_df: pd.DataFrame | None, target_bb: float) -> go.Figure:
    """Membuat grafik garis proyeksi berat badan mingguan beserta garis target BB."""
    fig = go.Figure()

    if projection_df is not None and not projection_df.empty:
        fig.add_trace(
            go.Scatter(
                x=projection_df["minggu_ke"],
                y=projection_df["proyeksi_bb_kg"],
                mode="lines+markers",
                name="Proyeksi BB",
                line=dict(color="#0F57A9", width=3),
                marker=dict(size=7, color="#0F57A9"),
                hovertemplate="Minggu ke-%{x}<br>Proyeksi: <b>%{y:.2f} kg</b><extra></extra>",
            )
        )

    fig.add_hline(
        y=float(target_bb),
        line_dash="dash",
        line_color="#007B77",
        annotation_text=f"Target: {target_bb:.1f} kg",
        annotation_position="top left",
        annotation_font_color="#006B68",
    )

    fig.update_layout(
        title=dict(text="Proyeksi Berat Badan Mingguan (Estimasi Sederhana)", font=dict(size=14, color="#002258"), x=0, xanchor="left"),
        font=dict(color="#002258"),
        xaxis_title="Minggu Ke",
        yaxis_title="Berat Badan (kg)",
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=44, b=52),
        height=320,
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E2E8F0")
    fig.update_yaxes(showgrid=True, gridcolor="#E2E8F0")
    return fig


def buat_grafik_donat_makro(protein_g: float, karbo_g: float, lemak_g: float) -> go.Figure:
    """Membuat diagram donat proporsi kalori dan gramasi Protein, Karbohidrat, dan Lemak."""
    p_g = max(float(protein_g), 0.0)
    k_g = max(float(karbo_g), 0.0)
    l_g = max(float(lemak_g), 0.0)

    kkal_p = p_g * 4.0
    kkal_k = k_g * 4.0
    kkal_l = l_g * 9.0

    labels = [
        f"Protein ({p_g:.0f} g)",
        f"Karbohidrat ({k_g:.0f} g)",
        f"Lemak ({l_g:.0f} g)",
    ]
    values = [kkal_p, kkal_k, kkal_l]
    grams = [p_g, k_g, l_g]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values if sum(values) > 0 else [1, 1, 1],
                hole=0.52,
                customdata=grams,
                marker=dict(
                    colors=["#0F57A9", "#03C7C0", "#002258"],
                    line=dict(color="#FFFFFF", width=2),
                ),
                textinfo="percent",
                textposition="inside",
                insidetextorientation="horizontal",
                insidetextfont=dict(color=["#FFFFFF", "#002258", "#FFFFFF"], size=12),
                outsidetextfont=dict(color="#002258", size=12),
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Kalori: %{value:.0f} kkal (%{percent})<br>"
                    "Berat: %{customdata:.1f} g<extra></extra>"
                ),
            )
        ]
    )

    fig.update_layout(
        title=dict(text="Proporsi Kalori & Gramasi Makronutrisi", font=dict(size=14, color="#002258"), x=0, xanchor="left"),
        font=dict(color="#002258"),
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=44, b=56),
        height=320,
        showlegend=True,
        legend=dict(orientation="h", yanchor="top", y=-0.06, xanchor="center", x=0.5),
    )
    return fig


def buat_grafik_eksplorasi_makanan(
    df_makanan: pd.DataFrame,
    kolom_metrik: str = "protein_g",
    label_metrik: str = "Protein",
    satuan_metrik: str = "g",
    satuan_basis: str = "g",
) -> go.Figure:
    """Membuat grafik batang horizontal Top 10 makanan/minuman berdasarkan metrik per 100 g atau 100 ml."""
    judul = f"Top 10 {label_metrik} per 100 {satuan_basis}"
    fig = go.Figure()

    if df_makanan is None or df_makanan.empty or kolom_metrik not in df_makanan.columns:
        fig.update_layout(
            title=judul,
            font=dict(color="#002258"),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=330,
        )
        return fig

    df = df_makanan.copy()
    if "porsi_berat" in df.columns:
        ukuran_std = pd.to_numeric(df["porsi_berat"], errors="coerce").replace(0, pd.NA)
    else:
        ukuran_std = df["porsi_standar"].map(lambda x: parse_ukuran_porsi(str(x))[0]).replace(0, pd.NA)
    df["nilai_per_100"] = (pd.to_numeric(df[kolom_metrik], errors="coerce") / ukuran_std * 100.0).fillna(0.0)
    top10 = df.sort_values("nilai_per_100", ascending=False).head(10).iloc[::-1]
    kat_col = "kategori_label" if "kategori_label" in top10.columns else "kategori"
    tick_labels = [n if len(n) <= 20 else n[:17].rstrip() + "..." for n in top10["nama_makanan"].astype(str)]

    fig.add_trace(
        go.Bar(
            x=top10["nilai_per_100"].round(1),
            y=top10["nama_makanan"],
            orientation="h",
            marker_color="#0F57A9",
            text=top10["nilai_per_100"].round(1),
            texttemplate=f"%{{text:.1f}} {satuan_metrik}",
            textposition="outside",
            cliponaxis=False,
            customdata=top10[[kolom_metrik, "porsi_standar", kat_col, "nama_makanan"]],
            hovertemplate=(
                "<b>%{customdata[3]}</b> (%{customdata[2]})<br>"
                f"Per 100 {satuan_basis}: <b>%{{x:.1f}} {satuan_metrik}</b><br>"
                f"Per porsi (%{{customdata[1]}}): %{{customdata[0]:.1f}} {satuan_metrik}<extra></extra>"
            ),
        )
    )

    max_x = float(top10["nilai_per_100"].max()) if not top10.empty else 10.0
    fig.update_layout(
        title=dict(text=judul, font=dict(size=14, color="#002258"), x=0, xanchor="left"),
        font=dict(color="#002258"),
        xaxis_title=f"{label_metrik} ({satuan_metrik}) per 100 {satuan_basis}",
        yaxis_title="",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=48, t=44, b=44),
        height=360,
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E2E8F0", range=[0, max(max_x * 1.25, 1.0)])
    fig.update_yaxes(
        automargin=True,
        tickmode="array",
        tickvals=top10["nama_makanan"].tolist(),
        ticktext=tick_labels,
        tickfont=dict(size=11),
    )
    return fig


def buat_grafik_progres_berat(
    riwayat_progres: list[dict] | None,
    berat_awal: float,
    target_bb: float,
) -> go.Figure:
    """Membuat grafik garis perkembangan berat badan aktual terhadap berat awal dan target."""
    fig = go.Figure()
    riwayat = sorted(list(riwayat_progres or []), key=lambda x: str(x.get("tanggal", "")))

    if riwayat:
        x_labels: list[str] = []
        counts: dict[str, int] = {}
        y_vals: list[float] = []
        for item in riwayat:
            tgl = str(item.get("tanggal", "-"))
            counts[tgl] = counts.get(tgl, 0) + 1
            lbl = tgl if counts[tgl] == 1 else f"{tgl} (#{counts[tgl]})"
            x_labels.append(lbl)
            y_vals.append(float(item.get("berat_kg", berat_awal)))
    else:
        x_labels = ["Awal"]
        y_vals = [float(berat_awal)]

    fig.add_trace(
        go.Scatter(
            x=x_labels,
            y=y_vals,
            mode="lines+markers",
            name="Berat Aktual",
            line=dict(color="#0F57A9", width=3),
            marker=dict(size=8, color="#0F57A9"),
            hovertemplate="%{x}<br>Berat: <b>%{y:.1f} kg</b><extra></extra>",
        )
    )

    fig.add_hline(
        y=float(berat_awal),
        line_dash="dot",
        line_color="#64748B",
        annotation_text=f"Awal: {float(berat_awal):.1f} kg",
        annotation_position="bottom left",
        annotation_font_color="#475569",
    )
    fig.add_hline(
        y=float(target_bb),
        line_dash="dash",
        line_color="#007B77",
        annotation_text=f"Target: {float(target_bb):.1f} kg",
        annotation_position="top left",
        annotation_font_color="#006B68",
    )

    fig.update_layout(
        title=dict(text="Perkembangan Berat Badan Aktual", font=dict(size=14, color="#002258"), x=0, xanchor="left"),
        font=dict(color="#002258"),
        xaxis_title="Tanggal Check-in",
        yaxis_title="Berat Badan (kg)",
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=44, b=52),
        height=320,
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E2E8F0", type="category")
    fig.update_yaxes(showgrid=True, gridcolor="#E2E8F0")
    return fig
