# Sancak Simülasyonu - Docker Adım Adım Rehber

Bu rehber sıfırdan başlayan biri içindir. Komutları sırayla, olduğu gibi çalıştırın.
Kısa özet için `README-DOCKER.md` dosyasına bakın.

## 0. Hangi ortamlar destekleniyor?

| Ortam | Durum |
|---|---|
| Ubuntu 24.04, gerçek bilgisayar (dual boot dahil) | Test edildi, çalışıyor |
| Ubuntu 24.04 sanal makine (VM) | Test edilmedi, aşağıdaki VM notlarına bakın |
| Kali Linux (gerçek ya da VM) | Test edilmedi, aşağıdaki Kali notlarına bakın |
| Windows (doğrudan) | Çalışmaz. Ubuntu dual boot ya da VM gerekir |

Neden Ubuntu dışında da çalışması mümkün: imajın içi her zaman Ubuntu 24.04'tür
(`FROM ubuntu:24.04`). Fark yaratan şey sizin bilgisayarınızın (host) tarafıdır:
Docker kurulumu, ekran sistemi (X11), kumanda erişimi ve ekran kartı.

## 1. Donanım gereksinimleri

- RAM: 8 GB önerilir (7,5 GB'lık makinede çalıştı). VM kullanıyorsanız VM'ye en az 8 GB verin.
- CPU: en az 4 çekirdek
- Disk: en az 25 GB boş yer (imaj yaklaşık 12 GB, derleme sırasında geçici alan da gerekir)
- Ekran oturumu: X11 olmalı (aşağıda nasıl kontrol edileceği var)

Kontrol:

    free -h
    nproc
    df -h /

## 2. Docker kurulumu

### 2A. Ubuntu 24.04 (önerilen yol, Docker'ın resmi deposu)

Terminali açın (Ctrl+Alt+T) ve sırayla çalıştırın.

1) Gerekli paketler:

    sudo apt update
    sudo apt install -y ca-certificates curl

2) Docker'ın anahtarı:

    sudo install -m 0755 -d /etc/apt/keyrings
    sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
    sudo chmod a+r /etc/apt/keyrings/docker.asc

3) Depoyu ekleyin (tek komut, satır bölmeden yapıştırın):

    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

4) Kurun:

    sudo apt update
    sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

