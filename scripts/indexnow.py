#!/usr/bin/env python3
"""Notify IndexNow (Bing, Yandex, Seznam, Naver, Yep) of new or changed URLs.

Usage:
  scripts/indexnow.py changed [PUBLIC_DIR]  print the URLs whose sitemap lastmod
                                            differs from the live site
  scripts/indexnow.py submit [URL...]       submit the URLs given, or read one
                                            per line from stdin

`changed` compares the built sitemaps with the ones still online, so it must
run after the build and before the deploy. The key file static/KEY.txt must be
online before `submit` runs, or IndexNow answers 403.
"""
import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

HOST = "blog.assad.fr"
KEY = "0b309fdfddb87e4044b19afdd4e940bb"
ENDPOINT = "https://api.indexnow.org/indexnow"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
UA = {"User-Agent": "indexnow-submit/1.0"}


def parse(xml):
    root = ET.fromstring(xml)
    if root.tag.endswith("sitemapindex"):
        return "index", [e.text.strip() for e in root.findall("sm:sitemap/sm:loc", NS)]
    entries = {}
    for url in root.findall("sm:url", NS):
        lastmod = url.find("sm:lastmod", NS)
        entries[url.find("sm:loc", NS).text.strip()] = lastmod.text.strip() if lastmod is not None else ""
    return "urlset", entries


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as resp:
            return resp.read()
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None
        raise


def collect(load, url):
    xml = load(url)
    if xml is None:
        return {}
    kind, data = parse(xml)
    if kind == "urlset":
        return data
    entries = {}
    for child in data:
        entries.update(collect(load, child))
    return entries


def changed(public_dir):
    public = Path(public_dir)

    def load_built(url):
        path = public / urlparse(url).path.lstrip("/")
        return path.read_bytes() if path.exists() else None

    root = f"https://{HOST}/sitemap.xml"
    built = collect(load_built, root)
    live = collect(fetch, root)
    for loc, lastmod in sorted(built.items()):
        if live.get(loc) != lastmod:
            print(loc)


def submit(urls):
    urls = [u for u in (u.strip() for u in urls) if u]
    if not urls:
        print("indexnow: nothing to submit")
        return
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={**UA, "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            print(f"indexnow: {resp.status} for {len(urls)} URL(s)")
    except urllib.error.HTTPError as err:
        sys.exit(f"indexnow: {err.code} {err.read().decode(errors='replace')}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("changed", "submit"):
        sys.exit(__doc__)
    if sys.argv[1] == "changed":
        changed(sys.argv[2] if len(sys.argv) > 2 else "public")
    else:
        submit(sys.argv[2:] or sys.stdin.read().splitlines())


if __name__ == "__main__":
    main()
