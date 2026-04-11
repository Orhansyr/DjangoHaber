# Hafif ve güncel bir Python imajı kullanıyoruz
FROM python:3.13-slim

# MySQL bağlantısı için gerekli sistem kütüphaneleri
RUN apt-get update && apt-get install -y \
    gcc \
    libmariadb-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Bağımlılıkları yükle
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Proje dosyalarını kopyala
COPY . .

# Statik dosyaları topla (Collectstatic)
RUN python manage.py collectstatic --noinput

# Uygulamayı Gunicorn ile başlat
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "proje_adin.wsgi:application"]

