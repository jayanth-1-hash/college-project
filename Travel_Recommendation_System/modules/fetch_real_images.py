"""Fetch verified real photographs from Wikipedia / Wikimedia Commons for all 50 Indian locations."""

from __future__ import annotations

import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import BASE_DIR
from database.db_connection import get_db_session, init_db
from database.models import Destination, DestinationImage
from modules.train_india_model import build_india_top50_index

HEADERS = {
    "User-Agent": "BharatLensTravelProject/1.0 (https://github.com/local/bharatlenses; educational CSE project)"
}

# Mapping from filename stem -> (Wikipedia page title, Wikimedia Commons fallback search query)
REAL_PHOTO_QUERIES: dict[str, tuple[str, str]] = {
    "tirupati": ("Venkateswara Temple, Tirumala", "Tirumala Venkateswara Temple gopuram"),
    "araku": ("Araku Valley", "Araku Valley Andhra Pradesh"),
    "charminar": ("Charminar", "Charminar Hyderabad"),
    "ramappa": ("Ramappa Temple", "WHS Ramappa Temple"),
    "madurai": ("Meenakshi Temple", "Meenakshi Amman Temple Madurai"),
    "mahabalipuram": ("Shore Temple", "Shore Temple Mahabalipuram"),
    "thanjavur": ("Brihadisvara Temple", "Brihadisvara Temple Thanjavur"),
    "kanyakumari": ("Vivekananda Rock Memorial", "Vivekananda Rock Memorial Kanyakumari"),
    "ooty": ("Ooty", "Ooty Nilgiri Hills Tamil Nadu"),
    "mysore_palace": ("Mysore Palace", "Mysore Palace Karnataka"),
    "hampi": ("Virupaksha Temple, Hampi", "Virupaksha Temple Hampi"),
    "coorg": ("Abbey Falls", "Abbey Falls Coorg"),
    "jog_falls": ("Jog Falls", "Jog Falls Karnataka"),
    "gokarna": ("Om Beach, Gokarna", "Om Beach Gokarna"),
    "munnar": ("Munnar", "Munnar tea plantations Kerala"),
    "alleppey": ("Kerala backwaters", "Alleppey backwaters Kerala"),
    "athirappilly": ("Athirappilly Falls", "Athirappilly Waterfalls Kerala"),
    "taj_mahal": ("Taj Mahal", "Taj Mahal Agra"),
    "agra_fort": ("Agra Fort", "Agra Fort Uttar Pradesh"),
    "varanasi": ("Dashashwamedh Ghat", "Dashashwamedh Ghat Varanasi"),
    "ayodhya": ("Ram Mandir, Ayodhya", "Ram Mandir Ayodhya"),
    "india_gate": ("India Gate", "India Gate New Delhi"),
    "qutub_minar": ("Qutb Minar", "Qutub Minar Delhi"),
    "red_fort": ("Red Fort", "Red Fort Delhi"),
    "hawa_mahal": ("Hawa Mahal", "Hawa Mahal Jaipur"),
    "amber_fort": ("Amber Fort", "Amer Fort Jaipur"),
    "udaipur": ("City Palace, Udaipur", "City Palace Lake Pichola Udaipur"),
    "golden_temple_amritsar": ("Golden Temple", "Harmandir Sahib Golden Temple Amritsar"),
    "kedarnath": ("Kedarnath Temple", "Kedarnath Temple Uttarakhand"),
    "rishikesh": ("Lakshman Jhula", "Laxman Jhula Rishikesh"),
    "dal_lake": ("Dal Lake", "Dal Lake Srinagar shikara"),
    "pangong": ("Pangong Lake Ladakh", "Pangong Lake Ladakh mountain"),
    "manali": ("Solang Valley", "Solang Valley Manali"),
    "gateway": ("Gateway of India", "Gateway of India Mumbai"),
    "ellora": ("Kailasa temple, Ellora", "Kailasa Temple Ellora Caves"),
    "baga_beach": ("Baga, Goa", "Baga Beach Goa"),
    "dudhsagar": ("Dudhsagar Falls", "Dudhsagar Falls Goa"),
    "statue_of_unity": ("Statue of Unity", "Statue of Unity Gujarat"),
    "victoria_memorial": ("Victoria Memorial, Kolkata", "Victoria Memorial Kolkata"),
    "konark": ("Konark Sun Temple", "Konark Sun Temple Odisha"),
    "kaziranga": ("Kaziranga National Park", "Kaziranga National Park rhino"),
    "japali": ("Japali Hanuman Temple", "Japali Tirumala"),
    "papavinasam": ("Papavinasam Theertham", "Papavinasam Theertham Tirupati"),
    "akasaganga": ("Akasaganga", "Akasa Ganga Tirumala"),
    "alivelu_mangapuram": ("Padmavathi Temple, Tiruchanur", "Padmavathi Temple Tiruchanur"),
    "talakona": ("Talakona", "Talakona waterfall Andhra Pradesh"),
    "chandragiri_fort": ("Chandragiri Fort, Andhra Pradesh", "Chandragiri Fort Tirupati"),
    "srikalahasti": ("Srikalahasteeswara temple", "Srikalahasti Temple"),
    "vellore_golden_temple": ("Sripuram", "Sripuram Golden Temple Vellore"),
    "golconda_fort": ("Golconda", "Golconda Fort Hyderabad"),
}


