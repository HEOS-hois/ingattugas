from datetime import date, timedelta
import streamlit as st

from logika import (
    Tugas,
    TugasKelompok,
    hitung_progres,
    hitung_sisa_hari,
    hitung_total_exp,
    info_rank_berikutnya,
    kelompokkan_per_matkul,
    muat_data,
    simpan_data,
    susun_rencana,
    tentukan_rank,
    tentukan_status,
)

# Konfigurasi halaman
st.set_page_config(
    page_title="IngatTugas - Pengingat Tugas Kuliah",
    page_icon="📚",
    layout="wide",
)

# Inisialisasi data tugas & notifikasi EXP di session_state
if "daftar_tugas" not in st.session_state:
    st.session_state.daftar_tugas = muat_data()

if "notifikasi_exp" not in st.session_state:
    st.session_state.notifikasi_exp = None


# =========================================================
# FUNGSI TAMPILAN UTAMA (tampil_peringatan & tampil_daftar)
# =========================================================
def tampil_peringatan(daftar_tugas):
    """Menampilkan kotak peringatan untuk tugas Mendesak (<= 2 hari) atau Terlambat."""
    tugas_darurat = []
    for tugas in daftar_tugas:
        if not tugas.selesai:
            sisa = hitung_sisa_hari(tugas.tenggat)
            if sisa <= 2:
                tugas_darurat.append((tugas, sisa))

    if tugas_darurat:
        tugas_darurat.sort(key=lambda item: item[1])
        pesan_baris = []
        for tugas, sisa in tugas_darurat:
            if sisa < 0:
                ket_waktu = f"Terlambat {abs(sisa)} hari"
            elif sisa == 0:
                ket_waktu = "Tenggat HARI INI"
            else:
                ket_waktu = f"Tenggat {sisa} hari lagi"
            pesan_baris.append(
                f"- **{tugas.nama}** ({tugas.mata_kuliah}) — *{ket_waktu}*"
            )

        st.error(
            "⚠️ **Peringatan Tugas Mendesak (≤ 2 Hari):**\n\n"
            + "\n".join(pesan_baris)
        )
    elif daftar_tugas:
        st.success("✅ Tidak ada tugas mendesak dalam 2 hari ke depan.")


def tampil_daftar(daftar_tugas):
    """Menampilkan filter, tabel daftar tugas, serta kontrol tandai selesai & hapus."""
    if not daftar_tugas:
        st.info(
            "Belum ada tugas tercatat. Tambahkan tugas baru melalui tab **Tambah Tugas**."
        )
        return

    kelompok_matkul = kelompokkan_per_matkul(daftar_tugas)
    opsi_matkul = ["Semua"] + sorted(kelompok_matkul.keys())
    opsi_status = ["Semua", "Terlambat", "Mendesak", "Segera", "Aman", "Selesai"]

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        pilih_matkul = st.selectbox("Filter Mata Kuliah", opsi_matkul)
    with col_f2:
        pilih_status = st.selectbox("Filter Status", opsi_status)

    if pilih_matkul == "Semua":
        kandidat = list(daftar_tugas)
    else:
        kandidat = list(kelompok_matkul.get(pilih_matkul, []))

    kandidat.sort(key=lambda t: (t.selesai, hitung_sisa_hari(t.tenggat)))

    tugas_tersaring = []
    for tugas in kandidat:
        sisa = hitung_sisa_hari(tugas.tenggat)
        status_label = "Selesai" if tugas.selesai else tentukan_status(sisa)
        if pilih_status == "Semua" or status_label == pilih_status:
            tugas_tersaring.append((tugas, sisa, status_label))

    if not tugas_tersaring:
        st.warning("Tidak ada tugas yang sesuai dengan filter yang dipilih.")
        return

    baris_tabel = []
    for tugas, sisa, status_label in tugas_tersaring:
        ket_sisa = (
            "Sudah selesai"
            if tugas.selesai
            else (f"Lewat {abs(sisa)} hari" if sisa < 0 else f"{sisa} hari lagi")
        )
        baris_tabel.append(
            {
                "Nama Tugas": tugas.nama,
                "Mata Kuliah": tugas.mata_kuliah,
                "Jenis": tugas.jenis,
                "Anggota": getattr(tugas, "anggota", "-"),
                "Tenggat": tugas.tenggat,
                "Sisa Waktu": ket_sisa,
                "Durasi (Menit)": tugas.durasi,
                "Status": status_label,
                "EXP": f"+{tugas.exp_didapat}" if tugas.selesai else f"Potensi +{tugas.hitung_exp()}",
            }
        )

    st.dataframe(baris_tabel, use_container_width=True, hide_index=True)

    st.markdown("### Tandai Selesai & Dapatkan EXP")
    for tugas, sisa, status_label in tugas_tersaring:
        c1, c2, c3 = st.columns([5, 2, 1])
        with c1:
            checked = st.checkbox(
                f"**{tugas.nama}** — {tugas.mata_kuliah} ({tugas.tenggat}, {tugas.durasi} menit)",
                value=tugas.selesai,
                key=f"selesai_{tugas.id_tugas}",
            )
            if checked != tugas.selesai:
                exp_baru = tugas.tandai_selesai(checked)
                simpan_data(st.session_state.daftar_tugas)
                if checked:
                    total_baru = hitung_total_exp(st.session_state.daftar_tugas)
                    rank_baru = tentukan_rank(total_baru)
                    st.session_state.notifikasi_exp = (
                        f"🎉 Tugas **{tugas.nama}** selesai! "
                        f"Kamu mendapat **+{exp_baru} EXP** (Total: {total_baru} EXP | Rank: **{rank_baru}**)."
                    )
                else:
                    st.session_state.notifikasi_exp = None
                st.rerun()

        with c2:
            if tugas.selesai:
                st.caption(f"Status: **Selesai** | **+{tugas.exp_didapat} EXP**")
            else:
                st.caption(f"Status: **{status_label}** | {tugas.jenis}")

        with c3:
            if st.button("Hapus", key=f"hapus_{tugas.id_tugas}"):
                st.session_state.daftar_tugas = [
                    t
                    for t in st.session_state.daftar_tugas
                    if t.id_tugas != tugas.id_tugas
                ]
                simpan_data(st.session_state.daftar_tugas)
                st.rerun()


