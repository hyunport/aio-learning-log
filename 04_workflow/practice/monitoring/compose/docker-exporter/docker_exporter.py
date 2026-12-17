"""Small Prometheus exporter for Docker container state and resource usage."""

import http.client
import json
import socket
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote


SOCKET_PATH = "/var/run/docker.sock"


class DockerConnection(http.client.HTTPConnection):
    def __init__(self):
        super().__init__("localhost", timeout=5)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(SOCKET_PATH)


def docker_get(path):
    connection = DockerConnection()
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read()
        if response.status != 200:
            raise RuntimeError(f"Docker API returned HTTP {response.status} for {path}")
        return json.loads(body)
    finally:
        connection.close()


def label_value(value):
    return json.dumps(str(value), ensure_ascii=False)


def metric(name, value, labels):
    label_text = ",".join(f"{key}={label_value(value)}" for key, value in labels.items())
    return f"{name}{{{label_text}}} {value}\n"


def scrape():
    containers = docker_get("/containers/json?all=1")
    running_containers = [item for item in containers if item.get("State") == "running"]
    with ThreadPoolExecutor(max_workers=12) as executor:
        stats = list(executor.map(
            lambda item: docker_get(f"/containers/{quote(item['Id'])}/stats?stream=false"),
            running_containers,
        ))
    stats_by_id = {item["Id"]: stat for item, stat in zip(running_containers, stats)}
    lines = [
        "# HELP docker_container_up Docker container is running.\n",
        "# TYPE docker_container_up gauge\n",
        "# HELP docker_container_memory_working_set_bytes Docker memory usage minus inactive file cache.\n",
        "# TYPE docker_container_memory_working_set_bytes gauge\n",
        "# HELP docker_container_cpu_usage_seconds_total Docker cumulative CPU usage.\n",
        "# TYPE docker_container_cpu_usage_seconds_total counter\n",
        "# HELP docker_container_network_receive_bytes_total Docker cumulative network receive bytes.\n",
        "# TYPE docker_container_network_receive_bytes_total counter\n",
        "# HELP docker_container_network_transmit_bytes_total Docker cumulative network transmit bytes.\n",
        "# TYPE docker_container_network_transmit_bytes_total counter\n",
    ]
    for container in containers:
        docker_labels = container.get("Labels") or {}
        labels = {
            "project": docker_labels.get("com.docker.compose.project", ""),
            "service": docker_labels.get("com.docker.compose.service", ""),
            "name": (container.get("Names") or [container["Id"][:12]])[0].lstrip("/"),
        }
        running = container.get("State") == "running"
        lines.append(metric("docker_container_up", int(running), labels))
        if not running:
            continue
        stats = stats_by_id[container["Id"]]
        cpu_ns = ((stats.get("cpu_stats") or {}).get("cpu_usage") or {}).get("total_usage", 0)
        memory = stats.get("memory_stats") or {}
        inactive = (memory.get("stats") or {}).get("inactive_file", 0)
        working_set = max(0, memory.get("usage", 0) - inactive)
        networks = stats.get("networks") or {}
        rx_bytes = sum(item.get("rx_bytes", 0) for item in networks.values())
        tx_bytes = sum(item.get("tx_bytes", 0) for item in networks.values())
        lines.append(metric("docker_container_cpu_usage_seconds_total", cpu_ns / 1_000_000_000, labels))
        lines.append(metric("docker_container_memory_working_set_bytes", working_set, labels))
        lines.append(metric("docker_container_network_receive_bytes_total", rx_bytes, labels))
        lines.append(metric("docker_container_network_transmit_bytes_total", tx_bytes, labels))
    return "".join(lines).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_error(404)
            return
        try:
            body = scrape()
        except Exception as error:
            self.log_error("scrape failed: %s", error)
            self.send_error(503, "Docker scrape failed")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 9101), Handler).serve_forever()
