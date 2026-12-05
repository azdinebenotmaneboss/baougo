#!/usr/bin/env python3
"""BaouGo – mise à jour automatique des actualités de la commune.

Lit le flux RSS du site de la mairie (WordPress) et écrit actus.json
(titre, date, lien des derniers articles). Le fichier n'est réécrit
que si la liste des articles a changé.

Utilisation : python3 scripts/maj_actus.py   (depuis la racine du dépôt)
Aucune dépendance : bibliothèque standard Python uniquement.
"""
import html
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # pas de base de fuseaux : on reste en UTC
    PARIS = timezone.utc

FLUX = "https://www.saintjeannet.org/feed/"
FICHIER = Path(__file__).resolve().parent.parent / "actus.json"
NB_MAX = 15
AGENT = "BaouGo/1.0 (appli mobilite Saint-Jeannet; +https://azdinebenotmaneboss.github.io/baougo/)"


def lire_flux(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.5"})
    with urllib.request.urlopen(req, timeout=30) as rep:
        return rep.read()


def analyser(xml_brut):
    racine = ET.fromstring(xml_brut)
    items = []
    for it in racine.iter("item"):
        titre = html.unescape((it.findtext("title") or "").strip())
        lien = (it.findtext("link") or "").strip()
        date_txt = (it.findtext("pubDate") or "").strip()
        if not titre or not lien:
            continue
        try:
            date = parsedate_to_datetime(date_txt).astimezone(PARIS).date().isoformat()
        except Exception:
            date = ""
        items.append({"titre": titre, "date": date, "lien": lien})
        if len(items) >= NB_MAX:
            break
    return items


def main():
    try:
        items = analyser(lire_flux(FLUX))
    except Exception as err:  # site injoignable, flux absent ou invalide
        print(f"ERREUR : impossible de lire {FLUX} : {err}")
        return 1
    if not items:
        print("ERREUR : le flux ne contient aucun article.")
        return 1

    ancien = {}
    if FICHIER.exists():
        try:
            ancien = json.loads(FICHIER.read_text(encoding="utf-8"))
        except Exception:
            ancien = {}
    if ancien.get("items") == items and ancien.get("source") == FLUX:
        print(f"Rien de nouveau ({len(items)} articles).")
        return 0

    donnees = {
        "maj": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "source": FLUX,
        "items": items,
    }
    FICHIER.write_text(json.dumps(donnees, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"actus.json mis à jour : {len(items)} articles, le plus récent : {items[0]['titre']} ({items[0]['date']}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