# =========================================================
# HEADER, RANK, EXP & RINGKASAN PROGRES
# =========================================================
st.title("📚 IngatTugas")
st.caption("Aplikasi Pengingat dan Perencana Tugas Kuliah — Kelompok 7-404")

if st.session_state.notifikasi_exp:
    st.success(st.session_state.notifikasi_exp)
    st.session_state.notifikasi_exp = None

daftar = st.session_state.daftar_tugas
progres = hitung_progres(daftar)
jumlah_selesai = sum(1 for t in daftar if t.selesai)
jumlah_belum = len(daftar) - jumlah_selesai
total_exp = hitung_total_exp(daftar)
rank_saat_ini = tentukan_rank(total_exp)
rank_berikutnya, sisa_exp_naik, persen_rank = info_rank_berikutnya(total_exp)

# Kartu Metrik Utama (termasuk Rank & EXP)
m1, m2, m3, m4 = st.columns(4)
m1.metric("🏆 Rank Saat Ini", rank_saat_ini)
m2.metric("✨ Total EXP", f"{total_exp} EXP")
m3.metric("📋 Tugas Aktif", f"{jumlah_belum} / {len(daftar)}")
m4.metric("📈 Progres Tugas", f"{progres}%")

# Progress bar menuju Rank berikutnya & Progres Tugas
col_p1, col_p2 = st.columns(2)
with col_p1:
    if rank_berikutnya:
        st.caption(
            f"Progres Rank menuju **{rank_berikutnya}** (butuh **{sisa_exp_naik} EXP** lagi)"
        )
    else:
        st.caption("🔥 Kamu sudah mencapai Rank tertinggi: **SARJANA LANGIT**!")
    st.progress(persen_rank)

with col_p2:
    st.caption(f"Progres Penyelesaian Tugas ({jumlah_selesai} dari {len(daftar)} selesai)")
    st.progress(min(max(int(progres), 0), 100))

# Kotak peringatan di halaman utama
tampil_peringatan(daftar)

st.divider()

# =========================================================
# NAVIGASI TAB FITUR UTAMA
# =========================================================
tab_daftar, tab_tambah, tab_rencana, tab_selesai, tab_rank = st.tabs(
    [
        "📋 Daftar Tugas",
        "➕ Tambah Tugas",
        "🗓️ Rencana Hari Ini",
        "✅ Tugas Selesai",
        "🏆 Info Rank & EXP",
    ]
)

# --- TAB 1: DAFTAR & FILTER TUGAS ---
with tab_daftar:
    tampil_daftar(daftar)

# --- TAB 2: TAMBAH TUGAS ---
with tab_tambah:
    st.subheader("Catat Tugas Baru")
    jenis_tugas = st.selectbox("Jenis Tugas", ["Individu", "Kelompok"])

    with st.form("form_tambah_tugas", clear_on_submit=True):
        nama_tugas = st.text_input("Nama Tugas", placeholder="Contoh: Laporan Praktikum DDP")
        mata_kuliah = st.text_input("Mata Kuliah", placeholder="Contoh: Dasar-Dasar Pemrograman")
        tenggat = st.date_input("Tanggal Tenggat", value=date.today() + timedelta(days=3))
        durasi = st.number_input(
            "Perkiraan Lama Pengerjaan (menit)", min_value=10, max_value=600, value=60, step=10
        )

        anggota = ""
        if jenis_tugas == "Kelompok":
            anggota = st.text_input(
                "Anggota Kelompok",
                placeholder="Contoh: Fikri, Abdullah, Aprinaldi, Rasyid",
            )

        tombol_simpan = st.form_submit_button("Simpan Tugas", type="primary")

        if tombol_simpan:
            if not nama_tugas.strip() or not mata_kuliah.strip() or durasi <= 0:
                st.error("Nama tugas, mata kuliah wajib diisi, dan durasi harus lebih dari 0.")
            else:
                if jenis_tugas == "Kelompok":
                    tugas_baru = TugasKelompok(
                        nama=nama_tugas.strip(),
                        mata_kuliah=mata_kuliah.strip(),
                        tenggat=tenggat,
                        durasi=durasi,
                        anggota=anggota,
                    )
                else:
                    tugas_baru = Tugas(
                        nama=nama_tugas.strip(),
                        mata_kuliah=mata_kuliah.strip(),
                        tenggat=tenggat,
                        durasi=durasi,
                    )

                st.session_state.daftar_tugas.append(tugas_baru)
                simpan_data(st.session_state.daftar_tugas)
                st.success(f"Tugas **{nama_tugas.strip()}** berhasil ditambahkan!")
                st.rerun()

