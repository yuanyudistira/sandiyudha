# F2-D0 · Bukti kesiapan lab Windows

Dicatat 30 Desember 2026 (WIB). Sumber hasil eksekusi dua akun adalah keluaran PowerShell yang diberikan Product Owner. Hash skrip di Downloads dicocokkan dengan salinan kerja setelah pengujian. Verifikasi independen atas eksekusi masih terbuka.

## Lingkungan

- Laptop fisik Windows 11 Enterprise 25H2 x64. Build terakhir yang teramati 26200.9448. Status patch saat pengujian resmi perlu dicatat sesuai amendemen 001.
- Branch `feat/f2d0-windows-storage-security`, commit dokumentasi `820b268a297b0878c8fed92fb629ee8322c8c81b`. Handover `729cbd71b59f44298026245708a6920fe6b10958`.
- Setup administrator selesai dengan mode `-Resume`. Manifest SHA-256 mencakup 3.407 file Python 3.12.13 dan 3.402 file Python 3.13.14. Lokasi manifest di direktori evidence lab, dengan akses terbatas.
- Kedua identitas lokal terverifikasi tanpa hak administrator aktif. LocalAppData sesuai profil, pemilik sesuai, volume lokal tetap NTFS, atribut reparse pada folder akhir tidak ditemukan. Folder aplikasi belum ada. Pemeriksaan ini belum memvalidasi seluruh rantai direktori maupun status sinkronisasi profil.
- F2D0Owner dan F2D0Adversary masing-masing menjalankan CPython x64 3.12.13 dan 3.13.14 dengan SQLite 3.53.1. Empat kombinasi berhasil menjalankan SELECT 42 di memori.

## Percobaan antarakun

F2D0Owner membuat satu file sintetis sementara di LocalAppData dengan CreateNew dan DeleteOnClose. Pemilik berhasil membaca byte kontrol melalui pembukaan kedua. Proses F2D0Adversary berhasil membuka file kontrol pada runtime lab lalu mencoba membuka file sintetis untuk dibaca.

| Pengukuran | Hasil |
|---|---:|
| Percobaan yang selesai sebelum pembuatan dimulai | 43 |
| Percobaan yang seluruh durasinya berada dalam interval terbuka dan ditolak dengan kode Windows 5 | 54 |
| Jeda dari kembalinya pembukaan pertama hingga awal sampel pertama dalam interval | 23,61 ms |
| Pembukaan yang berhasil oleh adversary | 0 |
| Pemeriksaan ketiadaan file setelah ditutup | Lulus |

Keputusan awal **lulus untuk eksekusi bersamaan dan percobaan baca sampel**. Angka 43 menunjukkan kesiapan pengamat. Kode hasil tiap percobaan sebelum pembuatan tidak tersedia dalam ringkasan. Jeda 23,61 ms tidak membuktikan adanya akses dan tidak membuktikan kerahasiaan selama interval tersebut.

## Batas bukti dan langkah berikut

Sebelum menyatakan lab siap untuk kualifikasi, tunjukkan bahwa mekanisme observasi terisolasi sudah aktif sebelum pembukaan pertama dan mampu mengaitkan peristiwa pembuatan, pembukaan serta penutupan dengan identitas objek dan akun. Batasi pengumpulan pada objek sintetis lab. Gunakan kontrol positif untuk memastikan peristiwa teramati dan tandai kehilangan peristiwa sebagai hasil tidak konklusif. Pertahankan pengamat saat proses pemilik dimulai ulang.

Pengujian berikutnya perlu mencakup database di disk, lock, journal, WAL, SHM, rollover, checkpoint, crash dan restart. Bukti perlindungan sejak pembuatan memerlukan evaluasi izin efektif, pewarisan dan integritas jalur sesuai bagian 6 spesifikasi Windows. Sampling hanya bukti pendukung. Pengujian perubahan objek, regresi POSIX dan tinjauan independen masih tertunda. Status implementasi HOLD sesuai handover sampai kesiapan dan otorisasi terpenuhi.

## SHA-256 skrip

| Skrip | SHA-256 |
|---|---|
| Setup-F2D0Lab.ps1 | `1380D4AA59CAB4D2551194BC2362016AD8A2035FC4B9A64098E4F7BBF93BC957` |
| Test-F2D0Lab.ps1 | `F54818CE85E0AE6FF13C3E3867B976175A119B309096512ED4F37C90E06C9027` |
| Test-F2D0Access.ps1 | `1453BB86FD79004A10A348DEF6D405EEE43C8415413E6E5F9CBF31AC6B3874F7` |
