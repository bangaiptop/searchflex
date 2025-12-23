
# SearchFlex

SearchFlex adalah aplikasi pencarian data CSV berbasis Python, Flask, dan Elasticsearch. Aplikasi ini dirancang untuk menangani data CSV dengan struktur kolom yang tidak tetap dan volume data yang besar. SearchFlex memungkinkan pengguna melakukan pencarian teks secara fleksibel tanpa bergantung pada nama kolom, serta mendukung proses reindex data tanpa downtime.

Aplikasi ini dijalankan sepenuhnya menggunakan Docker dan Docker Compose, sehingga dapat dipasang dan dijalankan secara konsisten di berbagai lingkungan.

---

## Gambaran Masalah yang Diselesaikan

Banyak data operasional disimpan dalam bentuk CSV dengan karakteristik berikut:
- Struktur kolom sering berubah.
- Tidak ada skema tetap.
- Ukuran data dapat sangat besar.
- Proses update data membutuhkan reindex secara berkala.

SearchFlex menyelesaikan masalah tersebut dengan pendekatan schema-flexible dan mekanisme reindex yang aman.

---

## Konsep Utama

1. Penyimpanan data fleksibel  
   Semua pasangan key–value dari CSV disimpan di dalam field *fields* menggunakan tipe *flattened* di Elasticsearch. Dengan cara ini, perubahan atau penambahan kolom tidak memerlukan perubahan mapping.

2. Pencarian universal  
   Seluruh nilai dalam satu baris CSV digabungkan ke dalam satu field *_search_text*. Pencarian dilakukan terhadap field ini sehingga tidak bergantung pada nama kolom tertentu.


3. Zero-downtime reindex  
   Proses reindex menggunakan index sementara dengan nama berbasis timestamp, kemudian alias *documents* diarahkan ke index baru setelah proses selesai.

4. Guardrail keamanan  
   Parameter *SWAP_MIN_RATIO* digunakan untuk mencegah alias swap jika jumlah dokumen hasil reindex terlalu kecil dibandingkan index sebelumnya.

---

## Prasyarat

Pastikan perangkat Anda sudah memiliki:
- [Docker](https://www.docker.com/)
- [Docker Compose](https://docs.docker.com/compose/)

Verifikasi instalasi dengan perintah:

bash

    docker --version
    docker compose version


---

## Instalasi Pertama Kali

### 1. Clone repository

bash

    git clone https://github.com/bangaiptop/searchflex.git
    cd search_app_flex

### 2. Siapkan file environment

bash

    cp .env.example .env

File '.env' default sudah cukup untuk menjalankan aplikasi dalam mode development. Tidak perlu melakukan perubahan kecuali Anda ingin menyesuaikan konfigurasi Elasticsearch atau Flask.

### 3. Tambahkan file CSV

Letakkan satu atau lebih file CSV di dalam folder:


> ./data/


Contoh struktur:

data/
├── indopol.csv
├── dataset_lain.csv


File CSV dapat memiliki kolom apa pun dan tidak harus konsisten antar file.

### 4. Jalankan aplikasi dengan Docker Compose

bash

    docker compose up --build -d

Pastikan container berjalan dengan perintah:

bash

    docker compose ps

---

## Indexing Data CSV

Setelah container aktif, lakukan proses indexing:

bash

    docker compose exec app python -m searchflex.cli reindex

Pada proses ini:

* File CSV dibaca secara streaming.
* Index sementara dibuat dengan nama berbasis timestamp.
* Data dimasukkan ke Elasticsearch menggunakan bulk indexing.
* Alias 'documents' diarahkan ke index baru tanpa menghentikan layanan.

Jika berhasil, akan muncul output yang menunjukkan jumlah dokumen yang terindeks.

---

## Akses Antarmuka Web

Buka browser dan akses:

    http://localhost:8000


Contoh pencarian dengan query:

    http://localhost:8000/?q=bambang


---

## Perintah Penting

Reindex ulang data CSV:

bash

    docker compose exec app python -m searchflex.cli reindex

Melihat daftar index Elasticsearch:

bash

    curl http://localhost:9200/_cat/indices?v

Melihat alias Elasticsearch:

bash

    curl http://localhost:9200/_cat/aliases?v

---

## Catatan untuk Dataset Besar

* Pembacaan CSV dilakukan secara streaming, tidak dimuat penuh ke memori.
* Field '_search_text' dibatasi panjangnya untuk mencegah dokumen terlalu besar.
* Untuk jutaan baris data, disarankan:

  * Menambah heap Elasticsearch melalui *ES_JAVA_OPTS*
  * Menyesuaikan jumlah shard dan replica
  * Menjalankan reindex saat beban sistem rendah

---

## Arsitektur Singkat

* Flask digunakan untuk antarmuka web dan HTTP API.
* Elasticsearch digunakan sebagai mesin pencari.
* Field 'fields menyimpan data CSV secara fleksibel.
* Field *_search_text* digunakan sebagai target pencarian utama.
* Alias *documents* memastikan proses reindex tidak mengganggu layanan.

---

## Penutup

Jika aplikasi berhasil dijalankan, data CSV berhasil diindex, dan pencarian dapat dilakukan melalui antarmuka web, maka instalasi SearchFlex telah berhasil sepenuhnya. Aplikasi siap digunakan untuk kebutuhan pencarian data CSV berskala besar dengan struktur yang dinamis.
