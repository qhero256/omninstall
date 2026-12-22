#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Omninstall on real distributions, without virtual machines: each official image runs inside bubblewrap as a fake root.

    TMPDIR=/dev/shm/tmp-omninstall python3 tests/distros.py [fedora arch opensuse alpine void debian]

For every distro: download its official container image (every layer checked against its SHA-256), unpack it in TMPDIR,
install python3 with its own package manager, then let Omninstall detect the system, install jq with that manager,
find it in its uninstaller and remove it. One distro at a time; each one is deleted when it ends. Needs network and bwrap.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Omninstall/2.0.0 (tests)"}
DISTROS = {   # image, command that installs python3
    "fedora": ("docker.io/library/fedora:latest", "dnf -y -q install python3"),
    "arch": ("docker.io/library/archlinux:latest", "sed -i 's/^#\\?DisableSandbox/DisableSandbox/; s/^DownloadUser/#DownloadUser/' /etc/pacman.conf; "
                                                    "pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1; pacman -Sy --noconfirm python >/dev/null"),
    "opensuse": ("docker.io/opensuse/tumbleweed:latest", "zypper -n -q install python3 >/dev/null"),
    "alpine": ("docker.io/library/alpine:latest", "apk add -q python3"),
    "void": ("ghcr.io/void-linux/void-glibc-full:latest", "xbps-install -Syu -y xbps >/dev/null; xbps-install -Sy -y python3 >/dev/null"),
    "debian": ("docker.io/library/debian:stable-slim", "apt-get update -qq && apt-get install -y -qq python3 >/dev/null"),
}
ACCEPT = ", ".join(["application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json",
                    "application/vnd.oci.image.manifest.v1+json", "application/vnd.docker.distribution.manifest.v2+json"])

INSIDE = r"""
import shutil, sys, traceback
sys.excepthook = lambda *e: (traceback.print_exception(*e, file=sys.stdout), print("RESULTADO: MAL"))
sys.path[:0] = ["/omninstall/backend"]
import core, store, system, uninstaller
print("distro:", system.os_release().get("ID", "?"), system.os_release().get("VERSION_ID", ""), "· pm:", system.pm().name)
routes = [r for r in store.routes_for(["native:jq"], "jq") if not r.why]
print("vías:", [r.id for r in routes])
ok = core.Job(core.T("i", "i"), routes[0].build({}), terminal=False).execute()
print("instalado:", ok, shutil.which("jq"))
inv = uninstaller.inventory(fresh=True)
hit = next((x for x in inv["omninstall"] + inv["pc"] if x["id"].lower().endswith(".jq") or str(x["name"]).lower() == "jq"), None)
print("en el desinstalador:", hit and (hit["group"], hit["id"], hit["version"]))
if system.pm().name in uninstaller.RPM:   # what jq needs cannot go without it, and the window has to say so
    libs = core.out(["rpm", "-q", "--whatprovides", *[x for x in core.out(["rpm", "-q", "--requires", "jq"]).split() if x.startswith("libjq") or x.startswith("libonig")], "--qf", "%{NAME}\\n"]).split()
    libs = [x for x in libs if x != "jq"]   # Fedora puts libjq inside jq itself
    also = uninstaller.simulate(libs[:1])
    print("sin", libs[:1], "se irían:", also)
    ok = ok and bool(libs) and also[1] and "jq" in also[0] and "bash" not in also[0]
v = uninstaller.preview(hit["id"])
print("bloqueado:", v["blocked"], "· quita:", v["removes"])
name, steps = uninstaller.run(v["token"], [], False, True)
ok2 = core.Job(core.T("r", "r"), steps, terminal=False).execute()
print("desinstalado:", ok2, "· queda:", shutil.which("jq"))
print("RESULTADO:", "BIEN" if ok and ok2 and not shutil.which("jq") else "MAL")
"""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def get(url, headers=None, auth=None):
    """GET; a redirect to a CDN is followed without the registry's token (S3 refuses two kinds of credentials)."""
    h = {**UA, **(headers or {}), **({"Authorization": "Bearer " + auth} if auth else {})}
    opener = urllib.request.build_opener(NoRedirect)
    try:
        return opener.open(urllib.request.Request(url, headers=h), timeout=60)
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            return urllib.request.urlopen(urllib.request.Request(e.headers["Location"], headers=UA), timeout=60)
        raise


