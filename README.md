# 📑 DOCUAUDIT AI

Aplikasi *Three-Way Matching* otomatis berbasis **Python**, **Streamlit**, dan **OCR** untuk memverifikasi kesesuaian antara **Invoice Pembelian**, **Bukti Pembayaran**, dan **Kuitansi Penerimaan Barang** secara bersamaan.

## ✨ Fitur Utama
1. **Multi-Document Uploader:** Mendukung unggah 3 dokumen sekaligus dalam format `.pdf`, `.jpg`, `.jpeg`, dan `.png`.
2. **Ekstraksi OCR Otomatis:** Membaca teks dari PDF digital maupun foto hasil scan menggunakan `PyMuPDF` dan `RapidOCR`.
3. **Three-Way Matching Engine:** Membandingkan nomor referensi, nominal pembayaran, serta kuantitas barang antar ketiga dokumen.
4. **Mode Uji Coba & Gambar Sampel Siap Unduh:** Menyediakan 2 skenario pengujian lengkap dengan gambar dokumen `.png` yang dapat langsung diunduh dan diuji.
5. **Ekspor Laporan Excel (.xlsx):** Menghasilkan kertas kerja hasil pencocokan dokumen siap unduh.

## 🚀 Cara Menjalankan
```bash
pip install -r requirements.txt
streamlit run app.py
