import urllib.request

from probros import PORT, get_local_ip


def get_external_ip():
    try:
        return urllib.request.urlopen("https://api.ipify.org", timeout=5).read().decode().strip()
    except Exception:
        return "unknown"


if __name__ == "__main__":
    local_ip = get_local_ip()
    external_ip = get_external_ip()

    print(f"Local:   http://127.0.0.1:{PORT}")
    print(f"LAN:     http://{local_ip}:{PORT}")
    print(f"Public:  http://{external_ip}:{PORT}")
