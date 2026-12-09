import socket
import json
import time
import random
import sys

SERVER_IP = "192.168.20.10"
UDP_PORT = 5005
TCP_PORT = 5006

NODO_ID = sys.argv[1] if len(sys.argv) > 1 else "Nodo-Sensor-01"
CLIENT_IP = sys.argv[2] if len(sys.argv) > 2 else "192.168.10.10"


def enviar_alerta_tcp(temperatura):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(3.0)
            s.bind((CLIENT_IP, 0))
            s.connect((SERVER_IP, TCP_PORT))
            alerta = {
                "origen": f"{NODO_ID} ({CLIENT_IP})",
                "tipo": "UMBRAL_CRITICO",
                "detalle": f"Sobrecalentamiento detectado: {temperatura} °C. Solicitando enfriamiento."
            }
            s.sendall(json.dumps(alerta).encode("utf-8"))
            resp = json.loads(s.recv(1024).decode("utf-8"))
            print(f"[{NODO_ID} -> TCP] Alerta confirmada por servidor: {resp['status']}")
    except Exception as e:
        print(f"[{NODO_ID} -> TCP-ERROR] No se pudo entregar alerta crítica: {e}")


def ejecutar_sensor():
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.bind((CLIENT_IP, 0))
    seq_id = 0

    print(f"Iniciando {NODO_ID} en {CLIENT_IP} -> destino {SERVER_IP}")
    while True:
        seq_id += 1
        # Simular pérdida ocasional de paquete cada 15 envíos para demostrar detección UDP
        if seq_id % 15 == 0:
            print(f"[{NODO_ID} -> UDP] Simulando pérdida en red del paquete #{seq_id}")
            time.sleep(1)
            continue

        temp = round(random.uniform(21.0, 31.5), 1)
        hum = round(random.uniform(40.0, 60.0), 1)

        paquete = {
            "nodo_id": NODO_ID,
            "seq_id": seq_id,
            "temperatura": temp,
            "humedad": hum
        }
        udp_sock.sendto(json.dumps(paquete).encode("utf-8"), (SERVER_IP, UDP_PORT))
        print(f"[{NODO_ID} -> UDP] Seq #{seq_id} | Temp: {temp}°C | Hum: {hum}%")

        # Si supera 29.5°C, escalar por canal fiable TCP
        if temp > 29.5:
            enviar_alerta_tcp(temp)

        time.sleep(1.5)


if __name__ == "__main__":
    ejecutar_sensor()