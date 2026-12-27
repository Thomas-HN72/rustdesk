#!/usr/bin/env python3
"""Branding-Patch fuer den RustDesk-Fork. Wird NUR im GitHub-Actions-Build
auf dem frischen Checkout angewendet, nie im Repo eingecheckt.
So bleibt master ein reiner Upstream-Sync und Updates zerfallen nicht.

Konfiguration ueber Umgebungsvariablen:
  APP_NAME      interner App-Name (nur A-Z, 0-9, - und _, sonst schlaegt die
              Windows-Installation fehl), Standard: Thomas-Heiss-IT-Solutions
  DISPLAY_NAME  Anzeigename in Versionsinfo, Standard: Thomas Heiß IT Solutions
  EXE_NAME      Dateiname ohne .exe, Standard: Thomas-Heiss-IT-Solutions
  SERVER_HOST   eigener ID-Server (hbbs), z. B. rustdesk.example.de (ohne Port)
  SERVER_KEY    Public Key des eigenen Servers (id_ed25519.pub)
  (Relay hbbr laeuft ueblicherweise auf demselben Host wie hbbs und wird
   vom Client automatisch von SERVER_HOST abgeleitet.)
Logo: liegt branding/logo.png (quadratisch, mind. 512x512) im Repo,
wird daraus res/icon.png, res/icon.ico und das Windows-App-Icon erzeugt.
Ohne logo.png bleibt das Upstream-Icon.
"""
import os, re, sys
from pathlib import Path

APP_NAME = os.environ.get("APP_NAME", "Thomas-Heiss-IT-Solutions")
DISPLAY_NAME = os.environ.get("DISPLAY_NAME", "Thomas Heiß IT Solutions")
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", APP_NAME):
    sys.exit(f"APP_NAME ungueltig fuer Windows-Installation: {APP_NAME!r} (nur Buchstaben, Zahlen, - und _)")
EXE_NAME = os.environ.get("EXE_NAME", "Thomas-Heiss-IT-Solutions")
SERVER_HOST = os.environ.get("SERVER_HOST", "").strip()
SERVER_KEY = os.environ.get("SERVER_KEY", "").strip()
ROOT = Path.cwd()
changed = []

def patch(rel, pattern, repl, required=True):
    p = ROOT / rel
    if not p.exists():
        print(f"WARNUNG: {rel} fehlt")
        if required: sys.exit(1)
        return
    text = p.read_text(encoding="utf-8", errors="ignore")
    new, n = re.subn(pattern, repl, text, count=1)
    if n == 0:
        print(f"WARNUNG: Muster in {rel} nicht gefunden: {pattern}")
        if required: sys.exit(1)
        return
    p.write_text(new, encoding="utf-8")
    changed.append(rel)

# 1) App-Name + eigener Server/Key: zentrale Stelle im hbb_common-Submodul
cfg = "libs/hbb_common/src/config.rs"
patch(cfg, r'RwLock::new\("RustDesk"\.to_owned\(\)\)',
      f'RwLock::new("{APP_NAME}".to_owned())')
if SERVER_HOST:
    patch(cfg, r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[.*?\];',
          f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{SERVER_HOST}"];')
if SERVER_KEY:
    patch(cfg, r'pub const RS_PUB_KEY: &str = ".*?";',
          f'pub const RS_PUB_KEY: &str = "{SERVER_KEY}";')

# 2) Windows: Exe-Name + Versionsinfo (Produktname/Firma/Beschreibung)
patch("flutter/windows/CMakeLists.txt", r'set\(BINARY_NAME "rustdesk"\)',
      f'set(BINARY_NAME "{EXE_NAME}")')
rc = "flutter/windows/runner/Runner.rc"
patch(rc, r'VALUE "CompanyName", ".*?"', f'VALUE "CompanyName", "{DISPLAY_NAME}"', required=False)
patch(rc, r'VALUE "FileDescription", ".*?"', f'VALUE "FileDescription", "{DISPLAY_NAME} Remote Desktop"', required=False)
patch(rc, r'VALUE "InternalName", ".*?"', f'VALUE "InternalName", "{EXE_NAME}"', required=False)
patch(rc, r'VALUE "OriginalFilename", ".*?"', f'VALUE "OriginalFilename", "{EXE_NAME}.exe"', required=False)
patch(rc, r'VALUE "ProductName", ".*?"', f'VALUE "ProductName", "{DISPLAY_NAME}"', required=False)

# 3) Logo -> Icons (nur wenn branding/logo.png vorhanden)
logo = ROOT / "branding" / "logo.png"
logo_b64 = ROOT / "branding" / "logo.png.b64"
if not logo.exists() and logo_b64.exists():
    import base64
    logo.write_bytes(base64.b64decode(logo_b64.read_text()))
if logo.exists():
    try:
        from PIL import Image
    except ImportError:
        print("Pillow fehlt, Logo wird uebersprungen"); Image = None
    if Image:
        img = Image.open(logo).convert("RGBA")
        img.resize((512, 512)).save(ROOT / "res/icon.png")
        img.save(ROOT / "res/icon.ico",
                 sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
        img.save(ROOT / "flutter/windows/runner/resources/app_icon.ico",
                 sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
        changed += ["res/icon.png", "res/icon.ico", "app_icon.ico"]
else:
    print("Kein branding/logo.png gefunden - Upstream-Icon bleibt.")

print("Branding angewendet:", APP_NAME, "| Server:", SERVER_HOST or "(Upstream)",
      "| geaendert:", ", ".join(changed))
