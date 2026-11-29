import socket, concurrent.futures
def probe(ip):
    s = socket.socket(); s.settimeout(0.35)
    try:
        s.connect((ip, 5555)); return ip
    except Exception:
        return None
    finally:
        s.close()
ips = [f'192.168.31.{i}' for i in range(1, 255)]
with concurrent.futures.ThreadPoolExecutor(max_workers=64) as ex:
    hits = [r for r in ex.map(probe, ips) if r]
print('adb 5555 open on:', hits)
