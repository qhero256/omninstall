# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""DirectX for the games of Windows. DXVK (Direct3D 8 to 11) and vkd3d-proton (12) draw with Vulkan, much faster than Wine's own over OpenGL,
but each version asks more of the graphics card than the one before, and with one the card cannot run the game does not even open."""
import re
import shlex
import shutil
from pathlib import Path

import formats as F
from core import DOWNLOADS, WORK, OmninstallError, T, download, out
from system import graphics

# Version, SHA-256, and what it asks for: the Vulkan of the card, its extensions (dxvk_device_info.cpp and dxvk_extensions.h of each one) and the Wine. The newest first
DXVK = (("3.2.1", "18798917339c189a6b310f7f72a52fb85bbffc3b2c947b7934b5d271e522405c", (1, 3),
         {"VK_EXT_depth_clip_enable", "VK_EXT_robustness2", "VK_KHR_load_store_op_none", "VK_KHR_maintenance5", "VK_KHR_maintenance6"}, (10, 1)),
        ("2.6.2", "17761876556afd55736cb895d184f5a1c55d43350f1b1e3b129f8d28706d7992", (1, 3), {"VK_EXT_robustness2"}, (7, 1)),
        ("1.10.3", "8d1a3c912761b450c879f98478ae64f6f6639e40ce6848170a0f6b8596fd53c6", (1, 1), {"VK_KHR_image_format_list"}, (5, 14)))
VKD3D = ("3.2", "48c7bec7ce0846d045d97998a66a9d1a34bc7643ef6dae75a3cb81e810d08d9b")   # it asks for the same as the newest DXVK, whose dxgi.dll it uses
D3D, D3D12 = ("d3d8", "d3d9", "d3d10core", "d3d11", "dxgi"), ("d3d12", "d3d12core")
# In the box, as everything that writes in a Windows of Wine: a link left there cannot lead out of it
PUT = """set -e; w="$1/drive_c/windows"
if [ -d "$w/syswow64" ]; then cp --remove-destination "$2"/64/*.dll "$w/system32/"; cp --remove-destination "$2"/32/*.dll "$w/syswow64/"
else cp --remove-destination "$2"/32/*.dll "$w/system32/"; fi"""


def wine_version(wine):
    m = re.search(r"(\d+)\.(\d+)", out([wine, "--version"], 10)) if wine else None
    return (int(m[1]), int(m[2])) if m else (0, 0)


def fits(card, wine=(99, 0)):
    """The newest DXVK that this card and this Wine can run, or None."""
    return next((x for x in DXVK if card and card["vulkan"] >= x[2] and x[3] <= card["has"] and wine >= x[4]), None)


def can_12():
    return fits(graphics()) is DXVK[0]


def tell(card, best):
    """What was chosen and why, for the person."""
    if not card:
        return T("No se encuentra una gráfica con Vulkan: se queda el DirectX de Wine, que va con los juegos antiguos y con los modernos será lento.",
                 "No graphics card with Vulkan was found: Wine's own DirectX stays, which works with old games and will be slow with modern ones.")
    v = ".".join(map(str, card["vulkan"]))
    if not best:
        return T(f"La gráfica {card['name']} llega a Vulkan {v}, y no basta: se queda el DirectX de Wine, que va con los juegos antiguos.",
                 f"The {card['name']} graphics card reaches Vulkan {v}, which is not enough: Wine's own DirectX stays, which works with old games.")
    if best is DXVK[0]:
        return T(f"La gráfica {card['name']} (Vulkan {v}) puede con lo más nuevo: DXVK {best[0]}.", f"The {card['name']} graphics card (Vulkan {v}) can run the newest: DXVK {best[0]}.")
    return T(f"Para la gráfica {card['name']} (Vulkan {v}) se usa DXVK {best[0]}, la versión que le sirve. Si en «Drivers» hay uno más nuevo, instálalo y repite esto.",
             f"For the {card['name']} graphics card (Vulkan {v}) DXVK {best[0]} is used, the version that suits it. If «Drivers» has a newer one, install it and do this again.")


def unpack(ctx, url, digest, to, names):
    """Of a package, the DLLs `names`, in to/64 and to/32."""
    f, tmp = download(ctx, url, DOWNLOADS / url.rsplit("/", 1)[1], digest), to / "tmp"
    with open(f, "rb") as h:
        F.extract_tar(F.open_stream(h), tmp, ctx)
    for bits, folder in (("64", ("x64",)), ("32", ("x32", "x86"))):
        (to / bits).mkdir(exist_ok=True)
        for dll in tmp.glob("*/*/*.dll"):
            if dll.parent.name in folder and dll.stem in names:
                shutil.move(str(dll), str(to / bits / dll.name))
    shutil.rmtree(tmp)
    f.unlink()


def left(prefix, dll):
    """Is there a DLL that is not Wine's own? From another version, chosen for another card."""
    f = Path(prefix) / f"drive_c/windows/system32/{dll}.dll"
    if not f.is_file():
        return False
    with open(f, "rb") as h:
        return b"Wine builtin DLL" not in h.read(128)


def install(ctx, wine, prefix, twelve=False):
    from windows import env_for, settle, wine_run
    card = graphics()
    best = fits(card, wine_version(wine))
    if twelve and best is not DXVK[0]:
        raise OmninstallError("DirectX 12 pide una gráfica con Vulkan 1.3 y un driver al día, y el motor de Windows más nuevo.", "DirectX 12 needs a graphics card with Vulkan 1.3 and an up to date driver, and the newest Windows engine.")
    said = tell(card, best)
    ctx.progress(None, said)
    d = WORK / "directx"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    if best:
        unpack(ctx, f"https://github.com/doitsujin/dxvk/releases/download/v{best[0]}/dxvk-{best[0]}.tar.gz", best[1], d, D3D)
    if twelve:
        unpack(ctx, f"https://github.com/HansKristian-Work/vkd3d-proton/releases/download/v{VKD3D[0]}/vkd3d-proton-{VKD3D[0]}.tar.zst", VKD3D[1], d, D3D12)
    new = {x.stem for x in d.glob("64/*.dll")}
    if best and not {"d3d9", "d3d11", "dxgi", *(D3D12 if twelve else ())} <= new & {x.stem for x in d.glob("32/*.dll")}:
        raise OmninstallError("El paquete de DirectX está incompleto.", "The DirectX package is incomplete.")
    env = env_for(prefix, wine)
    if new:
        wine_run(ctx, prefix, ["sh", "-c", PUT, "sh", str(prefix), str(d)], env, [d])
    keep = D3D12 if best is DXVK[0] and not twelve else ()   # DirectX 12, added before: it goes on working with the newest one
    reg = ["REGEDIT4", "", r"[HKEY_CURRENT_USER\Software\Wine\DllOverrides]"]
    reg += [f'"*{x}"=' + ('"native"' if x in new else '"builtin"' if left(prefix, x) else "-") for x in D3D + D3D12 if x not in keep]
    f = d / "directx.reg"
    f.write_text("\r\n".join([*reg, ""]), "ascii")
    wine_run(ctx, prefix, [wine, "regedit", "/S", str(f)], env, [f])
    settle(ctx, prefix, wine)
    ctx.notes.append(said)
