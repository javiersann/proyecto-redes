import socket
import threading
import json
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

SERVER_IP = "192.168.20.10"
UDP_PORT = 5005
TCP_PORT = 5006
HTTP_PORT = 8080

# Estado compartido en memoria
estado_red = {
    "nodos": {},
    "alertas": [],
    "paquetes_recibidos": 0,
    "paquetes_perdidos": 0,
    "paquetes_desordenados": 0
}
lock = threading.Lock()


def iniciar_servidor_udp():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((SERVER_IP, UDP_PORT))
    print(f"[UDP] Escuchando telemetría en {SERVER_IP}:{UDP_PORT}")

    while True:
        try:
            data, addr = sock.recvfrom(4096)
            payload = json.loads(data.decode("utf-8"))
            nodo_id = payload["nodo_id"]
            seq = payload["seq_id"]

            with lock:
                estado_red["paquetes_recibidos"] += 1
                nodo_info = estado_red["nodos"].get(nodo_id, {"ultimo_seq": 0})
                ultimo = nodo_info["ultimo_seq"]

                # Control de pérdida y desorden en UDP
                if ultimo > 0:
                    if seq > ultimo + 1:
                        perdidos = seq - (ultimo + 1)
                        estado_red["paquetes_perdidos"] += perdidos
                        print(f"[UDP-WARN] {nodo_id}: Se perdieron {perdidos} paquete(s) antes de seq={seq}")
                    elif seq < ultimo:
                        estado_red["paquetes_desordenados"] += 1
                        print(f"[UDP-WARN] {nodo_id}: Paquete desordenado seq={seq} (último={ultimo})")

                estado_red["nodos"][nodo_id] = {
                    "ip": addr[0],
                    "temp": payload["temperatura"],
                    "hum": payload["humedad"],
                    "ultimo_seq": max(ultimo, seq),
                    "actualizado": datetime.now().strftime("%H:%M:%S")
                }
        except Exception as e:
            print(f"[UDP-ERROR] {e}")


def manejar_cliente_tcp(conn, addr):
    try:
        raw = conn.recv(4096)
        if not raw:
            return
        mensaje = json.loads(raw.decode("utf-8"))
        registro = {
            "hora": datetime.now().strftime("%H:%M:%S"),
            "origen": f"{mensaje.get('origen', addr[0])}",
            "tipo": mensaje.get("tipo", "EVENTO"),
            "detalle": mensaje.get("detalle", "")
        }
        with lock:
            estado_red["alertas"].insert(0, registro)
            estado_red["alertas"] = estado_red["alertas"][:15]  # Mantener últimas 15

        print(f"[TCP-CRÍTICO] {registro['hora']} | {registro['origen']} -> {registro['detalle']}")
        respuesta = {"status": "ACK_OK", "timestamp": registro["hora"]}
        conn.sendall(json.dumps(respuesta).encode("utf-8"))
    except Exception as e:
        print(f"[TCP-ERROR] {e}")
    finally:
        conn.close()


def iniciar_servidor_tcp():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((SERVER_IP, TCP_PORT))
    sock.listen(5)
    print(f"[TCP] Escuchando alertas y comandos en {SERVER_IP}:{TCP_PORT}")

    while True:
        conn, addr = sock.accept()
        threading.Thread(target=manejar_cliente_tcp, args=(conn, addr), daemon=True).start()


class MonitorHTTPHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Silenciar logs HTTP estándar para mantener limpia la consola

    def do_GET(self):
        if self.path == "/api/estado":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            with lock:
                self.wfile.write(json.dumps(estado_red).encode("utf-8"))
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>NetGuard-DC | Monitor de Red</title>
<style>
  body { font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 20px; }
  h1 { color: #38bdf8; }
  .grid { display: flex; gap: 15px; margin-bottom: 20px; }
  .card { background: #1e293b; padding: 15px; border-radius: 8px; flex: 1; border: 1px solid #334155; }
  table { width: 100%; border-collapse: collapse; background: #1e293b; margin-bottom: 20px; }
  th, td { padding: 10px; border: 1px solid #334155; text-align: left; }
  th { background: #0284c7; color: white; }
  .alerta { color: #f87171; font-weight: bold; }
</style>
</head>
<body>
  <h1>NetGuard-DC — Panel de Monitoreo en Tiempo Real (HTTP/TCP/UDP)</h1>
  <div class="grid">
    <div class="card"><h3>Paquetes UDP Recibidos</h3><p id="rec">0</p></div>
    <div class="card"><h3>Paquetes UDP Perdidos</h3><p id="per" class="alerta">0</p></div>
    <div class="card"><h3>Paquetes Desordenados</h3><p id="des">0</p></div>
  </div>
  <h2>Nodos Sensores Activos (Subred 192.168.10.0/26)</h2>
  <table><thead><tr><th>Nodo</th><th>IP Origen</th><th>Temp (°C)</th><th>Humedad (%)</th><th>Último Seq</th><th>Hora</th></tr></thead><tbody id="nodos"></tbody></table>
  <h2>Registro de Eventos Críticos (Canal Seguro TCP)</h2>
  <table><thead><tr><th>Hora</th><th>Origen</th><th>Tipo</th><th>Detalle</th></tr></thead><tbody id="alertas"></tbody></table>
  <script>
    async function actualizar() {
      const res = await fetch('/api/estado');
      const data = await res.json();
      document.getElementById('rec').innerText = data.paquetes_recibidos;
      document.getElementById('per').innerText = data.paquetes_perdidos;
      document.getElementById('des').innerText = data.paquetes_desordenados;

      let rowsNodos = '';
      for (const [id, info] of Object.entries(data.nodos)) {
        rowsNodos += `<tr><td>${id}</td><td>${info.ip}</td><td>${info.temp} °C</td><td>${info.hum}%</td><td>#${info.ultimo_seq}</td><td>${info.actualizado}</td></tr>`;
      }
      document.getElementById('nodos').innerHTML = rowsNodos;

      let rowsAlertas = '';
      data.alertas.forEach(a => {
        rowsAlertas += `<tr><td>${a.hora}</td><td>${a.origen}</td><td class="alerta">${a.tipo}</td><td>${a.detalle}</td></tr>`;
      });
      document.getElementById('alertas').innerHTML = rowsAlertas;
    }
    setInterval(actualizar, 1000);
    actualizar();
  </script>
</body>
</html>"""
            self.wfile.write(html.encode("utf-8"))


if __name__ == "__main__":
    threading.Thread(target=iniciar_servidor_udp, daemon=True).start()
    threading.Thread(target=iniciar_servidor_tcp, daemon=True).start()
    httpd = HTTPServer((SERVER_IP, HTTP_PORT), MonitorHTTPHandler)
    print(f"[HTTP] Dashboard web disponible en http://{SERVER_IP}:{HTTP_PORT}")
    httpd.serve_forever()