# SANCAK Sürü İHA — Yarı Otonom (Görev 2) Simülasyonu

3 İHA'lık bir sürüyü **tek bir klavye / kumanda girdisiyle** yöneten, formasyon alan ve pitch · roll · yaw
manevraları yapan bir **Gazebo + ArduPilot SITL** simülasyonu. Bütün komutlar bir **arayüzden** (Başlat
düğmesi, canlı log penceresi) verilir; terminalde komut yazmaya gerek kalmaz.

> TEKNOFEST Sürü İHA Yarışması · Görev 2 (yarı otonom kontrol) için geliştirilmiştir.

## Özellikler

- 3 İHA, **ArduPilot SITL** + **Gazebo Harmonic**, tek tuşla eş zamanlı kalkış / iniş
- **3 formasyon**, her biri ayrı dosyada: Çizgi, V, Ok Başı (herhangi bir İHA sayısına ölçeklenir)
- **Sürü Hareket Modu**: yalnızca hareket — formasyon korunarak ileri/geri, sağ/sol, yüksel/alçal, yön (yaw);
  bu modda manevra yapılamaz
- **Manevra Modu**: yalnızca manevra — sürü merkezi ve irtifası sabit, formasyon toplu olarak pitch / roll / yaw yapar;
  bu modda ileri/geri, sağ/sol, yüksel/alçal yapılamaz
- **Tek tuş manevralar** (Manevra Modunda): pitch, roll, yaw
- **İniş = RTL**: sürü kalkıştaki başlangıç formasyonuna ve kalkış noktasına döner, her İHA kendi kalkış
  noktasına RTL ile iner
- Klavye ve **USB kumanda / joystick** desteği (pygame)
- **Yapay Potansiyel Alan (APF)** ile İHA'lar arası çarpışmadan kaçınma
- Her İHA kendi formasyon slotunu ve setpoint'ini bağımsız hesaplar (dağıtık yaklaşım)
- **Dinamik slot ataması**: formasyon değişince İHA'lar sabit sıraya göre değil, **anlık konumlarına göre**
  en yakın slota geçer (toplam yol en kısa, yollar çaprazlanmaz; Macar algoritması)
- **İHA başına log panelleri**: log penceresinin altında Drone 1 / 2 / 3 için ayrı kısa paneller
  (bağlandı, GPS, arm/disarm, mod, slot, periyodik konum/hız)
- **Otomatik port temizliği**: Başlat'a basınca eski SITL/Gazebo süreçleri ve portu tutan Docker konteynerleri
  kendiliğinden kapatılır, program kapanınca da her şey toplanır (elle `pkill` gerekmez)
- Tkinter arayüz: Başlat/Durdur, canlı renkli log, İHA başına log panelleri, İHA durumu, yazı boyutu ayarı

## Gereksinimler