def _is_photo_url(url: str) -> bool:
    lower = url.lower().split("?")[0]
    if any(bad in lower for bad in [".svg", ".pdf", ".tif", "locator", "map", "flag", "coat_of_arms", "logo", "emblem", "icon"]):
        return False
    return lower.endswith((".jpg", ".jpeg", ".png", ".webp"))


def _fetch_wikipedia_lead_image(title: str) -> str | None:
    try:
        resp = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "titles": title,
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": 800,
                "redirects": 1,
                "format": "json",
            },
            headers=HEADERS,
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        pages = resp.json().get("query", {}).get("pages", {})
        for page in pages.values():
            thumb = page.get("thumbnail", {}).get("source")
            if thumb and _is_photo_url(thumb):
                return thumb
    except requests.RequestException:
        return None
    return None


def _search_commons_image(query: str) -> str | None:
    try:
        resp = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrnamespace": 6,
                "gsrlimit": 8,
                "prop": "imageinfo",
                "iiprop": "url|mime",
                "iiurlwidth": 800,
                "format": "json",
            },
            headers=HEADERS,
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        pages = resp.json().get("query", {}).get("pages", {})
        for page in sorted(pages.values(), key=lambda p: p.get("index", 999)):
            infos = page.get("imageinfo", [])
            if not infos:
                continue
            info = infos[0]
            mime = info.get("mime", "")
            candidate = info.get("thumburl") or info.get("url")
            if candidate and mime in {"image/jpeg", "image/png", "image/webp"} and _is_photo_url(candidate):
                return candidate
    except requests.RequestException:
        return None
    return None


def _download_and_save_jpg(url: str, target_path: Path) -> bool:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code != 200 or len(resp.content) < 3000:
            return False
        with Image.open(BytesIO(resp.content)) as img:
            rgb = img.convert("RGB")
            if rgb.width < 220 or rgb.height < 150:
                return False
            # Standardize max width cleanly to 800px for fast page loads
            if rgb.width > 800:
                new_h = int(rgb.height * (800 / rgb.width))
                rgb = rgb.resize((800, new_h), Image.Resampling.LANCZOS)
            target_path.parent.mkdir(parents=True, exist_ok=True)
            rgb.save(target_path, format="JPEG", quality=88, optimize=True)
        return True
    except (requests.RequestException, UnidentifiedImageError, OSError):
        return False


def update_all_real_photos(db: Session) -> tuple[int, list[str]]:
    """Fetch real photos for every destination, save locally as .jpg, and update DB records."""
    dest_dir = BASE_DIR / "static" / "images" / "destinations"
    destinations = list(db.scalars(select(Destination).order_by(Destination.id)).all())
    updated = 0
    missing: list[str] = []

    for dest in destinations:
        key = Path(dest.image_url).stem
        wiki_title, commons_query = REAL_PHOTO_QUERIES.get(key, (dest.name, f"{dest.name} {dest.state} India"))
        target_jpg = dest_dir / f"{key}.jpg"

        # Skip download only if a valid local real JPEG is already on disk
        if target_jpg.exists() and target_jpg.stat().st_size > 4000:
            new_rel = f"/static/images/destinations/{key}.jpg"
            dest.image_url = new_rel
            for di in dest.images:
                di.image_path = new_rel
            updated += 1
            continue

        img_url = _fetch_wikipedia_lead_image(wiki_title) or _search_commons_image(commons_query)
        if img_url and _download_and_save_jpg(img_url, target_jpg):
            new_rel = f"/static/images/destinations/{key}.jpg"
            dest.image_url = new_rel
            for di in dest.images:
                di.image_path = new_rel
            updated += 1
            print(f"[OK] {key} <- {img_url}", flush=True)
        else:
            missing.append(f"{key} ({dest.name})")
            print(f"[MISS] {key} ({dest.name})", flush=True)
        time.sleep(0.12)

    db.commit()
    return updated, missing


if __name__ == "__main__":
    init_db()
    with get_db_session() as session:
        count, misses = update_all_real_photos(session)
        print(f"Summary: {count}/50 real photos fetched. Missing: {misses}", flush=True)
        index_path = build_india_top50_index(session)
        print(f"Rebuilt CLIP index: {index_path}", flush=True)
