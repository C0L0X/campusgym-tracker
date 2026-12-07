#!/usr/bin/env python3
import csv, datetime as dt, io, pathlib, sys, requests

URL = "https://www1.unisport.etc.tu-bs.de/cgi/studio.cgi?size=30"
DIR = pathlib.Path(__file__).resolve().parent
(DIR / "img").mkdir(parents=True, exist_ok=True)

now = dt.datetime.now().astimezone()
r = requests.get(URL, timeout=20, headers={"Cache-Control": "no-cache"})
r.raise_for_status()
ext = "gif" if r.content[:3] == b"GIF" else "png"
img_name = f"{now:%Y%m%d_%H%M}.{ext}"
(DIR / "img" / img_name).write_bytes(r.content)

# OCR (optional, Bild bleibt in jedem Fall gespeichert)
count = ""
raw = ""
try:
    from PIL import Image, ImageOps
    import pytesseract
    if sys.platform == "win32":
        pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    img = Image.open(io.BytesIO(r.content)).convert("RGBA")
    bg = Image.new("RGBA", img.size, "white")
    bg.alpha_composite(img)                      # Transparenz -> weißer Hintergrund
    img = ImageOps.autocontrast(bg.convert("L"))
    img = img.resize((img.width * 6, img.height * 6), Image.LANCZOS)
    img = ImageOps.expand(img, border=40, fill=255)   # weißer Rand
    for psm in (7, 8, 13):   # Zeile, Wort, Rohtext - bei 1 Ziffer klappt oft nur 8/13
        raw = pytesseract.image_to_string(
            img, config=f"--psm {psm} -c tessedit_char_whitelist=0123456789").strip()
        if raw.isdigit():
            count = raw
            break
except Exception as e:
    print(f"[{now:%H:%M}] OCR-Fehler: {e}")

if count:
    print(f"[{now:%H:%M}] Erkannt: {count} Personen")
else:
    print(f"[{now:%H:%M}] Nichts erkannt (OCR-Rohtext: {raw!r}) - Bild: img/{img_name}")

csv_path = DIR / "auslastung.csv"
new = not csv_path.exists()
with csv_path.open("a", newline="") as f:
    w = csv.writer(f)
    if new:
        w.writerow(["timestamp", "personen"])
    w.writerow([now.isoformat(timespec="seconds"), count])

print(f"Gespeichert in {csv_path}")
