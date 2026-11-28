import io
import pandas as pd
import streamlit as st
from matcher_engine import (
    extract_text_from_file,
    get_sample_scenarios,
    parse_document_fields,
    run_three_way_matching,
)

st.set_page_config(
    page_title="DOCUAUDIT AI - Three-Way Matching",
    page_icon="📑",
    layout="wide"
)

st.title("📑 DOCUAUDIT AI")
st.caption("Sistem Verifikasi & Pencocokan Tiga Dokumen Keuangan Otomatis (Invoice • Bukti Bayar • Kuitansi Barang)")

# --- PANDUAN PENGGUNAAN SINGKAT ---
with st.expander("📖 Panduan Penggunaan Singkat (Klik untuk membuka)", expanded=False):
    p1, p2, p3 = st.columns(3)
    with p1:
        st.markdown("**1️⃣ Pilih Mode & Siapkan Dokumen**")
        st.write(
            "Gunakan **Mode Uji Coba** untuk mencoba langsung dengan gambar dokumen sampel bawaan "
            "(bisa diunduh), atau pilih **Unggah Dokumen Sendiri**."
        )
    with p2:
        st.markdown("**2️⃣ Pembacaan OCR Otomatis**")
        st.write(
            "Sistem membaca teks pada **Invoice**, **Bukti Pembayaran**, dan **Kuitansi Penerimaan Barang** "
            "(PDF/JPG/PNG) untuk menarik nomor referensi, kuantitas, dan nominal."
        )
    with p3:
        st.markdown("**3️⃣ Tinjau Komparasi & Ekspor**")
        st.write(
            "Periksa hasil pencocokan 3 arah pada tabel perbandingan. Jika ada selisih barang atau uang, "
            "sistem menandai **`DISCREPANCY`** dan menyediakan laporan Excel."
        )

# --- SIDEBAR: PILIH MODE ---
with st.sidebar:
    st.header("⚙️ Pengaturan Audit")
    mode = st.radio(
        "Sumber Dokumen:",
        ["Mode Uji Coba (Gambar Sampel)", "Unggah 3 Dokumen Sendiri"]
    )

inv_data = pay_data = rcv_data = None

# === MODE 1: UJI COBA DENGAN GAMBAR SIAP PAKAI & DOWNLOAD ===
if mode == "Mode Uji Coba (Gambar Sampel)":
    scenarios = get_sample_scenarios()

    with st.container(border=True):
        st.subheader("🧪 Mode Uji Coba & Download Gambar Dokumen Sampel")
        pilihan = st.selectbox(
            "Pilih Skenario Pengujian:",
            [
                "Skenario A: Kasus Selisih Barang (20 Laptop di Invoice vs 18 Diterima)",
                "Skenario B: Kasus Sesuai 100% (10 Printer Cocok Semua Dokumen)"
            ]
        )

        key = "Skenario A" if "Skenario A" in pilihan else "Skenario B"
        paket = scenarios[key]

        c_img1, c_img2, c_img3 = st.columns(3)
        with c_img1:
            st.image(paket["invoice_img"], caption="1. Sampel Invoice Pembelian", use_container_width=True)
            st.download_button(
                "📥 Unduh Invoice (.png)",
                data=paket["invoice_img"],
                file_name=f"{key.lower().replace(' ', '_')}_invoice.png",
                mime="image/png",
                use_container_width=True
            )
        with c_img2:
            st.image(paket["payment_img"], caption="2. Sampel Bukti Pembayaran", use_container_width=True)
            st.download_button(
                "📥 Unduh Bukti Bayar (.png)",
                data=paket["payment_img"],
                file_name=f"{key.lower().replace(' ', '_')}_bukti_bayar.png",
                mime="image/png",
                use_container_width=True
            )
        with c_img3:
            st.image(paket["receipt_img"], caption="3. Sampel Kuitansi Penerimaan", use_container_width=True)
            st.download_button(
                "📥 Unduh Kuitansi Barang (.png)",
                data=paket["receipt_img"],
                file_name=f"{key.lower().replace(' ', '_')}_kuitansi_barang.png",
                mime="image/png",
                use_container_width=True
            )

    # Bungkus bytes menjadi objek mirip UploadedFile untuk diproses OCR
    class VirtualFile:
        def __init__(self, name: str, data: bytes):
            self.name = name
            self._data = data
        def getvalue(self):
            return self._data

    with st.spinner("Menjalankan OCR & pencocokan tiga dokumen sampel..."):
        txt_inv = extract_text_from_file(VirtualFile("invoice.png", paket["invoice_img"]))
        txt_pay = extract_text_from_file(VirtualFile("payment.png", paket["payment_img"]))
        txt_rcv = extract_text_from_file(VirtualFile("receipt.png", paket["receipt_img"]))

        inv_data = parse_document_fields(txt_inv, "1. Invoice Pembelian")
        pay_data = parse_document_fields(txt_pay, "2. Bukti Pembayaran")
        rcv_data = parse_document_fields(txt_rcv, "3. Kuitansi Penerimaan")

