#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Files of Windows opened for real, in Wine and in a whole Windows. GitHub Actions runs it (windows.yml): it uses the home folder it finds.

    windows_real.py make DIR     the files: a ready program, installers (.exe, .msi), discs and a .zip, all made here
    windows_real.py wine DIR     each one with «omninstall install»: what needs no installation opens by itself; the rest is installed, opened and removed
    windows_real.py apps DIR     programs of other people: WinRAR and 7-Zip install by themselves, are called by their name, and WinRAR opens a .rar with the right button
    windows_real.py orders DIR   what the real Windows receives (DIR/share and DIR/oem), for windows_inside.ps1
    windows_real.py vm DIR       a whole Windows in this PC: it has to open the files by itself (about an hour)

Every program made here writes «ran-<its name>.txt» where it is told to and then shows a window, like any other.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
PROGRAM = r"""
#include <windows.h>
#include <shlobj.h>
#include <stdio.h>
#include <string.h>
int WINAPI WinMain(HINSTANCE a, HINSTANCE b, LPSTR c, int d) {
    char me[MAX_PATH], to[2 * MAX_PATH];
    const char *dirs[] = {"\\\\host.lan\\Data", "C:"};
    GetModuleFileNameA(0, me, MAX_PATH);
    for (int i = 0; i < 2; i++) {
        snprintf(to, sizeof to, "%s\\ran-%s.txt", dirs[i], strrchr(me, '\\') + 1);
        FILE *f = fopen(to, "w");
        if (f) { fprintf(f, "%s\n%s\n", me, c); fclose(f); break; }
    }
    for (int i = 0; i < 4; i++) {
        const int where[] = {CSIDL_PERSONAL, CSIDL_MYPICTURES, CSIDL_DESKTOPDIRECTORY, CSIDL_PROFILE};
        char in[MAX_PATH];
        if (SHGetFolderPathA(0, where[i], 0, 0, in)) continue;
        if (i == 3) { strcat(in, "\\Saved Games"); CreateDirectoryA(in, 0); }
        snprintf(to, sizeof to, "%s\\omn-saved.txt", in);
        FILE *f = fopen(to, "w");
        if (f) { fprintf(f, "%s", me); fclose(f); }
    }
    MessageBoxA(0, me, "Omninstall test", 0);
    return 0;
}
"""
NSIS = r"""
Name "%(name)s"
OutFile "%(out)s"
InstallDir "$PROGRAMFILES\%(name)s"
RequestExecutionLevel user
Page instfiles
Function .onInit
  FileOpen $0 "\\host.lan\Data\ran-%(name)s-setup.txt" w
  FileClose $0
FunctionEnd
Section
  SetOutPath $INSTDIR
  File "%(exe)s"
  CreateShortcut "$SMPROGRAMS\%(name)s.lnk" "$INSTDIR\%(exe)s" '--profile "My Work"'
  WriteRegStr HKCU "Software\Classes\.omnt" "" "OmnText"
  WriteRegStr HKCU "Software\Classes\OmnText\shell\open\command" "" '"$INSTDIR\%(exe)s" "%%1"'
  WriteUninstaller "$INSTDIR\uninstall.exe"
SectionEnd
Section Uninstall
  RMDir /r $INSTDIR
SectionEnd
"""
FAILS = r"""
Name "Never"
OutFile "never-setup.exe"
RequestExecutionLevel user
Page instfiles
Section
  SetErrorLevel 3
  Quit
SectionEnd
"""
MSI = """<?xml version="1.0"?>
<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi">
  <Product Id="*" Name="Omn Msi" Language="1033" Version="1.2.3" Manufacturer="Omninstall tests" UpgradeCode="5f3b0c9e-8d0a-4d9c-9c56-2b6d1b2f7a11">
    <Package InstallerVersion="200" Compressed="yes" InstallScope="perUser"/>
    <Media Id="1" Cabinet="a.cab" EmbedCab="yes"/>
    <Directory Id="TARGETDIR" Name="SourceDir">
      <Directory Id="LocalAppDataFolder"><Directory Id="INSTALLDIR" Name="OmnMsi">
        <Component Id="Main" Guid="7f0b8f0e-4b0e-4b37-9f8c-1f2a3b4c5d6e"><File Id="prog" Source="msiprog.exe" KeyPath="yes"/></Component>
      </Directory></Directory>
      <Directory Id="ProgramMenuFolder">
        <Component Id="Menu" Guid="8a1c9f1f-5c1f-4c48-8a9d-2a3b4c5d6e7f">
          <Shortcut Id="s" Name="Omn Msi" Target="[INSTALLDIR]msiprog.exe" WorkingDirectory="INSTALLDIR"/>
          <RegistryValue Root="HKCU" Key="Software\\OmnMsi" Name="here" Type="integer" Value="1" KeyPath="yes"/>
        </Component>
      </Directory>
    </Directory>
    <Feature Id="All" Level="1"><ComponentRef Id="Main"/><ComponentRef Id="Menu"/></Feature>
  </Product>
</Wix>
"""