def pull(image, dest):
    host, rest = image.split("/", 1)
    name, tag = rest.rsplit(":", 1)
    api = "registry-1.docker.io" if host == "docker.io" else host
    token_url = (f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{name}:pull" if host == "docker.io"
                 else f"https://{host}/token?scope=repository:{name}:pull")
    token = json.load(get(token_url))["token"]
    m = json.load(get(f"https://{api}/v2/{name}/manifests/{tag}", {"Accept": ACCEPT}, token))
    if "manifests" in m:   # one image per architecture
        d = next(x["digest"] for x in m["manifests"] if x.get("platform", {}).get("architecture") == "amd64" and x["platform"].get("os") == "linux")
        m = json.load(get(f"https://{api}/v2/{name}/manifests/{d}", {"Accept": ACCEPT}, token))
    for layer in m["layers"]:
        blob = Path(tempfile.mkstemp(dir=os.environ.get("TMPDIR"))[1])
        h = hashlib.sha256()
        with get(f"https://{api}/v2/{name}/blobs/{layer['digest']}", auth=token) as r, open(blob, "wb") as f:
            for chunk in iter(lambda: r.read(1 << 20), b""):
                h.update(chunk)
                f.write(chunk)
        if "sha256:" + h.hexdigest() != layer["digest"]:
            raise SystemExit(f"capa alterada: {layer['digest']}")
        subprocess.run(["tar", "-xf", str(blob), "-C", str(dest), "--no-same-owner", "--exclude=dev/*"], check=False, stderr=subprocess.DEVNULL)
        blob.unlink()
        for d, _dirs, files in os.walk(dest):   # whiteouts of the next layers
            for n in files:
                if n.startswith(".wh."):
                    target = Path(d) / n[4:]
                    wipe(target) if target.is_dir() and not target.is_symlink() else target.unlink(missing_ok=True)
                    (Path(d) / n).unlink(missing_ok=True)


def wipe(path):
    """rmtree that also clears what the image left without write permission (e.g. read-only /usr dirs)."""
    subprocess.run(["chmod", "-R", "u+rwX", "--", str(path)], check=False, stderr=subprocess.DEVNULL)
    shutil.rmtree(path, ignore_errors=True)


def run(rootfs, script):
    bw = ["bwrap", "--unshare-user", "--uid", "0", "--gid", "0", "--cap-add", "ALL", "--bind", str(rootfs), "/", "--proc", "/proc",
          "--dev", "/dev", "--tmpfs", "/tmp", "--ro-bind", str(ROOT), "/omninstall", "--setenv", "HOME", "/root", "--setenv", "LANG", "C.UTF-8",
          "--setenv", "PATH", "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
          "--unsetenv", "DISPLAY", "--unsetenv", "WAYLAND_DISPLAY", "--setenv", "TMPDIR", "/tmp", "--die-with-parent", "--"]
    return subprocess.run([*bw, "/bin/sh", "-c", script], capture_output=True, text=True, timeout=1800)


def main(names):
    results = {}
    for n in names:
        image, py = DISTROS[n]
        rootfs = Path(tempfile.mkdtemp(prefix=f"distro-{n}-", dir=os.environ.get("TMPDIR")))
        try:
            print(f"== {n}: {image}", flush=True)
            pull(image, rootfs)
            resolv = rootfs / "etc/resolv.conf"
            if resolv.is_symlink() or resolv.exists():
                resolv.unlink()
            resolv.write_text(Path("/etc/resolv.conf").read_text())
            if (rootfs / "etc/apt/apt.conf.d").is_dir():   # a fake root cannot become the «_apt» user
                (rootfs / "etc/apt/apt.conf.d/99omninstall-test").write_text('APT::Sandbox::User "root";\n')
            p = run(rootfs, py)
            if p.returncode:
                print("   python3 no se instaló:", (p.stderr or p.stdout).strip()[-400:])
                results[n] = "MAL"
                continue
            p = run(rootfs, "python3 -I -c " + __import__("shlex").quote(INSIDE))
            print("   " + "\n   ".join((p.stdout.strip() or p.stderr.strip()[-800:]).splitlines()))
            results[n] = "BIEN" if "RESULTADO: BIEN" in p.stdout else "MAL"
        finally:
            wipe(rootfs)
            if rootfs.exists():
                print("   no se pudo borrar:", rootfs)
    print("\n" + " · ".join(f"{k}: {v}" for k, v in results.items()))
    return 0 if all(v == "BIEN" for v in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or list(DISTROS)))
