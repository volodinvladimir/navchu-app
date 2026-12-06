#!/usr/bin/env python3
"""Рецензія Apple для Navchu.Online через App Store Connect API (запускається в GitHub Actions, робота `asc`).

    python3 scripts/asc_review.py status   — показати подання на рецензію і стан версій iOS
    python3 scripts/asc_review.py cancel   — зняти активне подання з рецензії (версія повертається в чернетку)
    python3 scripts/asc_review.py release  — випустити схвалену версію, що чекає ручного випуску (PENDING_DEVELOPER_RELEASE)
    python3 scripts/asc_review.py promo    — поставити промотекст (scripts/promo-uk.txt, до 170 знаків) чинній версії; рецензії не потребує

Ключ — із секретів сховища: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8 (вміст .p8). Нічого секретного не друкує.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

import jwt  # pip install pyjwt cryptography

APP_ID = "6840904654"  # Navchu.Online в App Store Connect
BASE = "https://api.appstoreconnect.apple.com/v1/"
ACTIVE = {"READY_FOR_REVIEW", "WAITING_FOR_REVIEW", "IN_REVIEW", "UNRESOLVED_ISSUES"}


def token():
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900,
                       "aud": "appstoreconnect-v1"}, os.environ["ASC_KEY_P8"], algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + token(),
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print(f"✗ {method} {path} → {e.code}: {e.read().decode()[:800]}")
        sys.exit(1)


def submissions():
    r = call("GET", f"apps/{APP_ID}/reviewSubmissions?filter[platform]=IOS&limit=20")
    return r.get("data", [])


def show():
    v = call("GET", f"apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&limit=10")
    for x in v.get("data", []):
        a = x["attributes"]
        print(f"версія {a.get('versionString')}: {a.get('appStoreState')} (реліз: {a.get('releaseType')})")
    for s in submissions():
        a = s["attributes"]
        print(f"подання {s['id']}: {a.get('state')} (подано {a.get('submittedDate')})")


def cancel():
    act = [s for s in submissions() if s["attributes"].get("state") in ACTIVE]
    if not act:
        print("Активного подання на рецензії немає — знімати нічого.")
        return
    for s in act:
        call("PATCH", f"reviewSubmissions/{s['id']}",
             {"data": {"type": "reviewSubmissions", "id": s["id"], "attributes": {"canceled": True}}})
        print(f"✓ Подання {s['id']} ({s['attributes'].get('state')}) знято з рецензії")


def release():
    v = call("GET", f"apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&limit=10")
    ready = [x for x in v.get("data", []) if x["attributes"].get("appStoreState") == "PENDING_DEVELOPER_RELEASE"]
    if not ready:
        print("Версії, що чекає ручного випуску, немає — випускати нічого.")
        return
    for x in ready:
        call("POST", "appStoreVersionReleaseRequests",
             {"data": {"type": "appStoreVersionReleaseRequests",
                       "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": x["id"]}}}}})
        print(f"✓ Версію {x['attributes'].get('versionString')} випущено в App Store")


def promo():
    text = open(os.path.join(os.path.dirname(__file__), "promo-uk.txt"), encoding="utf-8").read().strip()
    if not text or len(text) > 170:
        sys.exit(f"Промотекст має бути 1–170 знаків, зараз {len(text)}")
    v = call("GET", f"apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&limit=10")
    live = [x for x in v.get("data", []) if x["attributes"].get("appStoreState") == "READY_FOR_SALE"]
    if not live:
        sys.exit("Версії в продажу (READY_FOR_SALE) немає — промотекст ставити нікуди.")
    for x in live:
        locs = call("GET", f"appStoreVersions/{x['id']}/appStoreVersionLocalizations?limit=50").get("data", [])
        for loc in locs:
            if not loc["attributes"].get("locale", "").startswith("uk"):
                continue
            call("PATCH", f"appStoreVersionLocalizations/{loc['id']}",
                 {"data": {"type": "appStoreVersionLocalizations", "id": loc["id"], "attributes": {"promotionalText": text}}})
            got = call("GET", f"appStoreVersionLocalizations/{loc['id']}")["data"]["attributes"].get("promotionalText")
            print(f"✓ Промотекст версії {x['attributes'].get('versionString')} ({loc['attributes']['locale']}): {len(got or '')} знаків, збігається: {got == text}")


if __name__ == "__main__":
    cmd = (sys.argv[1:] or ["status"])[0]
    if cmd == "cancel":
        cancel()
        time.sleep(5)
    elif cmd == "release":
        release()
        time.sleep(5)
    elif cmd == "promo":
        promo()
    elif cmd != "status":
        sys.exit(f"Невідома дія: {cmd}")
    show()
