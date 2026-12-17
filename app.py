import os
import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

load_dotenv()

pool = pooling.MySQLConnectionPool(
    pool_name="app",
    pool_size=5,
    host=os.getenv("DB_HOST", "localhost"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME"),
)

app = Flask(__name__)


class Gagal(Exception):
    def __init__(self, pesan, status=400):
        self.pesan, self.status = pesan, status


@app.errorhandler(Gagal)
def tangani_gagal(e):
    return jsonify(error=e.pesan), e.status


@app.errorhandler(Exception)
def tangani_lain(e):
    if isinstance(e, HTTPException):
        return jsonify(error=e.description), e.code
    app.logger.exception(e)          # detail hanya di log server
    return jsonify(error="Terjadi kesalahan di server"), 500


def jalankan(kerja):
    """Satu koneksi, satu transaksi: commit bila berhasil, rollback bila gagal."""
    cn = pool.get_connection()
    try:
        cur = cn.cursor(dictionary=True)
        hasil = kerja(cur)
        cn.commit()
        return hasil
    except Exception:
        cn.rollback()
        raise
    finally:
        cn.close()


def ambil_json():
    d = request.get_json(silent=True)
    if not isinstance(d, dict):
        raise Gagal("Body harus berupa objek JSON")
    return d


def teks(d, nama, maks):
    v = d.get(nama)
    if not isinstance(v, str) or not v.strip() or len(v.strip()) > maks:
        raise Gagal(f"{nama} wajib diisi, maksimal {maks} karakter")
    return v.strip()


def bulat(d, nama, minimum=0):
    v = d.get(nama)
    if type(v) is not int or not minimum <= v <= 2_000_000_000:
        raise Gagal(f"{nama} harus bilangan bulat minimal {minimum}")
    return v


# ---------- Mahasiswa (CRUD) ----------
@app.get("/api/mahasiswa")
def list_mahasiswa():
    def kerja(cur):
        cur.execute("SELECT id, nim, nama FROM mahasiswa ORDER BY id LIMIT 100")
        return cur.fetchall()
    return jsonify(jalankan(kerja))


def cari_mahasiswa(cur, id_mhs):
    cur.execute("SELECT id, nim, nama FROM mahasiswa WHERE id = %s", (id_mhs,))
    m = cur.fetchone()
    if not m:
        raise Gagal("Mahasiswa tidak ditemukan", 404)
    return m


@app.get("/api/mahasiswa/<int:id_mhs>")
def detail_mahasiswa(id_mhs):
    return jsonify(jalankan(lambda cur: cari_mahasiswa(cur, id_mhs)))


def data_mahasiswa():
    d = ambil_json()
    return teks(d, "nim", 20), teks(d, "nama", 100)


@app.post("/api/mahasiswa")
def tambah_mahasiswa():
    nilai = data_mahasiswa()

    def kerja(cur):
        cur.execute("INSERT INTO mahasiswa (nim, nama) VALUES (%s, %s)", nilai)
        return cur.lastrowid
    try:
        return jsonify(id=jalankan(kerja)), 201
    except mysql.connector.IntegrityError:
        raise Gagal("NIM sudah terdaftar", 409)


@app.put("/api/mahasiswa/<int:id_mhs>")
def ubah_mahasiswa(id_mhs):
    nilai = data_mahasiswa()

    def kerja(cur):
        cari_mahasiswa(cur, id_mhs)
        cur.execute("UPDATE mahasiswa SET nim=%s, nama=%s WHERE id=%s", (*nilai, id_mhs))
        return cari_mahasiswa(cur, id_mhs)
    try:
        return jsonify(jalankan(kerja))
    except mysql.connector.IntegrityError:
        raise Gagal("NIM sudah terdaftar", 409)


@app.delete("/api/mahasiswa/<int:id_mhs>")
def hapus_mahasiswa(id_mhs):
    def kerja(cur):
        cari_mahasiswa(cur, id_mhs)
        cur.execute("DELETE FROM mahasiswa WHERE id = %s", (id_mhs,))
    try:
        jalankan(kerja)
    except mysql.connector.IntegrityError:
        raise Gagal("Mahasiswa masih terdaftar di kelas, tidak bisa dihapus", 409)
    return "", 204


def cek_peserta(cur, id_kelas, id_mhs):
    cur.execute("SELECT 1 AS ada FROM peserta WHERE id_kelas=%s AND id_mahasiswa=%s",
                (id_kelas, id_mhs))
    if not cur.fetchone():
        raise Gagal(f"Mahasiswa {id_mhs} bukan peserta kelas ini", 404)


# ---------- Transaksi: presensi satu pertemuan ----------
@app.post("/api/kelas/<int:id_kelas>/presensi")
def catat_presensi(id_kelas):
    d = ambil_json()
    pertemuan = bulat(d, "pertemuan", 1)
    daftar = d.get("daftar")
    if pertemuan > 16:
        raise Gagal("pertemuan harus 1 sampai 16")
    if not isinstance(daftar, list) or not daftar:
        raise Gagal("daftar wajib berisi minimal satu data presensi")

    def kerja(cur):
        for item in daftar:
            if not isinstance(item, dict):
                raise Gagal("Isi daftar harus berupa objek")
            id_mhs = bulat(item, "id_mahasiswa", 1)
            if item.get("status") not in ("hadir", "izin", "sakit", "alpa"):
                raise Gagal("status harus hadir, izin, sakit, atau alpa")
            cek_peserta(cur, id_kelas, id_mhs)
            cur.execute("INSERT INTO presensi (id_kelas, id_mahasiswa, pertemuan, status) "
                        "VALUES (%s, %s, %s, %s)",
                        (id_kelas, id_mhs, pertemuan, item["status"]))
        return len(daftar)
    try:
        return jsonify(tersimpan=jalankan(kerja)), 201   # satu gagal, semua batal
    except mysql.connector.IntegrityError:
        raise Gagal("Presensi pertemuan ini sudah tercatat", 409)


# ---------- Nilai ----------
def skor(d, nama):
    v = d.get(nama)
    if type(v) not in (int, float) or not 0 <= v <= 100:
        raise Gagal(f"{nama} harus angka 0 sampai 100")
    return v


@app.put("/api/kelas/<int:id_kelas>/nilai/<int:id_mhs>")
def simpan_nilai(id_kelas, id_mhs):
    d = ambil_json()
    n = (skor(d, "tugas"), skor(d, "uts"), skor(d, "uas"))

    def kerja(cur):
        cek_peserta(cur, id_kelas, id_mhs)
        cur.execute("REPLACE INTO nilai (id_kelas, id_mahasiswa, tugas, uts, uas) "
                    "VALUES (%s, %s, %s, %s, %s)", (id_kelas, id_mhs, *n))
    jalankan(kerja)
    return jsonify(pesan="Nilai tersimpan")


# ---------- Rekap ----------
@app.get("/api/kelas/<int:id_kelas>/rekap")
def rekap(id_kelas):
    def kerja(cur):
        cur.execute("SELECT id FROM kelas WHERE id = %s", (id_kelas,))
        if not cur.fetchone():
            raise Gagal("Kelas tidak ditemukan", 404)
        cur.execute("""
            SELECT m.nim, m.nama,
                   COUNT(pr.pertemuan) AS tercatat,
                   COALESCE(SUM(CASE WHEN pr.status = 'hadir' THEN 1 ELSE 0 END), 0) AS hadir,
                   n.tugas, n.uts, n.uas
            FROM peserta p
            JOIN mahasiswa m ON m.id = p.id_mahasiswa
            LEFT JOIN presensi pr ON pr.id_kelas = p.id_kelas
                                 AND pr.id_mahasiswa = p.id_mahasiswa
            LEFT JOIN nilai n ON n.id_kelas = p.id_kelas
                             AND n.id_mahasiswa = p.id_mahasiswa
            WHERE p.id_kelas = %s
            GROUP BY m.id, m.nim, m.nama, n.tugas, n.uts, n.uas
            ORDER BY m.nim""", (id_kelas,))
        return cur.fetchall()

    hasil = jalankan(kerja)
    for r in hasil:
        hadir, tercatat = int(r["hadir"]), r["tercatat"]
        r["hadir"] = hadir
        r["persen_hadir"] = round(100 * hadir / tercatat, 1) if tercatat else None
        r["nilai_akhir"] = None
        if r["tugas"] is not None:
            for k in ("tugas", "uts", "uas"):
                r[k] = float(r[k])
            r["nilai_akhir"] = round(0.3 * r["tugas"] + 0.3 * r["uts"] + 0.4 * r["uas"], 2)
    return jsonify(hasil)


if __name__ == "__main__":
    app.run(port=5000)
