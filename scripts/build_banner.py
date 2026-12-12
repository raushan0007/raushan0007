#!/usr/bin/env python3
"""Puts the current GitHub profile photo into the banner. Standard library only.

Usage: python3 scripts/build_banner.py <github-user> [photo-file]
Reads assets/banner.template.svg and writes assets/banner.svg. Without a photo file it
downloads https://github.com/<user>.png, so the banner always matches the profile picture.
"""
import base64
import sys
import urllib.request

user = sys.argv[1]
if len(sys.argv) > 2:
    data = open(sys.argv[2], "rb").read()
else:
    req = urllib.request.Request(f"https://github.com/{user}.png?size=360", headers={"User-Agent": "profile-banner"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
mime = "image/png" if data[:4] == b"\x89PNG" else "image/jpeg"
uri = f"data:{mime};base64," + base64.b64encode(data).decode()
svg = open("assets/banner.template.svg").read().replace("{{AVATAR}}", uri)
open("assets/banner.svg", "w").write(svg)
print("banner.svg written with photo,", len(data), "bytes")