# === MODE 2: UNGGAH 3 DOKUMEN SENDIRI ===
else:
    st.subheader("📤 Unggah Tiga Dokumen Keuangan (PDF / JPG / PNG)")
    u1, u2, u3 = st.columns(3)
    with u1:
        f_inv = st.file_uploader("1. Invoice Pembelian", type=["pdf", "png", "jpg", "jpeg"])
    with u2:
        f_pay = st.file_uploader("2. Bukti Pembayaran", type=["pdf", "png", "jpg", "jpeg"])
    with u3:
        f_rcv = st.file_uploader("3. Kuitansi Penerimaan Barang", type=["pdf", "png", "jpg", "jpeg"])

    if f_inv and f_pay and f_rcv:
        with st.spinner("Membaca dokumen dengan OCR..."):
            inv_data = parse_document_fields(extract_text_from_file(f_inv), "1. Invoice Pembelian")
            pay_data = parse_document_fields(extract_text_from_file(f_pay), "2. Bukti Pembayaran")
            rcv_data = parse_document_fields(extract_text_from_file(f_rcv), "3. Kuitansi Penerimaan")
    else:
        st.info("Silakan lengkapi ketiga dokumen di atas untuk memulai pencocokan otomatis.")
        st.stop()

# === HASIL THREE-WAY MATCHING ===
hasil = run_three_way_matching(inv_data, pay_data, rcv_data)

st.divider()
st.subheader("🔍 Hasil Pemeriksaan Three-Way Matching")

if hasil["is_match"]:
    st.success(f"✅ **STATUS: {hasil['status']}** — Seluruh kuantitas, nominal, dan nomor referensi cocok.")
else:
    st.error(f"🚨 **STATUS: {hasil['status']}**")
    for item in hasil["temuan"]:
        st.warning(f"⚠️ {item}")

# Metrik Ringkas
m1, m2, m3, m4 = st.columns(4)
m1.metric("Nominal Invoice", f"Rp {inv_data['Nominal_Rp']:,.0f}")
m2.metric("Nominal Dibayar", f"Rp {pay_data['Nominal_Rp']:,.0f}", delta=f"Selisih Rp {hasil['selisih_rp']:,.0f}" if hasil['selisih_rp'] != 0 else "Cocok")
m3.metric("Qty di Invoice", f"{inv_data['Kuantitas']} Unit")
m4.metric("Qty Diterima Gudang", f"{rcv_data['Kuantitas']} Unit", delta=f"Selisih {hasil['selisih_qty']} Unit" if hasil['selisih_qty'] != 0 else "Cocok", delta_color="inverse")

# Tabel Komparasi 3 Dokumen
df_hasil = pd.DataFrame([
    {
        "Dokumen": d["Dokumen"],
        "No. Referensi": d["No_Referensi"],
        "Vendor": d["Vendor"],
        "Kuantitas (Unit)": d["Kuantitas"],
        "Nominal (Rp)": d["Nominal_Rp"],
    }
    for d in [inv_data, pay_data, rcv_data]
])

st.dataframe(df_hasil, use_container_width=True, hide_index=True)

with st.expander("Lihat Teks Mentah Hasil Pembacaan OCR"):
    t1, t2, t3 = st.columns(3)
    t1.text_area("OCR Invoice", inv_data["Raw_Text"], height=160)
    t2.text_area("OCR Bukti Bayar", pay_data["Raw_Text"], height=160)
    t3.text_area("OCR Kuitansi Barang", rcv_data["Raw_Text"], height=160)

# Ekspor Laporan Excel
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
    df_hasil.to_excel(writer, sheet_name="Hasil_Matching", index=False)
    pd.DataFrame({"Status": [hasil["status"]], "Catatan_Temuan": ["; ".join(hasil["temuan"]) or "Sesuai"]}).to_excel(
        writer, sheet_name="Ringkasan_Audit", index=False
    )

st.download_button(
    label="📥 Unduh Laporan Hasil Audit Dokumen (.xlsx)",
    data=buffer.getvalue(),
    file_name="Laporan_DOCUAUDIT_ThreeWayMatching.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)
