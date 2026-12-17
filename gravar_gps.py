"""Aguardar dados recentes dos dois sensores antes de abrir o MCAP."""
import math
import os
import sys
import time

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import NavSatFix, PointCloud2
from velodyne_msgs.msg import VelodyneScan


def aguardar_sensores(compacto):
    rclpy.init()
    node = rclpy.create_node("verificar_recolha")
    ultimos = {"/novatel/oem7/fix": 0, "/velodyne_points": 0}

    def gps(msg):
        if msg.status.status >= 0 and math.isfinite(msg.latitude) and math.isfinite(msg.longitude):
            ultimos["/novatel/oem7/fix"] = time.monotonic()

    def lidar(msg):
        if msg.width and msg.height:
            ultimos["/velodyne_points"] = time.monotonic()

    node.create_subscription(NavSatFix, "/novatel/oem7/fix", gps, qos_profile_sensor_data)
    node.create_subscription(PointCloud2, "/velodyne_points", lidar, qos_profile_sensor_data)
    if compacto:
        ultimos["/velodyne_packets"] = 0

        def pacotes(msg):
            if msg.packets:
                ultimos["/velodyne_packets"] = time.monotonic()

        node.create_subscription(VelodyneScan, "/velodyne_packets", pacotes, qos_profile_sensor_data)
    limite = time.monotonic() + 120
    anterior = None
    try:
        while rclpy.ok():
            agora = time.monotonic()
            falta = [nome for nome, t in ultimos.items() if not t or agora - t > 2]
            if not falta:
                return
            if falta != anterior:
                print("À espera de dados válidos em", ", ".join(falta))
                anterior = falta
            if agora >= limite:
                raise SystemExit("Sem gravação. Faltam dados em " + ", ".join(falta))
            rclpy.spin_once(node, timeout_sec=0.5)
        raise SystemExit(1)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    compacto = sys.argv[1:] == ["1"]
    aguardar_sensores(compacto)
    topicos = ["novatel/oem7/.*", "velodyne_packets", "tf", "tf_static"]
    if not compacto:
        topicos.append("velodyne_points")
    pasta = time.strftime("/data/g00_velodyne_gps_%Y%m%d_%H%M%S")
    if compacto:
        pasta += "_compacto"
    print("GPS e LiDAR disponíveis. A iniciar gravação em", pasta)
    os.execlp("ros2", "ros2", "bag", "record", "-s", "mcap", "-o", pasta,
              "-e", "^/(" + "|".join(topicos) + ")$")
