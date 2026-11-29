import io
import re
import fitz  # PyMuPDF
import pytesseract
from PIL import Image, ImageDraw, ImageFont


def extract_text_from_file(uploaded_file) -> str:
    """Mengekstrak teks dari file PDF, Gambar (JPG/PNG), atau TXT menggunakan PyMuPDF & Tesseract OCR."""
    filename = uploaded_file.name.lower()
    file_bytes = uploaded_file.getvalue()

    if filename.endswith(".pdf"):
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
        if text.strip():
            return text
        pix = doc[0].get_pixmap(dpi=150)
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        return pytesseract.image_to_string(img)

    elif filename.endswith((".png", ".jpg", ".jpeg")):
        img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        return pytesseract.image_to_string(img)

    else:
        return file_bytes.decode("utf-8", errors="ignore")


def parse_document_fields(text: str, doc_type: str) -> dict:
    """Menarik Nomor Referensi, Vendor, Kuantitas (Qty), dan Nominal (Rp) dari teks OCR."""
    ref_match = re.search(r"(?:NO|REF|PO|INV)[\s.:#-]*([A-Z0-9/-]+)", text, re.IGNORECASE)
    ref_no = ref_match.group(1).strip() if ref_match else "Tidak terdeteksi"

    vendor_match = re.search(r"(?:VENDOR|PT|CV|TOKO)\s*[:.-]?\s*([A-Z0-9 .,&-]+)", text, re.IGNORECASE)
    vendor = vendor_match.group(0).strip() if vendor_match else "Vendor Umum"

    qty_match = re.search(r"(\d+)\s*(?:UNIT|PCS|BUAH|LAPTOP|SET)", text, re.IGNORECASE)
    qty = int(qty_match.group(1)) if qty_match else 0

    rp_matches = re.findall(r"RP\.?\s*([\d.,]+)", text, re.IGNORECASE)
    nominal = 0
    if rp_matches:
        cleaned_nums = []
        for m in rp_matches:
            digits = re.sub(r"[^\d]", "", m)
            if digits:
                cleaned_nums.append(int(digits))
        if cleaned_nums:
            nominal = max(cleaned_nums)

    return {
        "Dokumen": doc_type,
        "No_Referensi": ref_no,
        "Vendor": vendor,
        "Kuantitas": qty,
        "Nominal_Rp": nominal,
        "Raw_Text": text.strip()
    }


def run_three_way_matching(inv: dict, pay: dict, rcv: dict) -> dict:
    """Membandingkan hasil ekstraksi 3 dokumen: Invoice, Bukti Bayar, dan Kuitansi Penerimaan."""
    temuan = []

    selisih_rp = inv["Nominal_Rp"] - pay["Nominal_Rp"]
    if inv["Nominal_Rp"] == 0 or pay["Nominal_Rp"] == 0:
        temuan.append("Nominal pada salah satu dokumen gagal terbaca sempurna.")
    elif selisih_rp != 0:
        temuan.append(f"Selisih pembayaran sebesar Rp {abs(selisih_rp):,.0f} antara Invoice dan Bukti Transfer.")

    selisih_qty = inv["Kuantitas"] - rcv["Kuantitas"]
    if inv["Kuantitas"] == 0 or rcv["Kuantitas"] == 0:
        temuan.append("Kuantitas barang tidak terdeteksi pada Invoice atau Kuitansi Penerimaan.")
    elif selisih_qty != 0:
        harga_satuan = (inv["Nominal_Rp"] / inv["Kuantitas"]) if inv["Kuantitas"] > 0 else 0
        potensi_rugi = abs(selisih_qty) * harga_satuan
        temuan.append(
            f"Selisih barang {abs(selisih_qty)} unit (Invoice: {inv['Kuantitas']} unit vs Diterima: {rcv['Kuantitas']} unit). "
            f"Potensi selisih nilai: Rp {potensi_rugi:,.0f}."
        )

    if inv["No_Referensi"] != pay["No_Referensi"] or inv["No_Referensi"] != rcv["No_Referensi"]:
        temuan.append("Nomor Referensi/PO antar dokumen tidak seragam.")

    status = "MATCH (100% SESUAI)" if not temuan else "DISCREPANCY (DITEMUKAN SELISIH)"

    return {
        "status": status,
        "is_match": len(temuan) == 0,
        "selisih_rp": selisih_rp,
        "selisih_qty": selisih_qty,
        "temuan": temuan
    }


