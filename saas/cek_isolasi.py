#!/usr/bin/env python3
"""Bukti dua pelanggan terpisah, lewat HTTP biasa seperti browser.

Satu alamat (lewat router):   python3 cek_isolasi.py http://<lab-pc>:47xxx
Dua replika langsung (lokal): python3 cek_isolasi.py http://127.0.0.1:8001 http://127.0.0.1:8002

Hanya memakai pustaka bawaan Python. Membuat dua pelanggan percobaan baru setiap dijalankan.
"""

import itertools
import re
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

urls = [u.rstrip("/") for u in sys.argv[1:]]
if not urls:
    sys.exit(__doc__)
run = secrets.token_hex(3)
replicas, failed = set(), []


class Customer:
    def __init__(self, name):
        self.name = f"{name} {run}"
        self.email = f"{name.lower()}-{run}@contoh.test"
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(CookieJar())
        )
        self.targets = itertools.cycle(urls)  # bergantian, seperti router

    def call(self, path, data=None):
        body = urllib.parse.urlencode(data).encode() if data else None
        try:
            response = self.opener.open(next(self.targets) + path, body, timeout=20)
        except urllib.error.HTTPError as error:
            response = error
        replicas.add(response.headers.get("X-Replica", "?"))
        return response.status, response.read().decode()

    def post(self, path, page, **data):
        token = re.search(r'name="csrf" value="([^"]+)"', self.call(page)[1]).group(1)
        return self.call(path, {"csrf": token, **data})


def check(label, ok):
    print(f"{'OK   ' if ok else 'GAGAL'} {label}")
    if not ok:
        failed.append(label)


a, b = Customer("TokoA"), Customer("KlinikB")
for c in (a, b):
    status, html = c.post(
        "/signup", "/signup", name=c.name, email=c.email, password=secrets.token_hex(8)
    )
    check(f"{c.name} mendaftar", status == 200 and f"Catatan {c.name}" in html)
a.post("/notes", "/notes", title=f"Rahasia {a.name}")
b.post("/notes", "/notes", title=f"Rahasia {b.name}")

pages_a = [a.call("/notes")[1] for _ in range(6)]
pages_b = [b.call("/notes")[1] for _ in range(6)]
check("sesi tetap berlaku di semua replika", all("Keluar" in p for p in pages_a + pages_b))
check("A melihat catatannya sendiri", all(f"Rahasia {a.name}" in p for p in pages_a))
check("A tidak melihat catatan B", not any(b.name in p for p in pages_a))
check("B melihat catatannya sendiri", all(f"Rahasia {b.name}" in p for p in pages_b))
check("B tidak melihat catatan A", not any(a.name in p for p in pages_b))

note_a = re.search(r"/notes/(\d+)/delete", pages_a[0]).group(1)
check("B ditolak (404) saat menghapus catatan A",
      b.post(f"/notes/{note_a}/delete", "/notes")[0] == 404)
check("catatan A masih ada", f"Rahasia {a.name}" in a.call("/notes")[1])
check("A bisa menghapus catatannya sendiri",
      f"Rahasia {a.name}" not in a.post(f"/notes/{note_a}/delete", "/notes")[1])

print(f"Replika yang menjawab: {', '.join(sorted(replicas))}")
print("ISOLASI OK" if not failed else f"ADA {len(failed)} YANG GAGAL")
sys.exit(bool(failed))