def sh(*cmd, cwd=None):
    print("$", *cmd, flush=True)
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True, stdout=subprocess.DEVNULL)


def make(d):
    d.mkdir(parents=True, exist_ok=True)
    (d / "p.c").write_text(PROGRAM)
    sh("x86_64-w64-mingw32-gcc", "-O2", "-s", "-mwindows", "-o", "ready.exe", "p.c", cwd=d)
    for n in ("nsisprog.exe", "discsetup.exe", "msiprog.exe", "zipped.exe"):
        shutil.copy(d / "ready.exe", d / n)
    for name, out, exe in (("Omn Nsis", "omn-1.0-win64.exe", "nsisprog.exe"), ("Omn Disc", "Setup.exe", "discsetup.exe")):
        (d / "s.nsi").write_text(NSIS % {"name": name, "out": out, "exe": exe})
        sh("makensis", "-V2", "s.nsi", cwd=d)
    (d / "s.nsi").write_text(FAILS)
    sh("makensis", "-V2", "s.nsi", cwd=d)
    (d / "m.wxs").write_text(MSI)
    sh("wixl", "-o", "omn.msi", "m.wxs", cwd=d)
    for disc, inside in (("ready.iso", {"Program/ondisc.exe": "ready.exe", "Program/data/readme.txt": "p.c"}), ("installer.iso", {"Setup.exe": "Setup.exe", "autorun.inf": None})):
        tree = d / "tree"
        for to, what in inside.items():
            (tree / to).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(d / what, tree / to) if what else (tree / to).write_text("[autorun]\r\nopen=Setup.exe\r\n")
        sh("genisoimage", "-quiet", "-J", "-R", "-V", disc[:-4].upper(), "-o", d / disc, tree)
        shutil.rmtree(tree)
    (d / "tree/Tool").mkdir(parents=True)
    shutil.move(d / "zipped.exe", d / "tree/Tool/zipped.exe")
    sh("7z", "a", "-tzip", d / "tool.zip", "Tool", cwd=d / "tree")
    shutil.rmtree(d / "tree")


