import json
import re
import subprocess
from pathlib import Path


FRAME_GENERATION = "Generación de fotogramas"
MOD_MENUS = "Menús de mods"

PROJECTS = {
    "ZiZc3/VI-Patch": ("Parches y ajustes del juego", [
        ("vi-patch", "VI-Patch", r"vi-patch\.elf"),
    ]),
    "HSgod/ps5-fpsunlocker-gta6": ("FPS y rendimiento", [
        ("gtavi-unlockfps", "HSgod GTA VI FPS Unlocker", r"GTAVI[. _-]Unlock[ _-]?FPS[._ -]v?[0-9.]+\.elf"),
    ]),
    "Lilpez/LPZ-Framegen": (FRAME_GENERATION, [
        ("lpz-framegen", "LPZ Framegen", r"lpz_framegen\.elf"),
    ]),
    "gangouskhan/gk-lpz": (FRAME_GENERATION, [
        ("gk-lpz", "gk-lpz (PS5 base)", r"gk-lpz\.elf"),
    ]),
    "Swordpdf/ps5-mvfg": (FRAME_GENERATION, [
        ("ps5-mvfg-base", "ps5-mvfg (PS5 base)", r"baseps5\.elf"),
        ("ps5-mvfg-auto-base", "ps5-mvfg Auto (PS5 base)", r"auto-baseps5\.elf"),
        ("ps5-mvfg-pro", "ps5-mvfg (PS5 Pro)", r"mvfg120\.elf"),
        ("ps5-mvfg-auto-pro", "ps5-mvfg Auto (PS5 Pro)", r"auto-mvfg120\.elf"),
    ]),
    "Kuroosh/vice-mod-menu-ps5": (MOD_MENUS, [
        ("vice-mod-menu-free", "Vice Mod Menu Free", r"Vice_Mod_Menu\.elf"),
    ]),
    "firmanjml/gta6-web-menu": (MOD_MENUS, [
        ("gta6-web-menu", "GTA VI Web Menu", r"gta6-web-menu-v?[0-9.]+\.elf"),
    ]),
}


def latest_release(project):
    result = subprocess.run(
        ["gh", "api", "--method", "GET", f"repos/{project}/releases/latest"],
        check=True, capture_output=True, encoding="utf-8", timeout=30,
    )
    return json.loads(result.stdout)


def release_entry(project, category, spec, release):
    payload_id, name, filename_pattern = spec
    assets = [
        asset for asset in release["assets"]
        if re.fullmatch(filename_pattern, asset["name"], re.IGNORECASE)
    ]
    if len(assets) != 1:
        raise ValueError(f"{name}: se esperaba un único archivo ELF y se encontraron {len(assets)}")
    asset = assets[0]
    digest = asset.get("digest") or ""
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError(f"{name}: SHA-256 de GitHub ausente o incorrecto")
    return {
        "id": payload_id,
        "name": name,
        "filename": asset["name"],
        "url": asset["browser_download_url"],
        "version": release["tag_name"],
        "last_update": release["published_at"][:10],
        "category": category,
        "checksum": digest.removeprefix("sha256:"),
        "source": f"https://github.com/{project}/releases",
    }


def update_catalog(catalog_path, fetch_release=latest_release):
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    entries = {entry["id"]: entry for entry in catalog["payloads"]}
    updated = 0
    for project, (category, specs) in PROJECTS.items():
        try:
            release = fetch_release(project)
        except (subprocess.SubprocessError, ValueError) as error:
            print(f"::warning::{project}: {error}")
            continue
        for spec in specs:
            try:
                entry = release_entry(project, category, spec, release)
            except (KeyError, TypeError, ValueError) as error:
                print(f"::warning::{project}: {error}")
                continue
            entries[entry["id"]] = entry
            updated += 1

    if not updated:
        raise SystemExit("No se pudo verificar ninguna entrada del catálogo")
    catalog["payloads"] = list(entries.values())
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    update_catalog(Path("payloads.json"))
