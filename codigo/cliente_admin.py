import socket
import json

SERVER_IP = "192.168.20.10"
TCP_PORT = 5006

while True:
    comando = input("\nIngresa orden administrativa TCP (o 'salir'): ")
    if comando.lower() == "salir":
        break
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(3.0)
            s.connect((SERVER_IP, TCP_PORT))
            payload = {
                "origen": "PC-Admin (192.168.20.20)",
                "tipo": "COMANDO_ADMIN",
                "detalle": comando
            }
            s.sendall(json.dumps(payload).encode("utf-8"))
            resp = json.loads(s.recv(1024).decode("utf-8"))
            print(f"[OK] Servidor confirmó recepción: {resp}")
    except Exception as e:
        print(f"[FALLO DE CONEXIÓN TCP] {e}")