FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8

# 1) Temel araclar
RUN apt-get update && apt-get install -y --no-install-recommends \
    sudo git curl wget unzip ca-certificates gnupg lsb-release \
    build-essential cmake pkg-config python3 python3-pip python3-venv python3-tk \
    && rm -rf /var/lib/apt/lists/*

# 2) Gazebo Harmonic + eklenti derleme bagimliliklari
RUN curl -fsSL https://packages.osrfoundation.org/gazebo.gpg -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg \
 && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" > /etc/apt/sources.list.d/gazebo-stable.list \
 && apt-get update && apt-get install -y \
    gz-harmonic libgz-sim8-dev rapidjson-dev libopencv-dev \
    libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
    gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl \
    libegl1 libgl1 libxkbcommon-x11-0 x11-utils \
 && rm -rf /var/lib/apt/lists/*

# 3) Kullanici (ubuntu:24.04'teki hazir 1000 numarali kullaniciyi kaldir)
RUN (userdel -r ubuntu 2>/dev/null || true) \
 && useradd -m -s /bin/bash -u 1000 sancak \
 && echo "sancak ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/sancak
USER sancak
ENV USER=sancak LOGNAME=sancak
WORKDIR /home/sancak

# 4) ArduPilot (en uzun adim)
RUN git clone --recurse-submodules --depth 1 --shallow-submodules https://github.com/ArduPilot/ardupilot.git
WORKDIR /home/sancak/ardupilot
RUN SKIP_AP_GIT_CHECK=1 Tools/environment_install/install-prereqs-ubuntu.sh -y
ENV VIRTUAL_ENV=/home/sancak/venv-ardupilot
ENV PATH=/home/sancak/venv-ardupilot/bin:$PATH
RUN test -x /home/sancak/venv-ardupilot/bin/python
RUN ./waf configure --board sitl && ./waf -j4 copter

# 5) ardupilot_gazebo eklentisi
WORKDIR /home/sancak
RUN git clone https://github.com/ArduPilot/ardupilot_gazebo.git \
 && cd ardupilot_gazebo && mkdir build && cd build \
 && GZ_VERSION=harmonic cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo \
 && make -j4

ENV GZ_VERSION=harmonic \
    ARDUPILOT_DIR=/home/sancak/ardupilot \
    ARDUPILOT_GAZEBO_DIR=/home/sancak/ardupilot_gazebo \
    GZ_SIM_SYSTEM_PLUGIN_PATH=/home/sancak/ardupilot_gazebo/build \
    GZ_SIM_RESOURCE_PATH=/home/sancak/ardupilot_gazebo/models:/home/sancak/ardupilot_gazebo/worlds

# 6) Sancak projesi (kod en sona: kod degisince ustteki katmanlar yeniden derlenmez)
WORKDIR /home/sancak/Sancak-simulation-2027
COPY --chown=sancak:sancak requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=sancak:sancak . .
RUN mkdir -p logs && bash setup/setup_models.sh

CMD ["python3", "main.py"]
