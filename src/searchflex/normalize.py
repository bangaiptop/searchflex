from __future__ import annotations

import re
from typing import Any, Iterable


# Regex sederhana untuk mendeteksi email
# Tidak dimaksudkan untuk validasi RFC penuh, hanya ekstraksi praktis
EMAIL_RE = re.compile(
    r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
)

# Regex generik untuk mendeteksi nomor telepon
# Mendukung:
# - optional +
# - spasi, tanda kurung, titik, dash
# - panjang minimum agar tidak terlalu agresif
PHONE_RE = re.compile(
    r"\+?\d[\d\s().-]{6,}\d"
)


def extract_emails(text: str) -> list[str]:
    """
    Ekstrak semua email dari sebuah string.

    - Menggunakan regex EMAIL_RE
    - Lowercase untuk konsistensi
    - Menghilangkan duplikasi
    """
    return sorted({
        m.group(0).lower()
        for m in EMAIL_RE.finditer(text)
    })


def extract_phones(text: str) -> list[str]:
    """
    Ekstrak nomor telepon dari sebuah string secara generik.

    Proses:
    1. Temukan kandidat dengan regex PHONE_RE
    2. Normalisasi (hapus karakter non-digit kecuali '+')
    3. Validasi panjang digit agar masuk akal
    """
    phones: set[str] = set()

    for m in PHONE_RE.finditer(text):
        raw = m.group(0)

        # Hilangkan karakter selain digit dan '+'
        norm = re.sub(r"[^\d+]", "", raw)

        # Hitung digit murni untuk validasi panjang
        digits = re.sub(r"\D", "", norm)

        # Simpan hanya nomor dengan panjang masuk akal
        if 8 <= len(digits) <= 16:
            phones.add(norm)

    return sorted(phones)


def is_mostly_digits(s: str) -> bool:
    """
    Mengecek apakah sebuah string sebagian besar berisi angka.

    Digunakan untuk:
    - mendeteksi field numerik (ID, NIK, kode, dsb.)
    - mengurangi bobot numeric-only text di _search_text
    """
    s = s.strip()
    if not s:
        return False

    digits = sum(ch.isdigit() for ch in s)

    # True jika >= 80% karakter adalah digit
    return digits / max(len(s), 1) >= 0.8


def build_search_text(
    values: Iterable[Any],
    max_chars: int = 4096,
    max_value_chars: int = 256,
) -> str:
    """
    Membangun field _search_text sebagai catch-all search field.

    Prinsip desain:
    - Schema-agnostic: hanya peduli pada nilai, bukan key
    - Aman untuk dataset besar
    - Tidak membiarkan field numerik mendominasi teks

    Aturan:
    - Total panjang dibatasi max_chars
    - Panjang tiap nilai dibatasi max_value_chars
    - Nilai kosong diabaikan
    - Nilai numeric-only dipotong lebih agresif
    """
    parts: list[str] = []
    used = 0

    for v in values:
        # Lewati nilai None
        if v is None:
            continue

        s = str(v).strip()
        if not s:
            continue

        # Jika nilai sebagian besar angka,
        # simpan sebagian kecil saja
        if is_mostly_digits(s):
            s = s[:32]
        else:
            s = s[:max_value_chars]

        if not s:
            continue

        # Pastikan tidak melewati batas total karakter
        if used + len(s) + 1 > max_chars:
            break

        parts.append(s)
        used += len(s) + 1

    return " ".join(parts)
