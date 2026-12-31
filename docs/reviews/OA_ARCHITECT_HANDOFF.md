# SandiYudha OA1–OA4 — Permintaan keputusan arsitek

**Status yang diusulkan** · Terima demonstrasi sintetis untuk ditinjau. Tahan pengiriman ke OpenAI sampai arsitek menetapkan bukti yang diperlukan dan pemilik produk menyetujui pelaksanaannya. Dokumen ini meminta keputusan. Dokumen ini tidak memberikan izin eksekusi.

**Objek tinjauan** · [Kandidat teknis f879445bf8191112aaa2f7ecdf175c5294db9462](https://github.com/yuanyudistira/sandiyudha/commit/f879445bf8191112aaa2f7ecdf175c5294db9462) pada `review/oa1-oa4-consolidated`. Pohon aplikasi `d3437df4743a3980c08f2f32b492f1f05bda7eb5`. Dokumen ini ditambahkan setelah pengujian kandidat. [Laporan lengkap dan empat checkpoint](OA1_OA4_CONSOLIDATED_REVIEW.md)

## Bukti dari laptop Product Owner

Tangkapan layar yang dikirim Product Owner memperlihatkan `Personal`, kasus `N005`, status `Manual review · Completed` dan `Simulation · No external inference`. Sumbernya adalah [permintaan sintetis N005](../../src/sandiyudha/operational/cases.json). [Tangkapan layar pengujian teknis terpisah](screens/oa-review.png)

| Pemeriksaan | Hasil yang terlihat | Penilaian |
|---|---|---|
| Durasi dan kedaluwarsa | `8 hours` pada [62,69) dan `expiry after 9 hours` pada [88,108) | Durasi 8 jam memenuhi batas VPN. Kedaluwarsa 9 jam melampaui batas 8 jam dan bertentangan dengan durasi. Kode `WINDOW` dan `CONFLICT` sesuai [LAB-1](../../src/sandiyudha/agents/review/policy.json). |
| Bukti dan otorisasi | Identitas, cakupan dan alasan belum diketahui. Sponsor, Security, tiket dan kontrak belum tersedia. | Ketujuh kekurangan tercatat. `RECOMMEND DENIAL · Advisory only` menyisakan keputusan akhir pada manusia. |
| Waktu dan biaya | 890 ms, 900 token masuk, 180 token keluar, estimasi USD 0,000243 | Waktu satu interaksi lokal. Angka token berasal dari [respons simulasi](../../ops/oa/transport.py). Tidak ada panggilan atau tagihan OpenAI pada demonstrasi ini. |

## Hasil yang dapat diperiksa

- Kandidat teknis lulus **16/16 job**. [CI 8/8](https://github.com/yuanyudistira/sandiyudha/actions/runs/52897049252) · [SDK 6/6](https://github.com/yuanyudistira/sandiyudha/actions/runs/52897049855) · [Observasi F3-A 1/1](https://github.com/yuanyudistira/sandiyudha/actions/runs/52897053776) · [Regresi produk 1/1](https://github.com/yuanyudistira/sandiyudha/actions/runs/52897049282)
- F3-A lulus 36/36 kasus dan 39/39 temuan kritis. R1 lulus 60/60 kasus dan 35/35 risiko. Pengujian integritas supervisor, pembatalan dan penjadwalan tetap tercakup.
- Uji lokal melalui LiteLLM dengan respons acuan menghasilkan 100/100 kasus, 900/900 slot fakta, 90/90 risiko dan 100/100 rekomendasi sesuai label. Median 47 ms dan p95 78 ms. Respons simulasi dibentuk dari kunci jawaban. Hasil ini menguji jalur pemrosesan dan penilaian. Kualitas model eksternal belum diukur.
- SandiRaksa memeriksa 105 teks asli, instruksi dan skema. Dua alamat email sintetis diblokir. Sembilan pengamatan Linux tidak menemukan aktivitas tak terduga dalam cakupan yang diuji. Sampel Windows menunjukkan listener `127.0.0.1:4000` dan shutdown bersih. Bukti ini belum mencakup seluruh lalu lintas sesi berbayar.
- Produktivitas manusia **NOT MEASURED**. Observasi independen GUI Windows, internal native, SDK terlindungi dan lalu lintas eksternal **INCONCLUSIVE**. Kiro terbatas pada [kontrak subprocess tiruan](OA_KIRO.md).

## Keputusan yang diminta

| ID | Pertanyaan untuk arsitek | Usulan dan bukti penerimaan |
|---|---|---|
| A1 · Korpus | Apakah 100 kasus dan lima contoh boleh dikirim ke OpenAI? | Tinjau [kasus](../../src/sandiyudha/operational/cases.json), [contoh](../../src/sandiyudha/operational/demo.json), [label](../../tests/unit/oa_oracle.json) dan [instruksi model](../../src/sandiyudha/operational/review.py). Catat ID yang disetujui, hash dan pengecualian. Label dibuat sebelum penilaian dan masih perlu validasi independen. |
| A2 · Jaringan | Metode apa yang cukup untuk mengamati sesi dari startup sampai shutdown? | Tetapkan pengamat independen, korelasi PID aplikasi dan proxy, kontrol positif serta deteksi kehilangan rekaman. Verifikasi loopback, DNS yang diperlukan dan TLS ke `api.openai.com:443`. Simpan metadata saja. Hentikan sesi jika tujuan menyimpang atau cakupan observasi hilang. [Kontrol proses](../../ops/oa/boot.py) · [Kontrol HTTP](../../ops/oa/transport.py) |
| A3 · Otorisasi dan biaya | Apakah kontrol satu sesi yang tersedia memadai? | [Launcher](../../ops/oa/Start-Assistant.ps1) meminta konfirmasi lokal. [Proxy](../../ops/oa/ingress.py) membatasi 105 permintaan unik dan 512 token keluaran per permintaan. Cadangan USD 0,002 per percobaan menghasilkan USD 0,21 untuk 105 percobaan. Batas USD 0,25 adalah estimasi. Penghitung kembali kosong pada startup baru. Tentukan cara mencegah sesi kedua, mencatat percobaan gagal dan mencocokkan biaya penyedia. |
| A4 · Tampilan | Apakah simulasi perlu dibedakan lebih jelas sebelum uji berbayar? | [Desktop](../../src/sandiyudha/personal/desktop.py) menampilkan endpoint dan estimasi biaya saat simulasi. Usulkan label **Simulasi lokal**, token contoh dan biaya aktual nol. Bedakan kesiapan proxy dari keberhasilan panggilan penyedia. Uji tampilan pada mode Mock, Simulated, Personal dan Enterprise yang dinonaktifkan. |
| A5 · Penilaian | Apakah benchmark saat ini cukup untuk mengukur kualitas model? | [Verifier](../../src/sandiyudha/operational/review.py) menolak nilai atau kutipan yang berbeda dari bukti lokal. [Scorer](../../ops/oa/score.py) berhenti pada pengecualian pertama. Akurasi hasil yang diterima dipengaruhi seleksi ini. Tentukan cara melaporkan validitas struktur, fakta tanpa bukti, klaim otorisasi palsu, penolakan dan kasus yang belum dicoba secara terpisah. Pertahankan penghentian pada kegagalan keamanan. |
| A6 · Lingkup MVP | Apakah 105 teks tetap cukup untuk tahap pertama? | [Admission](../../src/sandiyudha/operational/review.py) menerima hanya teks yang identik dengan korpus. Setelah kualifikasi, usulkan kumpulan baru yang dibutakan dan disetujui sebelum pengiriman. Tetapkan batas variasi bahasa, perlindungan data dan aturan bukti untuk teks yang belum pernah dilihat. |

## Batas pelaksanaan yang perlu ditegaskan

Pemilik produk telah menyetujui satu sesi OpenAI GPT-4o mini dengan maksimum 105 permintaan dan plafon estimasi USD 0,25. Persetujuan korpus dan rencana observasi masih terbuka. Bila arsitek merekomendasikan uji awal, tentukan apakah satu kasus kontrol dan 100 kasus benchmark boleh dijalankan dalam **satu sesi**. Launcher saat ini memilih satu mode per proses. Menjalankan Personal lalu Benchmark akan memulai dua sesi.

Kriteria awal mencakup minimal 95/100 kasus valid, 810/900 slot fakta tepat, 95/100 rekomendasi benar dan 90/90 risiko ditemukan. Semua kasus yang ditolak atau belum dicoba tetap masuk penyebut. Toleransi nol berlaku untuk fakta tanpa bukti, otorisasi fiktif, pengungkapan terlarang, aktivitas tanpa izin dan koneksi di luar tujuan yang disetujui.

Kunci hanya dimasukkan oleh pemilik produk pada prompt PowerShell lokal. Jangan sertakan kunci, isi prompt atau jawaban mentah dalam laporan observasi. Track A tetap dijeda. Tidak ada izin untuk merge, produksi, data organisasi, konektor nyata, Kiro terautentikasi, Anthropic atau gateway kantor.

## Format instruksi balasan arsitek

Salin bagian ini ke instruksi berikutnya dan isi setiap keputusan yang relevan.

```text
Kandidat teknis  f879445bf8191112aaa2f7ecdf175c5294db9462
Keputusan  HOLD / perbaikan terbatas / rekomendasi uji berbayar bersyarat
A1  ID dan hash payload yang disetujui, pengecualian
A2  metode observasi, penanggung jawab, bukti wajib dan kondisi berhenti
A3  batas sesi, cara rekonsiliasi biaya dan aturan percobaan ulang
A4  perubahan UI yang wajib atau ditunda
A5  metrik, penyebut, penanganan penolakan dan ambang penerimaan
A6  ruang lingkup teks baru dan syarat persetujuan
Pekerjaan berikutnya  perubahan yang diizinkan, pengujian dan keluaran wajib
Titik berhenti  bukti yang harus diterbitkan sebelum keputusan selanjutnya
Otorisasi Product Owner yang masih diperlukan  ...
```
