# API Presensi dan Nilai Kuliah (PjBL Kelompok 4)

## Cara menjalankan
1. Pastikan MySQL 8 berjalan, lalu impor skema: `mysql -u root -p < schema.sql`
2. Salin `.env.example` menjadi `.env`, samakan kata sandi dengan `schema.sql`.
3. `pip install -r requirements.txt`
4. `python app.py`, API aktif di http://localhost:5000

## Daftar endpoint
| Metode | Path | Body JSON | Status |
|---|---|---|---|
| GET | /api/mahasiswa | | 200 |
| GET | /api/mahasiswa/{id} | | 200, 404 |
| POST | /api/mahasiswa | nim, nama | 201, 400, 409 |
| PUT | /api/mahasiswa/{id} | nim, nama | 200, 400, 404, 409 |
| DELETE | /api/mahasiswa/{id} | | 204, 404, 409 |
| POST | /api/kelas/{id}/presensi | pertemuan, daftar | 201, 400, 404, 409 |
| PUT | /api/kelas/{id}/nilai/{id_mahasiswa} | tugas, uts, uas | 200, 400, 404 |
| GET | /api/kelas/{id}/rekap | | 200, 404 |

Bobot nilai akhir: tugas 30%, UTS 30%, UAS 40% (asumsi).

## Skenario uji transaksi
`POST /api/kelas/1/presensi`

Gagal (mahasiswa 999 bukan peserta, semua batal):
`{"pertemuan":1,"daftar":[{"id_mahasiswa":1,"status":"hadir"},{"id_mahasiswa":999,"status":"hadir"}]}`

Berhasil:
`{"pertemuan":1,"daftar":[{"id_mahasiswa":1,"status":"hadir"},{"id_mahasiswa":2,"status":"izin"}]}`