| | |
|---|---|
| İşletim sistemi | **Ubuntu 24.04** (geliştirme ve test ortamı: VMware üzerinde Ubuntu 24.04) |
| Simülatör | **Gazebo Harmonic** (`gz sim`, sürüm 8.x) |
| Otopilot | ArduPilot SITL (ArduCopter) |
| Python | 3.10+ (Ubuntu 24.04'te 3.12) |
| Donanım | En az 4 çekirdek, 8 GB RAM, ~15 GB boş disk. Sanal makinede 3D hızlandırmayı açın |

> Ubuntu 22.04 + Gazebo Classic için **değildir**. Dünya ve model dosyaları Gazebo Harmonic (SDF 1.9) içindir.

Kurulum sıfırdan yapılıyorsa toplam süre yaklaşık **45–90 dakikadır** (çoğu ArduPilot'un kurulumu ve derlemesi).

---

## Kurulum (sıfırdan, adım adım)

Aşağıdaki komutları sırayla **terminalde** çalıştırın. Bir adımda hata alırsanız sonrakine geçmeyin;
çözüm için [Sorun giderme](#sorun-giderme) bölümüne bakın.

### 1) Temel araçlar

```bash
sudo apt update
sudo apt install -y git curl wget unzip build-essential cmake python3 python3-pip python3-venv python3-tk lsb-release
```

### 2) Gazebo Harmonic

```bash
sudo wget https://packages.osrfoundation.org/gazebo.gpg -O /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
sudo apt update
sudo apt install -y gz-harmonic
```

Kontrol:

```bash
gz sim --version        # "Gazebo Sim, version 8.x" yazmalı
```

### 3) ArduPilot

```bash
cd ~
git clone --recurse-submodules https://github.com/ArduPilot/ardupilot.git
cd ardupilot
Tools/environment_install/install-prereqs-ubuntu.sh -y
. ~/.profile
```

**Terminali kapatıp yenisini açın**, sonra SITL'i **bir kez elle** derleyin:

```bash
cd ~/ardupilot
./waf configure --board sitl
./waf copter
```

Kontrol (dosya listelenmeli):

```bash
ls ~/ardupilot/build/sitl/bin/arducopter
```

> ArduPilot başka bir klasördeyse yolu ayarlayın (bkz. [Yol ayarları](#yol-ayarları)).

### 4) ArduPilot–Gazebo eklentisi

```bash
sudo apt install -y libgz-sim8-dev rapidjson-dev libopencv-dev \
  libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
  gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl

cd ~
git clone https://github.com/ArduPilot/ardupilot_gazebo.git
cd ardupilot_gazebo
export GZ_VERSION=harmonic
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo
make -j4
```

Kontrol:

```bash
ls ~/ardupilot_gazebo/build | grep ArduPilotPlugin     # libArduPilotPlugin.so görünmeli
ls ~/ardupilot_gazebo/models | grep iris_with_ardupilot
```

### 5) Bu projeyi indirin

```bash
cd ~
git clone https://github.com/R-Tunahan-Kayahan/Sancak-simulation-2027.git sancak_sim
cd sancak_sim
```

*(Zip olarak indirdiyseniz: `unzip` edip klasörün içine girin.)*

### 6) Python bağımlılıkları

Ubuntu 24.04'te sistem Python'una doğrudan `pip install` yapılamaz; sanal ortam kullanın:

```bash
cd ~/sancak_sim
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> `python3-tk` (adım 1) sistem paketidir; sanal ortamda da çalışır.
> `pygame` yalnızca USB kumanda içindir; kurulamazsa klavye yine çalışır.

### 7) Model kopyalarını üretin

Her İHA'nın Gazebo ile ayrı bir haberleşme portu olması gerekir. Bu script üç ayrı model üretir (`models/` altına).
*(Atlarsanız `main.py` ilk **Başlat**'ta modelleri kendisi üretir.)*

```bash
bash setup/setup_models.sh
```

Çıktıda üç farklı port görmelisiniz:

```
iris_1 -> fdm_port_in=9002, kamera topic=/drone1/camera
iris_2 -> fdm_port_in=9012, kamera topic=/drone2/camera
iris_3 -> fdm_port_in=9022, kamera topic=/drone3/camera
```

### İHA görünümü ve alt kamera

Modeller `sancak/sim/model_builder.py` ile üretilir. Temel model ardupilot_gazebo'daki **orijinal Iris**'tir:
gövde ve pervane şekli (mesh'ler), kütle, motorlar ve ArduPilot eklentisi **aynen** korunur. Yalnızca üç şey değişir:

- **Bacaklar:** Iris'in ince dikme bacakları yerine yana açılan 4 karbon bacak + köpük kaplı 2 kızak
- **Kamera:** gövde altında sarı sönümleyici plaka, gimbal ve kamera (öne bakar, ~20° aşağı eğik)
- **Pervane renkleri:** öndeki iki pervane **turuncu**, arkadaki iki pervane **siyah**

Kamera çalışan bir Gazebo sensörüdür (640×480, 15 Hz). Görüntüyü izlemek için Gazebo'da sağ üstteki
⋮ menüsünden **Image Display** eklentisini açıp topic olarak `/drone1/camera` (ya da drone2 / drone3) seçin.
Terminalden: `gz topic -l | grep camera`

Görünümü değiştirmek için `model_builder.py` içindeki renkleri/ölçüleri düzenleyin ve `STYLE_VERSION`
değerini artırın; bir sonraki **Başlat**'ta modeller otomatik yeniden üretilir.

> Makine yavaşsa (RTF düşükse) kamerayı kapatmak için `camera_sensor(...)` satırını
> `restyle_frame()` içinden silin ya da `update_rate` değerini düşürün.

---

## Çalıştırma

```bash
cd ~/sancak_sim
source .venv/bin/activate
python3 main.py
```

1. Arayüzde **Başlat**'a basın. Gazebo ve 3 SITL otomatik açılır (log'da ilerlemeyi görürsünüz).
   Eski süreçler ya da dolu portlar varsa **kendiliğinden temizlenir**, önceden bir şey yapmanıza gerek yok.
2. EKF / GPS'in oturması **1–3 dakika** sürer.
3. Log'da **"SİSTEM HAZIR — 'Kalkış' (T) ile başlayın"** yazınca **T** ile kalkış yapın.
   *(Bu yazı çıkmadan T'ye basarsanız "Sürü hazır değil" uyarısı alırsınız.)*
4. Bitince **Durdur**'a basın ya da pencereyi kapatın; Gazebo ve SITL otomatik kapanır.
5. Gazebo penceresinde kamerayı İHA'ların **yan tarafına** çevirin; pitch/roll yükseklik farkı yandan daha iyi görünür.

### Otomatik port temizliği

SITL'in kullandığı portlar (TCP **5760 / 5770 / 5780**, UDP **9002 / 9012 / 9022**) doluysa **Başlat**
şu sırayla temizlemeyi dener ve log'a ne yaptığını yazar:

1. Eski `arducopter` ve `gz sim` süreçlerini kapatır.
2. Portu tutan (sizin kullanıcınıza ait) süreci bulup kapatır.
3. Bu portları yayınlayan **Docker konteynerlerini** durdurur (başka projeden kalmış SITL konteynerleri gibi).
4. Hâlâ doluysa, son çare olarak `--network host` ile açılmış konteynerleri durdurur.

Temizlenemezse (port root tarafından tutuluyorsa) ne yapılacağını söyleyen bir hata gösterir.
Program kapanırken (pencere, Ctrl+C ya da terminalin kapanması) başlattığı Gazebo ve SITL süreçlerini de kapatır.

> **Dikkat:** 3. ve 4. adımlar Docker konteynerlerini durdurur. Aynı portları kullanan önemli bir konteyneriniz
> varsa, projeyi başlatmadan önce onu başka bir porta alın.

## Kullanım

| Tuş | İşlev |
|---|---|
| **T** / **L** | Kalkış / İniş (RTL: başlangıç formasyonuna dönüp kalkış noktasına iner) |
| **W / S** | İleri / geri *(Manevra Modunda: pitch)* |
| **A / D** | Sol / sağ *(Manevra Modunda: roll)* |
| **R / F** | Yüksel / alçal *(yalnızca Sürü Hareket Modunda)* |
| **Q / E** | Yaw — yön / formasyon rotasyonu |
| **1 / 2 / 3** | Çizgi / V / Ok Başı formasyonu |
| **M** | Sürü Hareket Modu (yalnızca hareket) ↔ Manevra Modu (yalnızca manevra) |
| **Z / X / C** | Tek tuş pitch / roll / yaw manevrası *(yalnızca Manevra Modunda)* |
| **Space** | Dur (manevrayı iptal et, hover) |

Tuşlar, arayüz penceresi odaktayken çalışır (pencereye bir kez tıklayın). İrtifa kutusuna değer yazıp **Git**
diyerek formasyon bozulmadan irtifa değiştirebilirsiniz (3–30 m, yalnızca Sürü Hareket Modunda).

> **Not:** **Pitch**, Çizgi formasyonunda görünmez (İHA'lar pitch ekseni üzerinde yan yana dizilidir).
> Pitch'i görmek için önce **V** veya **Ok Başı** formasyonunu seçin. Roll her formasyonda görünür.

### USB kumanda / joystick

```bash
python3 -m sancak.input.joystick       # eksen ve buton numaralarını gösterir
```

Çıkan numaralara göre `sancak/config.py` içindeki `JOY_AXIS` ve `JOY_BUTTONS` değerlerini düzenleyin.
RC verici USB dongle ile bağlıysa o da joystick olarak görünür.

## Yol ayarları

ArduPilot ve eklenti varsayılan olarak `~/ardupilot` ve `~/ardupilot_gazebo` içinde aranır.
Başka yerdeyse (kalıcı olması için `~/.bashrc` dosyasına da ekleyin):

```bash
export ARDUPILOT_DIR=/yol/ardupilot
export ARDUPILOT_GAZEBO_DIR=/yol/ardupilot_gazebo
```

`/yol/...` yazan yeri **kendi gerçek klasörünüzle** değiştirin.

## Parametreler

Hepsi [`sancak/config.py`](sancak/config.py) içindedir:

| Parametre | Varsayılan | Anlamı |
|---|---|---|
| `TAKEOFF_ALT` | 10 m | Kalkış irtifası |
| `FORMATION_SPACING` | 7 m | İHA'lar arası formasyon mesafesi |
| `MOVE_SPEED` | 3 m/s | Sürü Hareket Modu hızı |
| `MAX_TILT_DEG` | 25° | Pitch/roll manevra açısı |
| `TILT_RATE_DEG` | 20°/s | Eğilme hızı |
| `YAW_RATE_DEG` | 30°/s | Formasyon rotasyon hızı |
| `APF_RADIUS` / `APF_K` | 6 m / 20 | Çarpışmadan kaçınma |

## Proje yapısı

```
main.py                     arayüzü açar
requirements.txt
setup/setup_models.sh       3 İHA modelini üretir (sancak/sim/model_builder.py'yi çağırır)
params/sancak_swarm.parm    SITL için quadcopter (X) çerçeve parametreleri
worlds/sancak_suru.sdf      Gazebo Harmonic dünyası (3 İHA + kırmızı/mavi pad)
sancak/
  config.py                 tüm ayarlar
  gui/app.py                Tkinter arayüz
  swarm.py                  ortak sürü durumu + tek-kumanda hareket döngüsü
  agent.py                  her İHA'nın kendi slot / APF / setpoint hesabı + kendi panel logları
  assign.py                 dinamik slot ataması (Macar algoritması, toplam yol minimizasyonu)
  drone.py                  pymavlink ile tek İHA arayüzü
  apf.py                    çarpışmadan kaçınma
  geo.py                    koordinat dönüşümleri
  formations/               line.py · v_formation.py · arrow.py
  commands/                 takeoff · land · formation · altitude · pitch · roll · yaw · mode · hover
  input/                    keyboard.py · joystick.py
  sim/launcher.py           Gazebo + SITL başlat/durdur, otomatik port temizliği
  sim/model_builder.py      İHA modellerini üretir (Iris + kızaklı bacak, alt kamera, pervane renkleri)
tests/test_logic.py         donanımsız mantık testi (formasyon, geo, dinamik atama, sürü)
```

### Dinamik slot ataması

Formasyon tuşuna (1/2/3) basılınca `Swarm.set_formation()` her İHA'nın o anki konumunu sürü gövde
çerçevesine çevirir, yeni formasyonun slotlarıyla arasındaki mesafeleri hesaplar ve **toplam yolu
en kısa yapan** eşleştirmeyi seçer. Örneğin Çizgi → V geçişinde ortadaki İHA, V'nin ucuna (lider
slotuna) en yakın olduğu için oraya geçer; uçtaki İHA'lar sürünün öbür tarafına koşmaz. Aynı atama
kalkışta da yapılır. Log'da seçilen atama ve sabit sıraya göre kazanılan yol yazılır:

```
Formasyon V atama: drone1->slot 2, drone2->slot 1, drone3->slot 3  (toplam yol 12.1 m; sabit sıra olsaydı 16.2 m)
```

Slot sayısı ile İHA sayısı hep eşittir; algoritma herhangi bir N için çalışır (`sancak/assign.py`).
Eşit maliyetli durumda önceki atama korunur, yani aynı formasyona tekrar basmak İHA'ları yer değiştirmez.

### Yeni formasyon eklemek

1. `sancak/formations/` içine `Formation` sınıfından türeyen bir dosya ekleyin (`line.py` örnek).
2. `sancak/formations/__init__.py` içindeki listeye ekleyin.

### Yeni komut eklemek

1. `sancak/commands/` içine `NAME`, `LABEL`, `SCRIPTED` ve `run(swarm, **kw)` içeren bir dosya ekleyin.
2. `sancak/commands/__init__.py` içindeki listeye ekleyin. Arayüz, klavye ve joystick aynı `dispatch()` fonksiyonunu kullanır.

## Nasıl çalışır?

- `sim/launcher.py` Gazebo'yu (`gz sim`) ve her İHA için bir ArduCopter SITL sürecini (`--model JSON`) başlatır.
- `drone.py` her SITL'e `pymavlink` ile TCP üzerinden bağlanır (portlar 5760, 5770, 5780).
- `swarm.py` sürünün ortak referansını (merkez, yön, eğim, formasyon) kumanda girdisine göre ilerletir.
- `agent.py` her İHA için ayrı bir iş parçacığıdır: referanstan kendi formasyon slotunu hesaplar, APF itmesini
  ekler ve kendi setpoint'ini ArduPilot'a (GUIDED modu) gönderir.
- Formasyon değişiminde `swarm.py` slotları İHA'lara dinamik dağıtır (`assign.py`); ajanlar sadece kendilerine
  atanan slotu (`state.slots`) kullanır.
- Roll/pitch, formasyon ofsetlerine Z (yükseklik) katkısı olarak uygulanır; böylece sürü merkezi sabit kalırken
  formasyon rijit bir kanat gibi eğilir.

## İHA log panelleri

Sağdaki ana logun altında her İHA için ayrı bir panel vardır; başlıktaki çip İHA'nın durumunu
(`ARM · GUIDED` gibi) gösterir. Panelde şunlar akar: bağlandı, GPS fix, arm'a hazır, ARM/DISARM, mod değişimi,
kalkış komutu/irtifa, hangi slota geçiyor / oturdu, SITL uyarıları ve 3 sn'de bir konum (N/E/irtifa), hız, hedefe
kalan mesafe. Aynı kayıtlar `logs/drones.log` dosyasına da yazılır. **Temizle** ve **A+/A−** panelleri de etkiler.

## Mantık testi

Simülatör gerektirmez:

```bash
python3 -m tests.test_logic
```

## Sorun giderme

**`gazebo: command not found`**
Gazebo Classic değil Harmonic kullanılır. Komut `gz sim`'dir. Kurulum için adım 2.

**Portlar dolu / drone1 konumu saçma (örn. `N=8500719`), drone1 kendiliğinden `GUIDED`**
5760/5770/5780 portlarını eski bir SITL tutuyor; çoğu zaman başka bir projeden kalma bir **Docker konteyneri**dir.
**Başlat** bunu kendiliğinden temizler (bkz. [Otomatik port temizliği](#otomatik-port-temizliği)).
Log'da "Portlar temizlenemedi" çıkarsa port root tarafından tutuluyordur; elle:
```bash
sudo ss -ltnp | grep -E ":576|:577|:578"
docker ps
docker ps -q | xargs -r docker stop
sudo pkill -9 -f arducopter; sudo pkill -9 -f "gz sim"
```

**`[Errno 111] Connection refused sleeping` log'da sürekli çıkıyor**
SITL henüz açılmamış ya da çökmüş. `logs/sitl1.log` dosyasının son satırlarına bakın.

**`waf configure` hata veriyor (`FileNotFoundError ... .conf_check_...`)**
ArduPilot'u elle derleyin (adım 3). Gerekirse `./waf distclean` yapıp tekrar `./waf configure --board sitl && ./waf copter`.

**`PreArm: Motors: Check frame class and type`**
SITL quadcopter çerçevesini bilmiyor. Bu proje `params/sancak_swarm.parm` dosyasını otomatik verir. Hâlâ çıkıyorsa
`logs/sitl1.log` içinde parametre dosyasının yüklendiğini kontrol edin.

**"Sürü hazır değil. Önce 'Başlat'a basın"**
"SİSTEM HAZIR" yazısı çıkmadan komut verdiniz. Log'da EKF/GPS'in oturmasını bekleyin.

**Pitch'te hiçbir şey olmuyor gibi görünüyor**
Çizgi formasyonunda pitch görünmez. V veya Ok Başı seçin ve kamerayı İHA'ların yan tarafına alın.

**`error: externally-managed-environment` (pip)**
Sanal ortam kullanın (adım 6). `pip install --break-system-packages` önerilmez.

**`ModuleNotFoundError: No module named 'tkinter'`**
`sudo apt install python3-tk`

**Gazebo çok yavaş / EKF hiç hazır olmuyor**
Gazebo penceresinin altındaki *Real Time Factor* değerine bakın; 0.3'ün altındaysa makine yetmiyor demektir.
Sanal makineye daha fazla çekirdek/RAM verin, 3D hızlandırmayı açın.

**Klavye çalışmıyor**
Arayüz penceresine bir kez tıklayın. Sağdaki "Klavye aktif" kutusu işaretli olmalı. İrtifa kutusunun içindeyken
tuşlar komut olarak algılanmaz.

## Bilinen sınırlar

- Sürüden birey ekleme/çıkarma, QR/renk görevleri ve failsafe gösterimleri bu sürümde **yoktur** (yalnızca Görev 2).
- Dünya dosyası 3 İHA için hazırdır; daha fazla İHA için `worlds/sancak_suru.sdf`, `setup/setup_models.sh` ve
  `config.NUM_DRONES` birlikte güncellenmelidir (yazılım katmanı N İHA'ya göre yazılmıştır).
- Geliştirme ve test: Ubuntu 24.04 (VMware), Gazebo Harmonic 8.15. Başka sürümlerde denenmemiştir.

## Lisans

Henüz bir lisans seçilmedi. Herkese açık yayınlamadan önce bir `LICENSE` dosyası ekleyin
(örn. [choosealicense.com](https://choosealicense.com/)).
