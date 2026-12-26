"""仓库系统的接口。"""
import json
import socket

HOST, PORT = "127.0.0.1", 9


def stock(sku: str) -> int:
    with socket.create_connection((HOST, PORT), timeout=3) as conn:
        conn.sendall(json.dumps({"sku": sku}).encode())
        return json.loads(conn.recv(1024))["stock"]
