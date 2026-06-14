from getServerAddress import get_external_ip
from probros import get_local_ip


if __name__ == "__main__":
    print(f"External IP: {get_external_ip()}")
    print(f"Local IP:    {get_local_ip()}")
