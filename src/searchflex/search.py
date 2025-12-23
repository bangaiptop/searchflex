from __future__ import annotations

import math


class SearchService:
    def __init__(self, es, index_alias: str):
        # Elasticsearch client instance
        self.es = es
        # Alias index yang dipakai untuk search (mis. "documents")
        self.index_alias = index_alias

    def search(self, q: str, page: int = 1, per_page: int = 10):
        # Pastikan page dan per_page selalu bernilai valid
        page = max(1, page)
        per_page = max(1, per_page)

        # Cek apakah Elasticsearch siap digunakan
        # Jika ES tidak reachable, kembalikan hasil kosong dengan error message
        try:
            if not self.es.ping():
                return self._empty(page, per_page, q, "Search backend not ready")
        except Exception:
            return self._empty(page, per_page, q, "Search backend not ready")

        # Jika query kosong, langsung kembalikan hasil kosong
        if not q:
            return self._empty(page, per_page, q)

        # Normalisasi query:
        # - q_lower untuk email search (case-insensitive)
        # - q_digits untuk phone search (hanya angka)
        q_lower = q.lower()
        q_digits = "".join(c for c in q if c.isdigit())

        # =========================
        # ROUTING LOGIC QUERY
        # =========================

        # 1. EMAIL SEARCH
        # Jika query mengandung '@', dianggap sebagai pencarian email
        # Digunakan prefix query agar bisa mencari email parsial
        if "@" in q_lower:
            body = {
                "query": {
                    "prefix": {
                        "_emails": q_lower
                    }
                }
            }

        # 2. PHONE SEARCH
        # Jika query berisi minimal 6 digit angka,
        # dianggap sebagai nomor telepon (generic, lintas negara)
        # Digunakan prefix query untuk mendukung pencarian parsial
        elif len(q_digits) >= 6:
            body = {
                "query": {
                    "prefix": {
                        "_phones": q_digits
                    }
                }
            }

        # 3. GENERAL TEXT SEARCH
        # Jika bukan email atau nomor telepon,
        # lakukan pencarian teks umum ke field _search_text
        else:
            body = {
                "query": {
                    "match": {
                        "_search_text": q
                    }
                }
            }

        # Pagination Elasticsearch
        body["from"] = (page - 1) * per_page
        body["size"] = per_page

        # Eksekusi query ke Elasticsearch
        try:
            resp = self.es.search(index=self.index_alias, body=body)
        except Exception as e:
            # Jika query gagal, kembalikan hasil kosong dengan error
            return self._empty(page, per_page, q, str(e))

        # Ambil hasil pencarian
        hits = resp["hits"]["hits"]
        total_hits = resp["hits"]["total"]["value"]

        # Hitung total halaman
        total_pages = max(1, math.ceil(total_hits / per_page))

        # Response yang akan dikirim ke template/UI
        return {
            "items": [h["_source"] for h in hits],
            "total_hits": total_hits,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages,
            "q": q,
            "error": None,
        }

    def _empty(self, page, per_page, q, error=None):
        """
        Helper untuk mengembalikan response kosong yang aman
        untuk langsung dipakai oleh template HTML.
        """
        return {
            "items": [],
            "total_hits": 0,
            "page": page,
            "per_page": per_page,
            "total_pages": 1,
            "q": q,
            "error": error,
        }
