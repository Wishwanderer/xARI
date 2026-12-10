"""xari doctor: is each machine ready to appear as a panel on the Steam Frame?

Read-only. It opens TCP connections and makes plain HTTP GETs; it changes
nothing on any host.

    python -m xari.doctor local                 # this PC
    python -m xari.doctor scan 192.168.1.0/24   # find Sunshine-family hosts
    python -m xari.doctor check                 # every host in inventory/hosts.toml
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import ipaddress
import json
import platform
import socket
import subprocess
import sys
import tomllib
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

# Ports used by Sunshine and its forks (Apollo, Vibepollo).
SUNSHINE_HTTP = 47989   # unpaired serverinfo
SUNSHINE_HTTPS = 47984  # paired control
SUNSHINE_WEBUI = 47990  # admin web UI
SUNSHINE_RTSP = 48010

# moonlight-common-c SCM_* codec flags in ServerCodecModeSupport.
CODEC_FLAGS = {
    0x00001: "H.264",
    0x00100: "HEVC",
    0x00200: "HEVC 10-bit",
    0x10000: "AV1",
    0x20000: "AV1 10-bit",
}

DEFAULT_INVENTORY = Path(__file__).resolve().parent.parent / "inventory" / "hosts.toml"


def port_open(host: str, port: int, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def decode_codecs(mask: int) -> list[str]:
    return [name for bit, name in CODEC_FLAGS.items() if mask & bit]


@dataclass
class StreamerInfo:
    reachable: bool = False
    hostname: str | None = None
    version: str | None = None
    state: str | None = None
    codecs: list[str] = field(default_factory=list)
    webui: bool = False
    error: str | None = None


def parse_serverinfo(xml_text: str) -> StreamerInfo:
    root = ET.fromstring(xml_text)
    get = lambda tag: (root.findtext(tag) or "").strip() or None  # noqa: E731
    mask = get("ServerCodecModeSupport")
    state = get("state")
    return StreamerInfo(
        reachable=True,
        hostname=get("hostname"),
        version=get("appversion"),
        state=state.replace("SUNSHINE_SERVER_", "").lower() if state else None,
        codecs=decode_codecs(int(mask)) if mask and mask.isdigit() else [],
    )


def probe_streamer(host: str, timeout: float = 2.0) -> StreamerInfo:
    if not port_open(host, SUNSHINE_HTTP):
        return StreamerInfo(error=f"port {SUNSHINE_HTTP} closed")
    url = f"http://{host}:{SUNSHINE_HTTP}/serverinfo?uniqueid=0123456789ABCDEF"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            info = parse_serverinfo(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001 - report any failure, keep going
        info = StreamerInfo(reachable=True, error=f"serverinfo: {e}")
    info.webui = port_open(host, SUNSHINE_WEBUI)
    return info


@dataclass
class HostResult:
    name: str
    address: str
    expects: str
    ok: bool
    detail: str
    streamer: StreamerInfo | None = None


def check_host(h: dict) -> HostResult:
    name, addr = h["name"], h["address"]
    streamer = h.get("streamer", "none")
    if streamer in ("vibepollo", "sunshine", "apollo"):
        s = probe_streamer(addr)
        if s.hostname:
            detail = f"{s.hostname} {s.version or '?'} [{s.state}] {', '.join(s.codecs) or 'no codecs reported'}"
            if not s.webui:
                detail += "; web UI closed"
            return HostResult(name, addr, streamer, True, detail, s)
        return HostResult(name, addr, streamer, False, s.error or "no answer", s)
    if h.get("ssh"):
        up = port_open(addr, 22)
        return HostResult(name, addr, "ssh", up, "ssh open" if up else "ssh closed (Developer Mode on?)")
    if h.get("web"):
        port = 443 if h["web"].startswith("https") else 80
        up = port_open(addr, port)
        return HostResult(name, addr, "web", up, f"web {port} {'open' if up else 'closed'}")
    return HostResult(name, addr, "none", True, "nothing to check")


def load_inventory(path: Path) -> list[dict]:
    with path.open("rb") as f:
        return tomllib.load(f).get("host", [])


def scan(cidr: str, workers: int = 128) -> list[tuple[str, StreamerInfo]]:
    net = ipaddress.ip_network(cidr, strict=False)
    if net.num_addresses > 4096:
        raise SystemExit("refusing to scan more than 4096 addresses")
    hosts = [str(ip) for ip in net.hosts()]
    found = []
    with cf.ThreadPoolExecutor(workers) as ex:
        for ip, up in zip(hosts, ex.map(lambda ip: port_open(ip, SUNSHINE_HTTP, 0.4), hosts)):
            if up:
                found.append(ip)
    return [(ip, probe_streamer(ip)) for ip in found]


def _powershell_json(cmd: str):
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command", f"{cmd} | ConvertTo-Json -Compress"],
        capture_output=True, text=True, timeout=30,
    ).stdout.strip()
    if not out:
        return []
    data = json.loads(out)
    return data if isinstance(data, list) else [data]


def local_report() -> dict:
    rep: dict = {"os": platform.platform(), "hostname": socket.gethostname()}
    if sys.platform == "win32":
        rep["gpus"] = [
            {"name": g.get("Name"), "driver": g.get("DriverVersion")}
            for g in _powershell_json("Get-CimInstance Win32_VideoController | Select Name,DriverVersion")
        ]
        rep["monitors"] = len(_powershell_json(
            "Get-CimInstance -Namespace root\\wmi WmiMonitorBasicDisplayParams -EA SilentlyContinue | Select Active"))
        rep["streamer_services"] = [
            {"name": s.get("Name"), "status": s.get("Status")}
            for s in _powershell_json(
                "Get-Service -EA SilentlyContinue | ? { $_.Name -match 'sunshine|apollo|vibepollo' } "
                "| Select Name,@{n='Status';e={$_.Status.ToString()}}")
        ]
    rep["local_streamer"] = asdict(probe_streamer("127.0.0.1"))
    notes = []
    gpus = " ".join(g["name"] or "" for g in rep.get("gpus", []))
    if any(k in gpus for k in ("Radeon", "AMD")):
        notes.append("AMD GPU: Sunshine-family hosts encode with AMF (H.264/HEVC; AV1 needs RDNA3+).")
    if not rep["local_streamer"]["reachable"]:
        notes.append("No Sunshine-family host is running here yet.")
    rep["notes"] = notes
    return rep


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="xari doctor", description=__doc__.splitlines()[0])
    p.add_argument("--json", action="store_true", help="machine-readable output")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("local", help="report on this machine")
    s = sub.add_parser("scan", help="find Sunshine-family hosts on a subnet")
    s.add_argument("cidr")
    c = sub.add_parser("check", help="check every host in the inventory")
    c.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    a = p.parse_args(argv)

    if a.cmd == "local":
        rep = local_report()
        if a.json:
            print(json.dumps(rep, indent=2))
        else:
            print(f"{rep['hostname']}  {rep['os']}")
            for g in rep.get("gpus", []):
                print(f"  GPU      {g['name']}  (driver {g['driver']})")
            if "monitors" in rep:
                print(f"  monitors {rep['monitors']} connected")
            for s in rep.get("streamer_services", []):
                print(f"  service  {s['name']}: {s['status']}")
            ls = rep["local_streamer"]
            print(f"  streamer {'up: ' + str(ls['hostname']) + ' ' + str(ls['version']) if ls['hostname'] else 'not running'}")
            for n in rep["notes"]:
                print(f"  note     {n}")
        return 0

    if a.cmd == "scan":
        res = scan(a.cidr)
        if a.json:
            print(json.dumps([{"ip": ip, **asdict(s)} for ip, s in res], indent=2))
        else:
            if not res:
                print(f"no Sunshine-family hosts on {a.cidr}")
            for ip, s in res:
                print(f"{ip:15}  {s.hostname or '?':20} {s.version or '?':12} {', '.join(s.codecs)}")
        return 0

    if not a.inventory.exists():
        print(f"{a.inventory} not found: copy inventory/hosts.example.toml to it and fill in addresses",
              file=sys.stderr)
        return 2
    hosts = load_inventory(a.inventory)
    with cf.ThreadPoolExecutor(16) as ex:
        results = list(ex.map(check_host, hosts))
    if a.json:
        print(json.dumps([asdict(r) for r in results], indent=2))
    else:
        for r in results:
            print(f"{'OK ' if r.ok else '-- '} {r.name:10} {r.address:16} {r.expects:10} {r.detail}")
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
