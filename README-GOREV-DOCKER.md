# Gerçek Dünya Docker Ortamı (Görüntü İşleme / Otonom)

ROS 2 Jazzy, MAVROS ve OpenCV tek imajda hazırdır. **Kod imajın içinde değildir**:
Mehmet'in repo klasörü konteynere bağlanır. `git pull` ile güncelleyince konteyner güncel
kodu görür, imajı yeniden derlemek gerekmez.

## Durum (8 Aralık 2026)

Test edildi (Ubuntu 24.04 host):
- İmaj derlemesi, ROS 2 Jazzy, MAVROS (`mavros`, `mavros_extras`, `mavros_msgs`)
- OpenCV 4.6.0 ve NumPy 1.26.4
- Mehmet'in `pad_vision` ve `adapters` paketlerinin import edilmesi
- `tools/pad_recorder.py --help` çalışıyor

Henüz test edilmedi:
- Pi'deki kameradan canlı görüntü alma (ağ, `ROS_DOMAIN_ID`)
- Uçuş akışı (`yaw_v4.py`, `pad_lander.py`) ve gerçek uçuş kontrolcüsü bağlantısı

## Gereksinimler

- Linux (Ubuntu 24.04 test edildi), Docker ve `docker compose`
- Windows ve macOS'ta çalışmaz: `network_mode: host` yalnızca Linux'ta çalışır
- Mehmet'in reposu klonlanmış olmalı
- Canlı görüntü için: Pi ile aynı ağ ve aynı `ROS_DOMAIN_ID`

## Kurulum

```
git clone https://github.com/mehmetemindemirr/drone_vision_final.git ~/mehmet-repo
git clone -b gercekdunya-docker --single-branch https://github.com/R-Tunahan-Kayahan/Sancak-simulation-2027.git ~/sancak-gercekdunya
cd ~/sancak-gercekdunya
cp .env.example .env
nano .env
```

`.env` içinde `VISION_REPO` yolunu kendi klasörüne göre düzelt, `ROS_DOMAIN_ID` değerini
dinleyeceğin drone'a göre ayarla.

## Çalıştırma

```
docker compose up -d --build
docker compose exec vision bash
```

İlk derleme birkaç dakika sürer. Her yeni terminal için `docker compose exec vision bash`
komutunu tekrar çalıştır. ROS ortamı `.bashrc` ile otomatik yüklenir, `source` yazmana gerek yok.

Konteynerin içinde, Mehmet'in komut dosyasındaki gibi:

```
cd drone_vision
python3 tools/pad_recorder.py --topic /camera/image_raw --hfov 62.2 --out kayit.json
```

## Kamera görüntüsü geliyor mu? (ilk kontrol)

```
ros2 topic list
ros2 topic hz /camera/image_raw
```

`/camera/image_raw` listede yoksa: Pi'deki kamera düğümü açık mı, aynı ağda mısınız,
`ROS_DOMAIN_ID` aynı mı kontrol et.

## Pencere açan araçlar (`live_detect.py`)

```
xhost +local:docker
docker compose -f docker-compose.yml -f docker-compose.x11.yml up -d
```

İş bitince: `xhost -local:docker`

## Kapatma

```
docker compose down
```

## Bilinen sınırlar

- Mehmet'in eski komutları ROS Humble kullanıyor, bu imaj Jazzy. Kodlar Jazzy'de yükleniyor,
  ama uçuş akışı Jazzy'de uçtan uca denenmedi.
- `yaw_v4.py` içindeki FCU_URL koda gömülü, `.env` değeri onu değiştirmez.
- ROS 2 ağda multicast ile eşleşir. Telefon hotspot, sanal makine (NAT) ve bazı okul
  ağları bunu engelleyebilir.
- Gerçek uçuş kontrolcüsü bilgisayara seri portla bağlanacaksa `docker-compose.yml`
  içinde `devices` ve `group_add: dialout` satırlarını aç.
- 3 drone haberleşmesi bu imajda yok, sonraki aşama.
