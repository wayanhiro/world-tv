#!/usr/bin/env bash
# HP-side Wi-Fi migration helper. No router changes or credential logging.
set -eu
[ "$#" -gt 0 ] || { echo 'Usage: wifi-migration.sh connect | check <isolated IPv4 subnet>'; exit 2; }
case "$1" in
connect)
  command -v nmcli >/dev/null
  nmcli -f SSID,SECURITY,SIGNAL device wifi list
  printf 'Enter the dedicated isolated Wi-Fi SSID (local only): '
  IFS= read -r ssid
  [ -n "$ssid" ] || exit 1
  nmcli --ask device wifi connect "$ssid"
  printf 'Connected. Keep LAN available until isolated Wi-Fi and firewall are verified.\n'
  ;;
check)
  [ "$#" -eq 2 ] || { echo 'Usage: wifi-migration.sh check <isolated IPv4 subnet>'; exit 2; }
  python3 - "$2" <<'PY'
import ipaddress,json,subprocess,sys
from pathlib import Path
subnet=ipaddress.IPv4Network(sys.argv[1])
try:
    r=json.loads(subprocess.check_output(["ip","-j","-4","route","get","1.1.1.1"],timeout=5))[0]
    dev=r["dev"]
    wifi=(Path("/sys/class/net")/dev/"wireless").exists() or subprocess.check_output(["nmcli","-g","GENERAL.TYPE","device","show",dev],text=True,timeout=5).strip()=="wifi"
    ok=wifi and ipaddress.IPv4Address(r["prefsrc"]) in subnet
    ipv6=subprocess.run(["ip","-6","route","get","2606:4700:4700::1111"],capture_output=True,timeout=5).returncode==0
    print("Wi-Fi default route in expected subnet:",ok)
    print("IPv6 route exists (requires separate isolation check):",ipv6)
    print("This does not prove router firewall isolation.")
    sys.exit(0 if ok else 1)
except (KeyError,ValueError,IndexError,OSError,subprocess.SubprocessError):
    print("Route not confirmed; reconnect existing LAN if needed."); sys.exit(1)
PY
  ;;
*) echo 'Usage: wifi-migration.sh connect | check <isolated IPv4 subnet>'; exit 2;;
esac
