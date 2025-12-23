from elasticsearch import Elasticsearch


def create_client(url: str) -> Elasticsearch:
    """
    Membuat dan mengonfigurasi Elasticsearch client.

    Konfigurasi ini disesuaikan untuk:
    - Elasticsearch versi 8.x
    - Digunakan di dalam container Docker
    - Koneksi HTTP tanpa TLS (verify_certs=False)
    """

    return Elasticsearch(
        # URL Elasticsearch (mis. http://elasticsearch:9200)
        url,

        # Nonaktifkan verifikasi sertifikat TLS
        # Aman untuk environment lokal / Docker tanpa HTTPS
        verify_certs=False,

        # Timeout request ke Elasticsearch (dalam detik)
        request_timeout=30,

        # Header kompatibilitas untuk Elasticsearch 8.x
        # Penting agar client Python bisa berbicara dengan ES 8
        headers={
            "Accept": "application/vnd.elasticsearch+json; compatible-with=8",
            "Content-Type": "application/vnd.elasticsearch+json; compatible-with=8",
        },
    )
