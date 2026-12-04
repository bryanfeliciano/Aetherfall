"""Launch the demo on one explicitly selected private IPv4 interface."""
import argparse
import ipaddress
from pathlib import Path
import subprocess
import sys

PRIVATE_NETWORKS = tuple(map(ipaddress.ip_network, (
    '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '100.64.0.0/10', '127.0.0.0/8'
)))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', help='Private LAN or VPN IPv4 owned by this computer')
    parser.add_argument('--port', type=int, default=8080)
    args = parser.parse_args()
    address = args.host or input('Enter this computer\'s private LAN/VPN IPv4 address: ').strip()
    try:
        ip = ipaddress.ip_address(address)
        if ip.version != 4 or not any(ip in network for network in PRIVATE_NETWORKS):
            raise ValueError('Use a private IPv4 address assigned to this computer.')
        if not 1 <= args.port <= 65535:
            raise ValueError('Port must be between 1 and 65535.')
    except ValueError as error:
        parser.error(str(error))
    root = Path(__file__).resolve().parents[1]
    print(f'Private beta URL: http://{ip}:{args.port}', flush=True)
    print('Share this URL and the in-game party code with invited players. Press Ctrl+C to stop.', flush=True)
    try:
        return subprocess.call([sys.executable, str(root / 'server.py'), '--host', str(ip), '--port', str(args.port)], cwd=root)
    except KeyboardInterrupt:
        return 0

if __name__ == '__main__':
    raise SystemExit(main())
