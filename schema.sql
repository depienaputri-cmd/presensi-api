CREATE DATABASE IF NOT EXISTS presensi_nilai CHARACTER SET utf8mb4;
USE presensi_nilai;

CREATE TABLE mahasiswa (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nim VARCHAR(20) NOT NULL UNIQUE,
  nama VARCHAR(100) NOT NULL
);

CREATE TABLE mata_kuliah (
  id INT AUTO_INCREMENT PRIMARY KEY,
  kode VARCHAR(10) NOT NULL UNIQUE,
  nama VARCHAR(100) NOT NULL,
  sks INT NOT NULL CHECK (sks > 0)
);

CREATE TABLE kelas (
  id INT AUTO_INCREMENT PRIMARY KEY,
  id_mk INT NOT NULL,
  nama_kelas VARCHAR(20) NOT NULL,
  semester VARCHAR(20) NOT NULL,
  FOREIGN KEY (id_mk) REFERENCES mata_kuliah(id)
);

CREATE TABLE peserta (
  id_kelas INT NOT NULL,
  id_mahasiswa INT NOT NULL,
  PRIMARY KEY (id_kelas, id_mahasiswa),
  FOREIGN KEY (id_kelas) REFERENCES kelas(id),
  FOREIGN KEY (id_mahasiswa) REFERENCES mahasiswa(id)
);

CREATE TABLE presensi (
  id_kelas INT NOT NULL,
  id_mahasiswa INT NOT NULL,
  pertemuan INT NOT NULL CHECK (pertemuan BETWEEN 1 AND 16),
  status VARCHAR(5) NOT NULL CHECK (status IN ('hadir','izin','sakit','alpa')),
  PRIMARY KEY (id_kelas, id_mahasiswa, pertemuan),
  FOREIGN KEY (id_kelas, id_mahasiswa) REFERENCES peserta(id_kelas, id_mahasiswa)
);

CREATE TABLE nilai (
  id_kelas INT NOT NULL,
  id_mahasiswa INT NOT NULL,
  tugas DECIMAL(5,2) NOT NULL,
  uts DECIMAL(5,2) NOT NULL,
  uas DECIMAL(5,2) NOT NULL,
  PRIMARY KEY (id_kelas, id_mahasiswa),
  FOREIGN KEY (id_kelas, id_mahasiswa) REFERENCES peserta(id_kelas, id_mahasiswa)
);

INSERT INTO mahasiswa (nim, nama) VALUES
  ('230001','Mahasiswa Contoh 1'), ('230002','Mahasiswa Contoh 2'), ('230003','Mahasiswa Contoh 3');
INSERT INTO mata_kuliah (kode, nama, sks) VALUES ('BDR','Basis Data Relasional',3);
INSERT INTO kelas (id_mk, nama_kelas, semester) VALUES (1,'A','Ganjil 2026');
INSERT INTO peserta (id_kelas, id_mahasiswa) VALUES (1,1), (1,2), (1,3);

-- User khusus aplikasi (hak seperlunya). Ganti kata sandinya.
CREATE USER IF NOT EXISTS 'app_presensi'@'localhost' IDENTIFIED BY 'GantiSandiIni!';
GRANT SELECT, INSERT, UPDATE, DELETE ON presensi_nilai.* TO 'app_presensi'@'localhost';
