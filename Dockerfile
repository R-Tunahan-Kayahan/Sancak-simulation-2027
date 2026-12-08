# Gercek dunya (goruntu isleme / otonom) calisma ortami
# ROS 2 Jazzy + MAVROS + OpenCV. Kod imaja GIRMEZ, klasorden baglanir (volume).

FROM ros:jazzy-ros-base

ENV DEBIAN_FRONTEND=noninteractive

# MAVROS, OpenCV, NumPy ve yardimci araclar
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-mavros \
    ros-jazzy-mavros-extras \
    python3-numpy \
    python3-opencv \
    wget \
    nano \
    && rm -rf /var/lib/apt/lists/*

# MAVROS'un konum hesabi icin GeographicLib veri seti
RUN /opt/ros/jazzy/lib/mavros/install_geographiclib_datasets.sh

# Kod buraya baglanacak (docker-compose.yml)
WORKDIR /ws/drone_vision_final

# ros imajindaki hazir 'ubuntu' kullanicisi (1000 numarali)
USER ubuntu

# exec ile acilan terminallerde ROS ortami otomatik yuklensin
RUN echo "source /opt/ros/jazzy/setup.bash" >> /home/ubuntu/.bashrc

CMD ["bash"]
