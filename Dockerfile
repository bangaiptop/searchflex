# Gunakan image Python slim agar ukuran image lebih kecil
FROM python:3.11-slim

# Set working directory di dalam container
WORKDIR /app

# Salin daftar dependency Python terlebih dahulu
# Ini membantu caching layer Docker agar build lebih cepat
COPY requirements.txt .

# Install dependency Python tanpa cache pip
RUN pip install --no-cache-dir -r requirements.txt

# Salin source code aplikasi ke dalam container
COPY src ./src

# Set PYTHONPATH agar modul di /app/src bisa di-import
ENV PYTHONPATH=/app/src

# Jalankan aplikasi Flask melalui module entrypoint
CMD ["python", "-m", "searchflex.wsgi"]