# --- TAB 3: RENCANA HARI INI (REKURSIF) ---
with tab_rencana:
    st.subheader("Susun Rencana Pengerjaan Hari Ini")
    st.write(
        "Masukkan sisa waktu luangmu hari ini setelah pulang kuliah. "
        "Aplikasi akan menyarankan urutan tugas paling mendesak yang muat dikerjakan."
    )

    waktu_luang = st.number_input(
        "Waktu Luang Hari Ini (menit)", min_value=15, max_value=720, value=120, step=15
    )

    if st.button("Buat Rencana", type="primary"):
        rekomendasi = susun_rencana(daftar, int(waktu_luang))

        if not rekomendasi:
            st.info(
                "Tidak ada tugas aktif yang muat dalam waktu luang tersebut "
                "(atau semua tugas sudah selesai)."
            )
        else:
            total_durasi = sum(t.durasi for t in rekomendasi)
            st.success(
                f"Disarankan mengerjakan **{len(rekomendasi)} tugas** "
                f"(Total waktu: **{total_durasi} menit** dari {waktu_luang} menit waktu luang):"
            )
            for nomor, tugas in enumerate(rekomendasi, start=1):
                sisa = hitung_sisa_hari(tugas.tenggat)
                status = tentukan_status(sisa)
                st.markdown(
                    f"**{nomor}. {tugas.info_ringkas()}**  \n"
                    f"Tenggat: `{tugas.tenggat}` | Status: **{status}** | Potensi: **+{tugas.hitung_exp()} EXP**"
                )

# --- TAB 4: DAFTAR TUGAS SELESAI ---
with tab_selesai:
    st.subheader("Riwayat Tugas Selesai")
    daftar_selesai = [t for t in daftar if t.selesai]

    if not daftar_selesai:
        st.info("Belum ada tugas yang ditandai selesai.")
    else:
        for tugas in daftar_selesai:
            st.markdown(
                f"- ~~{tugas.info_ringkas()}~~ — **+{tugas.exp_didapat} EXP** "
                f"*(Tenggat: {tugas.tenggat} | Selesai: {tugas.tanggal_selesai or '-'})*"
            )

# --- TAB 5: INFO RANK & EXP ---
with tab_rank:
    st.subheader("🏆 Sistem EXP & 5 Tingkatan Rank")
    st.write(f"Rank kamu saat ini: **{rank_saat_ini}** (**{total_exp} EXP**)")

    col_r1, col_r2 = st.columns(2)
    with col_r1:
        st.markdown("#### 5 Tingkatan Rank")
        st.table(
            [
                {"Tingkat": "1", "Rentang EXP": "0 – 199 EXP", "Nama Rank": "Mahasiswa"},
                {"Tingkat": "2", "Rentang EXP": "200 – 499 EXP", "Nama Rank": "MAHA SIGMA"},
                {"Tingkat": "3", "Rentang EXP": "500 – 899 EXP", "Nama Rank": "sarjana"},
                {"Tingkat": "4", "Rentang EXP": "900 – 1399 EXP", "Nama Rank": "sarjana langit"},
                {"Tingkat": "5", "Rentang EXP": "≥ 1400 EXP", "Nama Rank": "SARJANA LANGIT"},
            ]
        )

    with col_r2:
        st.markdown("#### Aturan Perolehan EXP")
        st.markdown(
            """
            **EXP Dasar (Polymorphism):**
            - Tugas Individu (`Tugas`): **+50 EXP**
            - Tugas Kelompok (`TugasKelompok`): **+75 EXP**

            **Bonus Kecepatan Deadline (`sisa_hari = tenggat - selesai`):**
            - `sisa_hari >= 3`: **+50 EXP** *(Jauh sebelum tenggat)*
            - `1 <= sisa_hari <= 2`: **+25 EXP** *(Lebih cepat dari tenggat)*
            - `sisa_hari == 0`: **+10 EXP** *(Tepat hari H)*
            - `sisa_hari < 0`: **+0 EXP** *(Terlambat, hanya EXP dasar)*
            """
        )