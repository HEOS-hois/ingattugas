import json
import os
import uuid
from datetime import date, datetime


class Tugas:
    """Class dasar untuk merepresentasikan tugas kuliah individu."""

    def __init__(
        self,
        nama,
        mata_kuliah,
        tenggat,
        durasi,
        selesai=False,
        id_tugas=None,
        tanggal_selesai=None,
        exp_didapat=0,
    ):
        self.id_tugas = id_tugas or uuid.uuid4().hex[:8]
        self.nama = nama
        self.mata_kuliah = mata_kuliah
        if isinstance(tenggat, date):
            self.tenggat = tenggat.isoformat()
        else:
            self.tenggat = str(tenggat)
        self.durasi = int(durasi)
        self.selesai = bool(selesai)
        self.jenis = "Individu"
        self.tanggal_selesai = tanggal_selesai
        self.exp_didapat = int(exp_didapat)

    def exp_dasar(self):
        """EXP dasar untuk tugas individu (di-override di TugasKelompok)."""
        return 50

    def hitung_exp(self, tanggal_selesai=None):
        """Menghitung total EXP (EXP dasar + bonus kecepatan deadline)."""
        if tanggal_selesai is None:
            tgl_selesai = date.today()
        elif isinstance(tanggal_selesai, str):
            tgl_selesai = datetime.strptime(tanggal_selesai, "%Y-%m-%d").date()
        else:
            tgl_selesai = tanggal_selesai

        tgl_tenggat = datetime.strptime(self.tenggat, "%Y-%m-%d").date()
        sisa_hari = (tgl_tenggat - tgl_selesai).days

        if sisa_hari >= 3:
            bonus = 50
        elif sisa_hari >= 1:
            bonus = 25
        elif sisa_hari == 0:
            bonus = 10
        else:
            bonus = 0

        return self.exp_dasar() + bonus

    def tandai_selesai(self, status=True, tanggal_selesai=None):
        """Mengubah status selesai sekaligus menghitung EXP yang didapat."""
        self.selesai = bool(status)
        if self.selesai:
            tgl = tanggal_selesai or date.today()
            self.tanggal_selesai = (
                tgl.isoformat() if isinstance(tgl, date) else str(tgl)
            )
            self.exp_didapat = self.hitung_exp(tgl)
            return self.exp_didapat
        else:
            self.tanggal_selesai = None
            self.exp_didapat = 0
            return 0

    def info_ringkas(self):
        """Mengembalikan ringkasan teks tugas."""
        return f"{self.nama} ({self.mata_kuliah}) - {self.durasi} menit"

    def to_dict(self):
        """Mengubah objek menjadi dictionary agar bisa disimpan ke JSON."""
        return {
            "id_tugas": self.id_tugas,
            "nama": self.nama,
            "mata_kuliah": self.mata_kuliah,
            "tenggat": self.tenggat,
            "durasi": self.durasi,
            "selesai": self.selesai,
            "jenis": self.jenis,
            "tanggal_selesai": self.tanggal_selesai,
            "exp_didapat": self.exp_didapat,
        }


class TugasKelompok(Tugas):
    """Class turunan (inheritance) dari Tugas khusus untuk tugas kelompok."""

    def __init__(
        self,
        nama,
        mata_kuliah,
        tenggat,
        durasi,
        anggota="",
        selesai=False,
        id_tugas=None,
        tanggal_selesai=None,
        exp_didapat=0,
    ):
        super().__init__(
            nama,
            mata_kuliah,
            tenggat,
            durasi,
            selesai,
            id_tugas,
            tanggal_selesai,
            exp_didapat,
        )
        self.jenis = "Kelompok"
        self.anggota = anggota.strip() if anggota else "-"

    def exp_dasar(self):
        """Polymorphism: EXP dasar untuk tugas kelompok adalah +75 EXP."""
        return 75

    def info_ringkas(self):
        """Override method induk untuk menambahkan informasi anggota kelompok."""
        return (
            f"{self.nama} ({self.mata_kuliah}) - {self.durasi} menit "
            f"[Kelompok: {self.anggota}]"
        )

    def to_dict(self):
        """Override to_dict dengan menambahkan data anggota kelompok."""
        data = super().to_dict()
        data["anggota"] = self.anggota
        return data


# =========================================================
# 2. LOGIKA TENGGAT, STATUS, PENGELOMPOKAN & RENCANA
# =========================================================
def hitung_sisa_hari(tenggat):
    """Menghitung selisih hari antara tanggal tenggat dan hari ini."""
    if isinstance(tenggat, str):
        tanggal_tenggat = datetime.strptime(tenggat, "%Y-%m-%d").date()
    else:
        tanggal_tenggat = tenggat

    hari_ini = date.today()
    return (tanggal_tenggat - hari_ini).days


def tentukan_status(sisa_hari):
    """Menentukan label status tugas berdasarkan sisa hari (if-elif-else)."""
    if sisa_hari < 0:
        return "Terlambat"
    elif sisa_hari <= 2:
        return "Mendesak"
    elif sisa_hari <= 5:
        return "Segera"
    else:
        return "Aman"


