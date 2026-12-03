# Sancak Simülasyonu - Docker ile Çalıştırma

ArduPilot SITL, Gazebo Harmonic ve Sancak arayüzü tek bir Docker imajında paketlenmiştir.
Elle kurulum yapmaya gerek yoktur.

## Gereksinimler

- Ubuntu 24.04 (test edilen ortam) ve ekran paylaşımı için X11 oturumu
- Docker ve `docker compose`
- En az 20 GB boş disk (imaj yaklaşık 12 GB)
- 8 GB RAM önerilir (7,5 GB RAM'li makinede 3 drone ile sorunsuz çalıştı)
- Kumanda kullanılacaksa çalıştırmadan önce takılmalıdır

## Kurulum ve çalıştırma

    git clone -b docker-kurulum https://github.com/R-Tunahan-Kayahan/Sancak-simulation-2027.git
    cd Sancak-simulation-2027
    ./sancak-docker.sh

İlk çalıştırmada imaj derlenir (30-60 dk). Sonraki açılışlar hızlıdır.
NVIDIA GPU ve Docker NVIDIA desteği varsa GPU modu otomatik açılır, yoksa normal modda çalışır.

## Kullanım

1. Arayüz açılınca **Başlat** düğmesine bas.
2. **SİSTEM HAZIR** yazısını bekle (birkaç dakika sürebilir).
3. Kontroller: **T** kalkış, **L** iniş, **W/A/S/D** hareket, **R/F** yüksel/alçal,
   **1/2/3** formasyon (çizgi/V/ok), **Space** hover.

## Kapatma

Arayüzü kapat veya terminalde Ctrl+C, sonra:

    docker compose down

Loglar proje klasöründeki `logs/` dizinine yazılır.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `Dockerfile` | Gazebo, ArduPilot, eklenti ve proje imajını derler |
| `docker-compose.yml` | Temel ayarlar (ekran, ağ, kumanda, log) |
| `docker-compose.gpu.yml` | NVIDIA GPU ek ayarı (otomatik kullanılır) |
| `sancak-docker.sh` | Tek komutla başlatma betiği |
| `.dockerignore` | İmaja girmeyecek dosyalar |

## Sık karşılaşılan sorunlar

| Sorun | Çözüm |
|---|---|
| `permission denied` (docker) | `sudo usermod -aG docker $USER`, sonra oturumu kapatıp aç |
| Pencere açılmıyor / `cannot connect to display` | `echo $DISPLAY` boş mu bak, `sudo apt install x11-xserver-utils` kur |
| `xhost yok` uyarısı | `sudo apt install x11-xserver-utils` |
| Kumanda görünmüyor | Kumandayı takıp `./sancak-docker.sh` komutunu yeniden başlat |
| Kodu değiştirdim, imaj eskide kalıyor | `./sancak-docker.sh` zaten `--build` ile çalışır, değişiklikler otomatik derlenir |
| Disk doldu | `docker system df` ile bak, gereksizleri `docker image prune` ile temizle |