def generate_sample_image(title: str, lines: list[str]) -> bytes:
    """Membuat gambar dokumen struk/invoice PNG yang tajam agar siap di-OCR dan diunduh."""
    width, height = 720, 460
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        font_body = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    except Exception:
        font_title = ImageFont.load_default()
        font_body = ImageFont.load_default()

    draw.rectangle([20, 20, width - 20, height - 20], outline=(30, 64, 175), width=3)
    draw.rectangle([20, 20, width - 20, 85], fill=(30, 64, 175))
    draw.text((40, 38), title, fill=(255, 255, 255), font=font_title)

    y = 115
    for line in lines:
        draw.text((40, y), line, fill=(20, 20, 20), font=font_body)
        y += 42

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def get_sample_scenarios() -> dict:
    """Menyediakan 2 skenario uji coba lengkap dengan gambar siap pakai & siap download."""
    scen_a = {
        "invoice_img": generate_sample_image(
            "INVOICE PEMBELIAN",
            [
                "NO REF : PO-2026-088",
                "VENDOR : PT NUSANTARA TECH",
                "ITEM   : PENGADAAN 20 UNIT LAPTOP",
                "HARGA  : RP 5.000.000 / UNIT",
                "TOTAL  : RP 100.000.000",
                "STATUS : TAGIHAN RESMI"
            ]
        ),
        "payment_img": generate_sample_image(
            "BUKTI PEMBAYARAN TRANSFER",
            [
                "NO REF : PO-2026-088",
                "VENDOR : PT NUSANTARA TECH",
                "METODE : TRANSFER BANK SYARIAH",
                "TOTAL  : RP 100.000.000",
                "KET    : PELUNASAN 20 UNIT LAPTOP",
                "STATUS : BERHASIL / LUNAS"
            ]
        ),
        "receipt_img": generate_sample_image(
            "KUITANSI PENERIMAAN BARANG",
            [
                "NO REF : PO-2026-088",
                "VENDOR : PT NUSANTARA TECH",
                "FISIK  : DITERIMA 18 UNIT LAPTOP",
                "NILAI  : RP 90.000.000",
                "CATATAN: 2 UNIT MASIH KURANG KIRIM",
                "PENERIMA: GUDANG LOGISTIK"
            ]
        ),
    }

    scen_b = {
        "invoice_img": generate_sample_image(
            "INVOICE PEMBELIAN",
            [
                "NO REF : PO-2026-099",
                "VENDOR : PT MAJU BERSAMA",
                "ITEM   : PENGADAAN 10 UNIT PRINTER",
                "HARGA  : RP 2.500.000 / UNIT",
                "TOTAL  : RP 25.000.000",
                "STATUS : TAGIHAN RESMI"
            ]
        ),
        "payment_img": generate_sample_image(
            "BUKTI PEMBAYARAN TRANSFER",
            [
                "NO REF : PO-2026-099",
                "VENDOR : PT MAJU BERSAMA",
                "METODE : TRANSFER ANTARBANK",
                "TOTAL  : RP 25.000.000",
                "KET    : PELUNASAN 10 UNIT PRINTER",
                "STATUS : BERHASIL / LUNAS"
            ]
        ),
        "receipt_img": generate_sample_image(
            "KUITANSI PENERIMAAN BARANG",
            [
                "NO REF : PO-2026-099",
                "VENDOR : PT MAJU BERSAMA",
                "FISIK  : DITERIMA 10 UNIT PRINTER",
                "NILAI  : RP 25.000.000",
                "CATATAN: LENGKAP & SEGEL UTUH",
                "PENERIMA: GUDANG LOGISTIK"
            ]
        ),
    }

    return {"Skenario A": scen_a, "Skenario B": scen_b}