def kelompokkan_per_matkul(daftar_tugas):
    """Mengelompokkan tugas per mata kuliah dan mengurutkannya per tenggat."""
    kelompok = {}
    for tugas in daftar_tugas:
        matkul = tugas.mata_kuliah
        if matkul not in kelompok:
            kelompok[matkul] = []
        kelompok[matkul].append(tugas)

    for matkul in kelompok:
        kelompok[matkul].sort(key=lambda t: hitung_sisa_hari(t.tenggat))

    return kelompok


def susun_rencana(daftar_tugas, waktu_luang, _sudah_siap=False):
    """
    Memilih urutan tugas paling mendesak yang muat dalam waktu luang (menit)
    menggunakan fungsi rekursif.
    """
    if not _sudah_siap:
        tugas_aktif = [t for t in daftar_tugas if not t.selesai]
        tugas_aktif.sort(key=lambda t: (hitung_sisa_hari(t.tenggat), t.durasi))
        return susun_rencana(tugas_aktif, waktu_luang, _sudah_siap=True)

    if not daftar_tugas or waktu_luang <= 0:
        return []

    tugas_pertama = daftar_tugas[0]
    sisa_tugas = daftar_tugas[1:]

    if tugas_pertama.durasi <= waktu_luang:
        return [tugas_pertama] + susun_rencana(
            sisa_tugas, waktu_luang - tugas_pertama.durasi, _sudah_siap=True
        )

    return susun_rencana(sisa_tugas, waktu_luang, _sudah_siap=True)


# =========================================================
# 3. SISTEM EXP, 5 TINGKATAN RANK, PROGRES & SIMPAN DATA
# =========================================================
def hitung_total_exp(daftar_tugas):
    """Menjumlahkan total EXP dari seluruh tugas yang sudah selesai."""
    total = 0
    for tugas in daftar_tugas:
        if tugas.selesai:
            total += tugas.exp_didapat
    return total


def tentukan_rank(total_exp):
    """Menentukan 5 tingkatan rank berdasarkan total EXP (if-elif-else)."""
    if total_exp < 200:
        return "Mahasiswa"
    elif total_exp < 500:
        return "MAHA SIGMA"
    elif total_exp < 900:
        return "sarjana"
    elif total_exp < 1400:
        return "sarjana langit"
    else:
        return "SARJANA LANGIT"


def info_rank_berikutnya(total_exp):
    """Mengembalikan (nama_rank_berikutnya, sisa_exp, persen_menuju_rank_baru)."""
    batas_rank = [
        (0, 200, "MAHA SIGMA"),
        (200, 500, "sarjana"),
        (500, 900, "sarjana langit"),
        (900, 1400, "SARJANA LANGIT"),
    ]
    for batas_bawah, batas_atas, rank_berikutnya in batas_rank:
        if total_exp < batas_atas:
            sisa = batas_atas - total_exp
            persen = int(((total_exp - batas_bawah) / (batas_atas - batas_bawah)) * 100)
            return rank_berikutnya, sisa, min(max(persen, 0), 100)

    return None, 0, 100


def hitung_progres(daftar_tugas):
    """Menghitung persentase tugas yang sudah selesai."""
    total_tugas = len(daftar_tugas)
    if total_tugas == 0:
        return 0.0

    jumlah_selesai = sum(1 for tugas in daftar_tugas if tugas.selesai)
    return round((jumlah_selesai / total_tugas) * 100, 1)


def simpan_data(daftar_tugas, nama_file="data_tugas.json"):
    """Menyimpan seluruh objek tugas ke file JSON."""
    data_simpan = [tugas.to_dict() for tugas in daftar_tugas]
    with open(nama_file, "w", encoding="utf-8") as file:
        json.dump(data_simpan, file, indent=2, ensure_ascii=False)


def muat_data(nama_file="data_tugas.json"):
    """Memuat data tugas dari file JSON menjadi list objek Tugas/TugasKelompok."""
    if not os.path.exists(nama_file):
        return []

    try:
        with open(nama_file, "r", encoding="utf-8") as file:
            data_mentah = json.load(file)
    except (json.JSONDecodeError, OSError):
        return []

    daftar_tugas = []
    for item in data_mentah:
        if item.get("jenis") == "Kelompok":
            objek = TugasKelompok(
                nama=item["nama"],
                mata_kuliah=item["mata_kuliah"],
                tenggat=item["tenggat"],
                durasi=item["durasi"],
                anggota=item.get("anggota", "-"),
                selesai=item.get("selesai", False),
                id_tugas=item.get("id_tugas"),
                tanggal_selesai=item.get("tanggal_selesai"),
                exp_didapat=item.get("exp_didapat", 0),
            )
        else:
            objek = Tugas(
                nama=item["nama"],
                mata_kuliah=item["mata_kuliah"],
                tenggat=item["tenggat"],
                durasi=item["durasi"],
                selesai=item.get("selesai", False),
                id_tugas=item.get("id_tugas"),
                tanggal_selesai=item.get("tanggal_selesai"),
                exp_didapat=item.get("exp_didapat", 0),
            )
        daftar_tugas.append(objek)

    return daftar_tugas