Alternatif (daha kısa, Ubuntu'nun kendi paketleri): `sudo apt install -y docker.io docker-compose-v2`

### 2B. Kali Linux

Kali, Debian tabanlıdır. Docker'ın Ubuntu deposunu Kali'ye eklemeyin. Kali'nin kendi paketini kullanın:

    sudo apt update
    sudo apt install -y docker.io
    sudo apt install -y docker-compose-v2

`docker-compose-v2` paketi bulunamazsa şunu deneyin:

    sudo apt install -y docker-compose-plugin

İkisi de yoksa Kali'de `docker compose` komutu çalışmayabilir. Bu durumda ekipte bir kişiye haber verin,
`sancak-docker.sh` içindeki `docker compose` komutlarını eski `docker-compose` ile değiştirmek gerekir.

Kali'de servisi başlatın (Ubuntu'da otomatik başlar, Kali'de başlamayabilir):

    sudo systemctl enable --now docker

### 2C. Kurulumdan sonra (her iki sistemde)

Docker'ı `sudo` olmadan kullanmak için kullanıcınızı docker grubuna ekleyin:

    sudo usermod -aG docker $USER

**Oturumu kapatıp tekrar açın** (ya da bilgisayarı yeniden başlatın). Sonra kontrol edin:

    docker --version
    docker compose version
    docker run hello-world

`hello-world` çıktısında "Hello from Docker!" görmelisiniz. `permission denied` alırsanız
oturumu kapatıp açmayı unutmuşsunuzdur.

## 3. Ekran oturumunun X11 olduğunu kontrol edin

Ubuntu 24.04 varsayılan olarak Wayland açabilir. Simülasyon arayüzü X11 ister.

    echo $XDG_SESSION_TYPE

- `x11` yazıyorsa tamam.
- `wayland` yazıyorsa: oturumu kapatın, giriş ekranında kullanıcı adınıza tıklayın, sağ alttaki
  dişli simgesinden **"Ubuntu on Xorg"** seçip giriş yapın.

Kali'nin varsayılan masaüstü (Xfce) X11 kullanır, genelde ek bir şey gerekmez.

Gerekli araç:

    sudo apt install -y x11-xserver-utils

## 4. Projeyi indirin

    cd ~
    git clone -b docker-kurulum https://github.com/R-Tunahan-Kayahan/Sancak-simulation-2027.git
    cd Sancak-simulation-2027

`git` yoksa: `sudo apt install -y git`

## 5. Çalıştırın

Kumandanız varsa **önce takın**, sonra:

    ./sancak-docker.sh

- İlk çalıştırmada imaj derlenir: 30-60 dk. Terminali kapatmayın, tarayıcı gibi ağır programları kapatın.
- Sonraki çalıştırmalar hızlıdır.
- `permission denied: ./sancak-docker.sh` alırsanız: `chmod +x sancak-docker.sh`

## 6. Simülasyonu kullanın

1. Arayüz açılınca **Başlat** düğmesine basın.
2. **SİSTEM HAZIR** yazısını bekleyin (birkaç dakika).
3. Kontroller: **T** kalkış, **L** iniş, **W/A/S/D** hareket, **R/F** yüksel/alçal,
   **1/2/3** formasyon (çizgi/V/ok), **Space** hover.

## 7. Kapatma

Arayüzü kapatın ya da terminalde Ctrl+C, sonra:

    docker compose down

## 8. Sanal makine (VM) notları

Bunlar test edilmemiştir, olası sorun noktalarıdır.

- VM'ye en az **8 GB RAM, 4 CPU, 25 GB disk** verin. Ev sahibi bilgisayarda 16 GB RAM yoksa zorlanırsınız.
- **3D hızlandırmayı açın.** VMware: "Accelerate 3D graphics". VirtualBox: Display > "Enable 3D Acceleration", video belleği en yüksek.
  Kapalıysa Gazebo çok yavaş çalışır ya da hiç açılmaz.
- VM'de Gazebo yazılım render'ına düşebilir. Açılır ama yavaş olabilir, bu kodun bozuk olduğu anlamına gelmez.
- Kumanda: VM'ye USB aktarımı (USB passthrough) gerekir. İlk testte klavyeyle deneyin.
- NVIDIA kartı yoksa GPU dosyası kullanılmaz, bu normaldir.

## 9. Kali notları

- Docker kurulumu için bölüm 2B'yi kullanın.
- `docker compose` komutu çalışmıyorsa `docker compose version` çıktısını ekibe gönderin.
- Kali'de varsayılan kullanıcı root değilse `sudo usermod -aG docker $USER` ve yeniden giriş şarttır.
- Kali VM olarak kuruluysa bölüm 8 de geçerlidir.

## 10. Sık hatalar

| Hata | Çözüm |
|---|---|
| `permission denied` (docker) | `sudo usermod -aG docker $USER`, oturumu kapatıp aç |
| `docker: 'compose' is not a docker command` | Bölüm 2'deki compose paketini kurun |
| `cannot connect to display` / pencere açılmıyor | `echo $DISPLAY` boşsa X11 oturumuna geçin (bölüm 3), `x11-xserver-utils` kurun |
| `xhost yok` uyarısı | `sudo apt install x11-xserver-utils` |
| Kumanda görünmüyor | Kumandayı takıp `./sancak-docker.sh` komutunu yeniden çalıştırın |
| Derleme yarıda kesildi / sistem dondu | RAM yetmiyor. Swap ekleyin, diğer programları kapatın, VM RAM'ini artırın |
| `no space left on device` | `docker system df`, sonra `docker image prune` |
| Gazebo çok yavaş (VM) | 3D hızlandırmayı açın, VM'ye daha çok CPU/RAM verin |

Başka bir hatada terminaldeki son 30 satırı ekibe gönderin.