def omninstall(*args, ok=True, limit=240):
    print("\n$ omninstall", *args, flush=True)
    p = subprocess.Popen(["timeout", str(limit), sys.executable, "-B", str(ROOT / "bin/omninstall"), *map(str, args)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    said = ""
    for line in p.stdout:
        said += line
        print(time.strftime("%H:%M:%S ") + line, end="", flush=True)
    code = p.wait()
    if code == 124:
        print(f"it was still going after {limit} s")
    if ok is not None:
        assert (code == 0) == ok, f"it ended with {code}"
    return said


def wait(what, seconds, every=1.0):
    end = time.time() + seconds
    while time.time() < end:
        x = what()
        if x:
            return x
        time.sleep(every)
    return None


def like_the_system(ran, e, jail):
    """Its shortcut keeps its arguments, and a document of its own opens with it, from any folder, as with any program of the system."""
    bad, apps = [], Path.home() / ".local/share/applications"
    if '--profile "My Work"' not in (ran.read_text() if ran.exists() else ""):
        bad.append("its shortcut lost its arguments")
    entry = next((p for p in apps.glob("omninstall-*.desktop") if "application/x-omninstall-omnt" in p.read_text()), None)
    if not entry:
        return [*bad, "it is not in «Open with» for its own files"]
    print(entry.read_text())
    letter = Path.home() / "my work/a letter.omnt"
    letter.parent.mkdir(exist_ok=True)
    letter.write_text("hello")
    ran.unlink(missing_ok=True)
    subprocess.run(["gio", "launch", str(entry), str(letter)], check=False)
    if wait(ran.exists, 60) and "a letter.omnt" in ran.read_text() and "Z:\\" in ran.read_text():
        print("✓ its document →", ran.read_text().strip())
    else:
        bad.append(f"its document did not open: {ran.read_text() if ran.exists() else 'nothing ran'}")
    jail.stop(e["prefix"], e["wine"])
    return bad


YOURS = {"DESKTOP": "Escritorio", "DOCUMENTS": "Documentos", "PICTURES": "Imágenes"}


def in_spanish():
    """The folders of a person whose system is not in English."""
    conf = Path.home() / ".config/user-dirs.dirs"
    conf.parent.mkdir(exist_ok=True)
    conf.write_text("".join(f'XDG_{k}_DIR="$HOME/{v}"\n' for k, v in YOURS.items()))
    for v in YOURS.values():
        (Path.home() / v).mkdir(exist_ok=True)


def saved(mark):
    """What the program saved, in the folders of the person and not inside its Windows. [what is missing or belongs to another program]"""
    files = [Path.home() / v / "omn-saved.txt" for v in YOURS.values()]
    return [str(f) for f in files if not f.is_file() or mark not in f.read_text()]


def in_wine(d):
    import core
    import jail
    bad, trash = [], Path.home() / ".local/share/Trash/files"
    in_spanish()
    for file, mark, run in (("ready.exe", "ready.exe", True), ("ready.iso", "ondisc.exe", True), ("tool.zip", "zipped.exe", True),
                            ("omn-1.0-win64.exe", "nsisprog.exe", False), ("installer.iso", "discsetup.exe", False), ("omn.msi", "msiprog.exe", False)):
        said = omninstall("install", d / file, ok=None)
        new = [e for e in core.Registry.all().values() if e.get("prefix")]
        if len(new) != 1:
            bad.append(f"{file}: {len(new)} apps in the registry")
            continue
        app_id, e = next((k, v) for k, v in core.Registry.all().items() if v.get("prefix"))
        ran = Path(e["prefix"]) / "drive_c" / f"ran-{mark}.txt"
        if run and "is opening" not in said:
            bad.append(f"{file}: it does not say that it opens")
        if not run:
            if wait(ran.exists, 5):
                bad.append(f"{file}: it opened without asking")
            core.launch(e["launch"], e.get("env"))
        if wait(ran.exists, 60):
            print("✓", file, "→", ran.read_text().strip())
        else:
            bad.append(f"{file}: its program did not run")
        wait(lambda: not saved(mark), 10)
        if saved(mark):
            bad.append(f"{file}: what it saved is not in {saved(mark)}")
        jail.stop(e["prefix"], e["wine"])   # as closing its window
        if file == "omn-1.0-win64.exe":
            bad += like_the_system(ran, e, jail)
        omninstall("remove", app_id, "--yes")
        if os.path.exists(e["prefix"]) or [p for p in e["paths"] if os.path.exists(p)]:
            bad.append(f"{file}: something stays after removing it")
        if saved(mark):
            bad.append(f"{file}: removing it took what the person had saved: {saved(mark)}")
        if not [f for f in trash.glob("Saved Games*/omn-saved.txt") if mark in f.read_text()]:
            bad.append(f"{file}: its saved games are not in the Trash")
        for f in [Path.home() / v / "omn-saved.txt" for v in YOURS.values()]:
            f.unlink(missing_ok=True)
    said = omninstall("install", d / "never-setup.exe", ok=False)
    if "real Windows" not in said:
        bad.append("never-setup.exe: it failed and offered no other way")
    if core.Registry.all():
        bad.append(f"left in the registry: {list(core.Registry.all())}")
    return bad


APPS = {"https://www.rarlab.com/rar/winrar-x64-730.exe": ("WinRAR", "WinRAR.exe", "rar", b"Rar!\x1a\x07\x01\0"), "https://github.com/ip7z/7zip/releases/download/26.06/7z2606-x64.exe": ("7-Zip", "7zFM.exe", "", b"")}   # 7-Zip opens no file by itself until you ask it to, on Windows either


def others(d):
    import core
    import jail
    bad = []
    in_spanish()
    for link, (name, exe, ext, magic) in APPS.items():
        omninstall("install", link, "--yes", ok=None, limit=600)
        app_id, e = next(((k, v) for k, v in core.Registry.all().items() if v.get("prefix")), (None, None))
        if not e:
            bad.append(f"{link}: it is not installed")
            continue
        print(app_id, json.dumps(e, indent=1))
        if e["name"] != name:
            bad.append(f"{name}: it is called «{e['name']}»")
        if not str(e["launch"]).lower().count(exe.lower()):
            bad.append(f"{name}: its icon opens {e['launch']}")
        for f in e["paths"]:
            if f.endswith(".desktop"):
                print("---", f, Path(f).read_text(), sep="\n")
        if not ext:
            omninstall("remove", app_id, "--yes")
            continue
        reg = (Path(e["prefix"]) / "system.reg").read_text("utf-8", "replace")
        print("\n".join(re.findall(r"(?mi)^\[Software\\\\Classes\\\\(?:\.%s|%s[^\]]*open\\\\command)\][^\[]*" % (ext, re.escape(name)), reg)))
        file = Path.home() / f"my file.{ext}"
        file.write_bytes(magic + b"\0" * 100)
        kind = subprocess.run(["gio", "info", "-a", "standard::content-type", str(file)], stdout=subprocess.PIPE, universal_newlines=True, check=False).stdout.split()[-1]
        said = subprocess.run(["gio", "mime", kind], stdout=subprocess.PIPE, universal_newlines=True, check=False).stdout
        print(kind, said)
        entry = next((p for p in e["paths"] if p.endswith(".desktop") and os.path.basename(p) in said), None)
        if entry:
            subprocess.run(["gio", "launch", entry, str(file)], check=False)
            if not wait(lambda: re.search(re.escape(exe) + r".*my file\." + ext, subprocess.run(["ps", "-eo", "args"], stdout=subprocess.PIPE, universal_newlines=True, check=False).stdout, re.I), 60):
                bad.append(f"{name}: a .{ext} does not open with it")
            time.sleep(8)
            subprocess.run(["import", "-window", "root", str(d / f"screen-{ext}.png")], check=False)
        else:
            bad.append(f"{name}: it is not in «Open with» for a .{ext} ({kind})")
        jail.stop(e["prefix"], e["wine"])
        omninstall("remove", app_id, "--yes")
        if os.path.exists(e["prefix"]) or [p for p in e["paths"] if os.path.exists(p)]:
            bad.append(f"{name}: something stays after removing it")
    return bad


SENT = {"ready.exe": "ran-ready.exe.txt", "ready.iso": "ran-ondisc.exe.txt", "tool.zip": "ran-zipped.exe.txt", "installer.iso": "ran-Omn Disc-setup.txt", "omn-1.0-win64.exe": "ran-Omn Nsis-setup.txt"}


def orders(d):
    import inspector
    import windows
    share, oem = d / "share", d / "oem"
    share.mkdir()
    oem.mkdir()
    for n, text in windows.OEM.items():
        (oem / n).write_bytes(text.replace("\n", "\r\n").encode("ascii"))
    for file in SENT:
        card = inspector.inspect(d / file)
        shutil.copy2(d / file, share / windows.win_name(card["file"]))
        windows.order(card, share)
    (d / "expected.json").write_text(json.dumps(list(SENT.values())))
    for f in sorted((share / ".omninstall").iterdir()):
        print(f.name, f.read_text())
    return []


def in_a_windows(d):
    import core
    import windows
    share, bad = None, []

    def look(n):
        """What its screen shows, for whoever reads this later."""
        ps = subprocess.run([windows.oci(), "exec", windows.VM_NAME, "sh", "-c", "ps -ef | grep [q]emu-system | head -1"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, check=False).stdout
        m = re.search(r"-monitor (?:chardev:|telnet:|unix:)?([^\s,]+)", ps)
        if m:
            to = ["-U", m[1]] if m[1].startswith("/") else m[1].split(":")
            subprocess.run([windows.oci(), "exec", windows.VM_NAME, "sh", "-c", 'echo "screendump /shared/screen.ppm" | nc -w 2 "$@" > /dev/null', "sh", *to], check=False, timeout=30)
        subprocess.run(["sh", "-c", f'cp "$1/screen.ppm" "$2/screen-{n:03d}.ppm"', "sh", str(share), str(d)], check=False, stderr=subprocess.DEVNULL)

    first = True
    for file, mark in SENT.items():
        said = omninstall("install", d / file, "--route=vm")
        if ("is installing itself" in said) != first or "will open there by itself" not in said:
            bad.append(f"{file}: it does not say what is going on")
        share = next((Path(v["share"]) for v in core.Registry.all().values() if v.get("kind") == "vm"), None)   # the app says where: a folder written here by hand was another one
        if not share or not (share / file).is_file():
            return [f"{file}: it is not in the shared folder ({share})"]
        print("share:", share, sorted(p.name for p in share.glob("**/*")), flush=True)
        t0, n = time.time(), 0
        while not (share / mark).exists() and time.time() - t0 < (5400 if first else 120):
            time.sleep(10)
            n += 1
            if n % 30 == 0 or not first and n % 3 == 0:
                look(int(time.time() - t0) // 60 + 100 * list(SENT).index(file))
                subprocess.run([windows.oci(), "logs", "--tail", "4", windows.VM_NAME], check=False)
        look(900 + list(SENT).index(file))
        if first and "directory leases" not in subprocess.run([windows.oci(), "exec", windows.VM_NAME, "ps", "-ef"], stdout=subprocess.PIPE, universal_newlines=True, check=False).stdout:
            bad.append("its Samba lets Windows keep the list of the shared folder")
        if (share / mark).exists():
            print("✓", file, f"opened by itself after {(time.time() - t0) / 60:.1f} min", flush=True)
        else:
            bad.append(f"{file}: it did not open")
            if first:
                break
        first = False
    app = next(k for k, v in core.Registry.all().items() if v.get("kind") == "vm")
    omninstall("remove", app, "--yes")
    if windows.vm_state():
        bad.append("the container is still there")
    return bad


if __name__ == "__main__":
    if not os.environ.get("CI"):
        sys.exit("It installs and removes programs for real: only where nobody keeps anything (GitHub Actions).")
    wrong = {"make": make, "wine": in_wine, "apps": others, "orders": orders, "vm": in_a_windows}[sys.argv[1]](Path(sys.argv[2]).resolve())
    sys.exit("\n".join(["", *("✗ " + b for b in wrong)]) if wrong else 0)
