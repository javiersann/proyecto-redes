# NetGuard-DC — Sistema Distribuido de Monitoreo Ambiental y Control Crítico

Proyecto Final Integrador para la materia **Redes (Clave 1145C)** — Ingeniería en Software, Instituto Tecnológico de Sonora (ITSON)[cite: 1].

## Descripción del Proyecto
**NetGuard-DC** es una aplicación cliente-servidor desarrollada en Python sobre una topología de red segmentada en dos subredes IPv4 (`192.168.10.0/26` y `192.168.20.0/26`). Resuelve la supervisión ambiental en tiempo real de cuartos de telecomunicaciones combinando eficiencia en el transporte de telemetría y fiabilidad en el envío de alertas críticas.

### Arquitectura de Protocolos
* **UDP (Puerto 5005):** Transmisión continua de lecturas de temperatura y humedad serializadas en JSON desde los nodos sensores. Incluye control de secuencia (`seq_id`) en el servidor para detectar paquetes perdidos o desordenados sin bloquear el flujo.
* **TCP (Puerto 5006):** Canal orientado a conexión para alertas de umbral crítico y comandos administrativos remotos, garantizando la entrega mediante confirmaciones (`ACK_OK`).
* **HTTP (Puerto 8080):** Servicio web implementado en Python que expone una API REST (`/api/estado`) y un panel visual de monitoreo en tiempo real.

## Estructura del Repositorio
```text
proyecto-redes/
├── README.md
├── codigo/
│   ├── servidor_central.py   # Servidor concurrente (UDP, TCP y HTTP)
│   ├── nodo_sensor.py        # Cliente dual de telemetría UDP y alertas TCP
│   └── cliente_admin.py      # Consola administrativa para comandos TCP
├── docs/
│   ├── Reporte_Final_NetGuard.pdf
│   ├── Presentacion_NetGuard.pdf
│   └── capturas/             # Evidencias de red, monitoreo y cortafuegos
└── simulacion/
    └── topologia_netguard.pkt # Diseño físico y lógico en Cisco Packet Tracer