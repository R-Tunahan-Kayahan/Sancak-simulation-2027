"""Gazebo Harmonic (gz sim) + 3 ArduCopter SITL (JSON backend) başlatır/durdurur.
Çıktılar logs/*.log dosyalarına gider.

Port temizliği OTOMATİKTİR: 'Başlat'a basıldığında eski SITL/Gazebo süreçleri ve (varsa) bu
portları tutan Docker konteynerleri kapatılır; program kapanırken de başlatılan her şey kapatılır.
"""
import atexit
import logging
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from .. import config
from . import model_builder

log = logging.getLogger("sancak.sim")

# Başlamadan önce temizlenecek eski süreç desenleri
_STALE_PATTERNS = ("build/sitl/bin/arducopter", "gz sim", "gz-sim")


# ---------------------------------------------------------------- port yardımcıları
def _tcp_ports():
    return [config.tcp_port(i) for i in range(config.NUM_DRONES)]


def _udp_ports():
    # SITL JSON backend / Gazebo eklentisi FDM portları: 9002 + 10*i
    return [9002 + 10 * i for i in range(config.NUM_DRONES)]


def _tcp_busy(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)   # TIME_WAIT yanlış alarm vermesin
    try:
        s.bind(("0.0.0.0", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


def _udp_busy(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.bind(("0.0.0.0", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


def busy_ports():
    return ([("tcp", p) for p in _tcp_ports() if _tcp_busy(p)] +
            [("udp", p) for p in _udp_ports() if _udp_busy(p)])


def _socket_inodes(proto, port):
    """/proc/net/<proto> içinden verilen yerel portu dinleyen soketlerin inode'ları."""
    inodes = set()
    for name in (proto, proto + "6"):
        try:
            lines = Path(f"/proc/net/{name}").read_text().splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            f = line.split()
            if len(f) < 10:
                continue
            try:
                lport = int(f[1].split(":")[1], 16)
            except (IndexError, ValueError):
                continue
            if lport != port:
                continue
            if proto == "tcp" and f[3] != "0A":          # sadece LISTEN
                continue
            inodes.add(f[9])
    return inodes


def port_owners(proto, port):
    """Portu tutan süreçlerin pid'leri (yalnızca kendi kullanıcımıza ait olanlar görülebilir)."""
    inodes = _socket_inodes(proto, port)
    if not inodes:
        return set()
    pids = set()
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            for fd in (d / "fd").iterdir():
                try:
                    t = os.readlink(fd)
                except OSError:
                    continue
                m = re.fullmatch(r"socket:\[(\d+)\]", t)
                if m and m.group(1) in inodes:
                    pids.add(int(d.name))
                    break
        except (PermissionError, FileNotFoundError, ProcessLookupError):
            continue
    pids.discard(os.getpid())
    return pids


def _docker(*args, timeout=20):
    if not shutil.which("docker"):
        return None
    try:
        r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    except Exception:
        return None
    return r if r.returncode == 0 else None


def _published_ports(ports_field):
    """'0.0.0.0:5760->5760/tcp, 0.0.0.0:5770-5780->5770-5780/tcp' -> {5760, 5770, ...}"""
    out = set()
    for a, b in re.findall(r":(\d+)(?:-(\d+))?->", ports_field):
        out.update(range(int(a), int(b or a) + 1))
    return out


def _stop_docker_holding(ports, include_host_network=False):
    """Bu portları yayınlayan Docker konteynerlerini durdurur. Durdurulanların adlarını döndürür."""
    stopped = []
    r = _docker("ps", "--format", "{{.ID}}\t{{.Names}}\t{{.Ports}}")
    if r is None:
        return stopped
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        cid, name, pp = parts[0], parts[1], parts[2]
        if _published_ports(pp) & set(ports):
            if _docker("stop", cid, timeout=40) is not None:
                stopped.append(name)
    if include_host_network:       # son çare: --network host ile açılmış konteynerler portu doğrudan tutar
        r = _docker("ps", "--filter", "network=host", "--format", "{{.ID}}\t{{.Names}}")
        if r is not None:
            for line in r.stdout.splitlines():
                cid, _, name = line.partition("\t")
                if cid and _docker("stop", cid, timeout=40) is not None:
                    stopped.append(name + " (host ağı)")
    return stopped


def free_ports(timeout=12):
    """Gerekli portlar doluysa, onları tutanları otomatik kapatır. Temizlenemezse RuntimeError."""
    busy = busy_ports()
    if not busy:
        return
    log.info("Dolu portlar bulundu %s, otomatik temizleniyor...", [p for _, p in busy])

    def wait_free(sec):
        t0 = time.time()
        while time.time() - t0 < sec:
            if not busy_ports():
                return True
            time.sleep(0.5)
        return not busy_ports()

    # 1) eski SITL / Gazebo süreçleri
    for pat in _STALE_PATTERNS:
        subprocess.run(["pkill", "-9", "-f", pat], check=False)
    if wait_free(2):
        log.info("Portlar temizlendi.")
        return

    # 2) portu tutan (kendi kullanıcımıza ait) süreçler
    for proto, port in busy_ports():
        for pid in port_owners(proto, port):
            try:
                os.kill(pid, signal.SIGKILL)
                log.info("%s/%d portunu tutan süreç (pid=%d) kapatıldı", proto, port, pid)
            except (PermissionError, ProcessLookupError):
                pass
    if wait_free(2):
        log.info("Portlar temizlendi.")
        return

    # 3) bu portları yayınlayan Docker konteynerleri
    ports = [p for _, p in busy_ports()]
    stopped = _stop_docker_holding(ports)
    if stopped:
        log.info("Portu tutan Docker konteynerleri durduruldu: %s", ", ".join(stopped))
    if wait_free(timeout / 3):
        log.info("Portlar temizlendi.")
        return

    # 4) son çare: host ağı kullanan konteynerler
    stopped = _stop_docker_holding(ports, include_host_network=True)
    if stopped:
        log.info("Host ağı kullanan Docker konteynerleri durduruldu: %s", ", ".join(stopped))
    if wait_free(timeout / 3):
        log.info("Portlar temizlendi.")
        return

    left = busy_ports()
    raise RuntimeError(
        f"Portlar temizlenemedi: {[p for _, p in left]}. Portu root ya da başka bir kullanıcı "
        "tutuyor olabilir. Elle temizleyin: sudo pkill -9 -f arducopter ; sudo pkill -9 -f 'gz sim' ; "
        "docker ps  (konteyner varsa: docker stop <id>)")


# ---------------------------------------------------------------- başlatıcı
class SimLauncher:
    def __init__(self):
        self.procs = []
        atexit.register(self._cleanup_on_exit)           # pencere/program kapanınca her şeyi kapat
        for sig in (signal.SIGTERM, signal.SIGHUP):      # terminal kapanırsa da
            try:
                signal.signal(sig, self._on_signal)
            except (ValueError, OSError):
                pass

    def _cleanup_on_exit(self):
        if self.procs:                                   # yalnızca bizim başlattıklarımız varsa
            self.stop()

    def _on_signal(self, signum, frame):
        self._cleanup_on_exit()
        os._exit(0)

    def check_paths(self):
        err = []
        if not (config.ARDUPILOT_DIR / "Tools" / "autotest" / "sim_vehicle.py").exists():
            err.append(f"sim_vehicle.py yok: {config.ARDUPILOT_DIR} (ARDUPILOT_DIR ayarlayın)")
        if not (config.ARDUPILOT_DIR / "build" / "sitl" / "bin" / "arducopter").exists():
            err.append("arducopter derlenmemiş -> cd $ARDUPILOT_DIR && ./waf configure --board sitl && ./waf copter")
        if not (config.ARDUPILOT_GAZEBO_DIR / "build" / "libArduPilotPlugin.so").exists():
            err.append(f"libArduPilotPlugin.so yok: {config.ARDUPILOT_GAZEBO_DIR}/build")
        if not config.PARAM_FILE.exists():
            err.append(f"Parametre dosyası yok: {config.PARAM_FILE}")
        if not model_builder.models_up_to_date(config.MODELS_DIR, config.NUM_DRONES):
            # Modeller yoksa ya da eski (iris) görünümdeyse SANCAK görünümüyle otomatik üret
            try:
                model_builder.build(config.ARDUPILOT_GAZEBO_DIR, config.MODELS_DIR,
                                    config.NUM_DRONES, log=log.info)
                log.info("İHA modelleri SANCAK görünümüyle üretildi (models/).")
            except Exception as e:  # noqa: BLE001
                err.append(f"Modeller üretilemedi: {e} -> bash setup/setup_models.sh çalıştırın")
        return err

    def _env(self):
        env = os.environ.copy()
        gz = config.ARDUPILOT_GAZEBO_DIR
        env["GZ_SIM_RESOURCE_PATH"] = ":".join(filter(None, [
            str(config.MODELS_DIR), str(gz / "models"), str(gz / "worlds"),
            env.get("GZ_SIM_RESOURCE_PATH")]))
        env["GZ_SIM_SYSTEM_PLUGIN_PATH"] = ":".join(filter(None, [
            str(gz / "build"), env.get("GZ_SIM_SYSTEM_PLUGIN_PATH")]))
        return env

    def _spawn(self, name, cmd, cwd):
        config.LOG_DIR.mkdir(parents=True, exist_ok=True)
        f = open(config.LOG_DIR / f"{name}.log", "w")
        p = subprocess.Popen(cmd, cwd=str(cwd), env=self._env(), stdout=f,
                             stderr=subprocess.STDOUT, start_new_session=True)
        self.procs.append((name, p))
        log.info("%s başlatıldı (pid=%d) -> logs/%s.log", name, p.pid, name)

    def start(self):
        errs = self.check_paths()
        if errs:
            raise RuntimeError("Kurulum eksik:\n  " + "\n  ".join(errs))
        self.stop()                                   # eski artıkları temizle
        time.sleep(1)
        free_ports()                                  # hâlâ dolu port varsa otomatik boşalt
        self._spawn("gazebo", ["gz", "sim", "-v", "3", "-r", str(config.WORLD_FILE)], config.PROJECT_DIR)
        log.info("Gazebo'nun açılması bekleniyor (%d s)...", config.GAZEBO_WAIT)
        time.sleep(config.GAZEBO_WAIT)
        sv = str(config.ARDUPILOT_DIR / "Tools" / "autotest" / "sim_vehicle.py")
        for i in range(config.NUM_DRONES):
            self._spawn(f"sitl{i + 1}",
                        [sv, "-v", "ArduCopter", "-f", "gazebo-iris", "--model", "JSON",
                         "-I", str(i), "--sysid", str(i + 1), "--no-mavproxy", "--no-rebuild",
                         "-w", f"--add-param-file={config.PARAM_FILE}"],
                        config.ARDUPILOT_DIR / "ArduCopter")
            time.sleep(4)

    def stop(self):
        for name, p in self.procs:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGTERM)
            except Exception:
                pass
        for pat in _STALE_PATTERNS:
            subprocess.run(["pkill", "-f", pat], check=False)
        if self.procs:
            log.info("Simülasyon süreçleri durduruldu")
        self.procs.clear()
