#!/usr/bin/env python3
"""socks5_server - Minimal SOCKS5 proxy."""
import argparse, socket, struct, threading, sys

def handle(client):
    try:
        ver, nmethods = struct.unpack("BB", client.recv(2))
        methods = client.recv(nmethods)
        client.sendall(struct.pack("BB", 5, 0))  # no auth
        ver, cmd, _, atyp = struct.unpack("BBBB", client.recv(4))
        if cmd != 1: client.close(); return  # only CONNECT
        if atyp == 1:
            addr = socket.inet_ntoa(client.recv(4))
        elif atyp == 3:
            n = struct.unpack("B", client.recv(1))[0]
            addr = client.recv(n).decode()
        elif atyp == 4:
            addr = socket.inet_ntop(socket.AF_INET6, client.recv(16))
        else: client.close(); return
        port = struct.unpack("!H", client.recv(2))[0]
        remote = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        remote.connect((addr, port))
        bind = remote.getsockname()
        reply = struct.pack("BBBB", 5, 0, 0, 1) + socket.inet_aton(bind[0]) + struct.pack("!H", bind[1])
        client.sendall(reply)
        print(f"CONNECT {addr}:{port}")
        def fwd(s, d):
            try:
                while True:
                    data = s.recv(4096)
                    if not data: break
                    d.sendall(data)
            except: pass
        t1 = threading.Thread(target=fwd, args=(client, remote), daemon=True)
        t2 = threading.Thread(target=fwd, args=(remote, client), daemon=True)
        t1.start(); t2.start(); t1.join()
    except Exception as e: print(f"Err: {e}")
    finally: client.close()

def main():
    p = argparse.ArgumentParser(description="SOCKS5 proxy")
    p.add_argument("-p","--port",type=int,default=1080)
    a = p.parse_args()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", a.port)); srv.listen(50)
    print(f"SOCKS5 on :{a.port}")
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c,), daemon=True).start()

if __name__ == "__main__": main()
