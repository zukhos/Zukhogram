import importlib.util
import socket
import subprocess
import sys
from pathlib import Path


PORT = 54321
DESCRIPTION = "Zukhogram"
LOG_FILE = Path(__file__).with_name("probros_result.txt")


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for stream in self.streams:
            stream.write(text)
            stream.flush()

    def flush(self):
        for stream in self.streams:
            stream.flush()


def ensure_upnpclient():
    if importlib.util.find_spec("upnpclient") is None:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "upnpclient"])


def get_local_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    finally:
        sock.close()


def get_wan_service(device):
    for name in ("WANIPConn1", "WANPPPConn1"):
        service = getattr(device, name, None)
        if service:
            return service
    return None


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT

    ensure_upnpclient()
    import upnpclient

    local_ip = get_local_ip()
    print(f"Local IP: {local_ip}")
    print("Searching for UPnP router...")

    for device in upnpclient.discover():
        wan = get_wan_service(device)
        if not wan:
            continue

        try:
            wan.DeletePortMapping(NewRemoteHost="", NewExternalPort=port, NewProtocol="TCP")
        except Exception:
            pass

        wan.AddPortMapping(
            NewRemoteHost="",
            NewExternalPort=port,
            NewProtocol="TCP",
            NewInternalPort=port,
            NewInternalClient=local_ip,
            NewEnabled="1",
            NewPortMappingDescription=DESCRIPTION,
            NewLeaseDuration=0,
        )

        external_ip = wan.GetExternalIPAddress()["NewExternalIPAddress"]
        print(f"Done: router {external_ip}:{port} -> {local_ip}:{port}")
        print(f"External URL: http://{external_ip}:{port}")
        print(f"LAN URL: http://{local_ip}:{port}")
        return 0

    print(f"UPnP router not found. Add manually: TCP {port} -> {local_ip}:{port}")
    return 1


if __name__ == "__main__":
    with LOG_FILE.open("w", encoding="utf-8") as log:
        original_stdout = sys.stdout
        sys.stdout = Tee(original_stdout, log)
        try:
            raise SystemExit(main())
        finally:
            sys.stdout = original_stdout
