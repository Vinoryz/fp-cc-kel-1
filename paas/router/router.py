#!/usr/bin/env python3
"""router.py — router nginx per aplikasi PaaS (Kelompok 1, R5 Kobe). Fase 6.

Router = container <app>-rt (nginx:alpine, 64 MB, expose internal) di depan replika <app>-<n>
(port 8000). Campus port tetap (mulai 47100) dipesan lewat POST $API/tenant/ports.
Hanya pustaka standar Python.

VERSI TANPA EXEC (pilihan C): vdc-host di kit menolak `exec` dengan argumen (bug need() baris 24),
jadi router.py tidak memakai exec sama sekali:
  - konfigurasi baru = container router DIBUAT ULANG dengan konfigurasi di env (jeda beberapa detik),
    lalu campus port yang sama dipesan ulang bila targetnya berubah;
  - penghitung request dibaca lewat HTTP http://<lab-pc>:<campus port>/nginx_status (stub_status, allow all).

Dipakai CLI paas (R3 Sasuke):
    import router
    config = router.nginx_config(replicas)      # replicas: container dari GET $ADDON (atau "ip:port")
    router.apply(app, config, token)            # tulis lewat exec, nginx -t, reload; gagal -> pulihkan

Perintah uji (token TENANT; exec ditolak untuk akun provider):
    python3 router.py create   APP   # buat APP-rt (internal) + pesan campus port tetap
    python3 router.py update   APP   # isi upstream dari replika running, lalu reload
    python3 router.py show     APP   # replika, router, campus port
    python3 router.py requests APP   # total request sejak router dibuat

Lingkungan: ADDON/VDC_ADDON, API/VDC_API, dan T (token) atau VDC_USER + VDC_PASS.
"""
import argparse, base64, getpass, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ADDON = (os.environ.get("ADDON") or os.environ.get("VDC_ADDON") or "").rstrip("/")
API = (os.environ.get("API") or os.environ.get("VDC_API") or "").rstrip("/")
APP_PORT = int(os.environ.get("APP_PORT", "8000"))       # port app di dalam replika (CLI: 8000 tetap)
FIRST_CAMPUS_PORT = int(os.environ.get("FIRST_CAMPUS_PORT", "47100"))
TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.conf.tmpl")
CONF_DIR, CONF = "/etc/nginx/conf.d", "app.conf"
ROUTER_MEM = 64


class RouterError(Exception):
    pass


# ---------------- HTTP ----------------
def call(method, url, tok=None, body=None, form=None, timeout=60):
    data, h = None, {}
    if body is not None:
        data, h["Content-Type"] = json.dumps(body).encode(), "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
    if tok:
        h["Authorization"] = "Bearer " + tok
    req = urllib.request.Request(url, data, h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raise RouterError(f"{method} {url} -> HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    except urllib.error.URLError as e:
        raise RouterError(f"{method} {url} -> {e.reason}")


def token():
    """Token dari $T, atau login dengan $VDC_USER / $VDC_PASS (password ditanya bila kosong)."""
    if os.environ.get("T"):
        return os.environ["T"]
    user = os.environ.get("VDC_USER")
    if not (API and user):
        raise RouterError("set T=<token>, atau VDC_API dan VDC_USER (+ VDC_PASS)")
    pw = os.environ.get("VDC_PASS") or getpass.getpass(f"password {user}: ")
    return call("POST", API + "/auth/token", form={"username": user, "password": pw})["access_token"]


def wait_job(resp, tok, timeout=900):
    """POST/DELETE add-on menjawab 202 + job; tunggu sampai job selesai."""
    url = resp.get("status_url")
    if not url:
        return resp
    if url.startswith("/"):
        p = urllib.parse.urlsplit(ADDON)
        url = f"{p.scheme}://{p.netloc}{url}"
    end = time.time() + timeout
    while time.time() < end:
        j = call("GET", url, tok)
        st = str(j.get("state") or j.get("status") or "")
        if st in ("failed", "error"):
            raise RouterError(f"job {resp.get('job')} gagal: {j.get('error')}")
        if st and st not in ("queued", "pending", "running", "waiting"):
            return j
        time.sleep(3)
    raise RouterError(f"job {resp.get('job')} belum selesai setelah {timeout} detik")


# ---------------- data ----------------
def containers(tok):
    return call("GET", ADDON, tok)


def get(name, tok):
    try:
        return call("GET", f"{ADDON}/{name}", tok)
    except RouterError as e:
        if "HTTP 404" in str(e):
            return None
        raise


def replicas_of(app, tok, running_only=True):
    """Container <app>-<n> dari GET $ADDON, urut n."""
    out = [c for c in containers(tok)
           if re.fullmatch(rf"{re.escape(app)}-\d+", c.get("name", ""))
           and (not running_only or c.get("status") == "running")]
    return sorted(out, key=lambda c: int(c["name"].rsplit("-", 1)[1]))


def _addr(r, port=None):
    """Satu replika -> 'ip:host_port'. Terima dict container atau string 'ip:port'."""
    if isinstance(r, str):
        return r
    ports = r.get("ports") or []
    want = port or APP_PORT
    p = next((p for p in ports if p.get("port") == want), ports[0] if ports else None)
    if not (r.get("address") and p and p.get("host_port")):
        return None
    return f"{r['address']}:{p['host_port']}"


# ---------------- dua fungsi untuk CLI ----------------
def nginx_config(replicas, port=None):
    """Daftar replika -> isi app.conf (failover + stub_status)."""
    addrs = [a for a in (_addr(r, port) for r in replicas) if a]
    lines = [f"    server {a} max_fails=1 fail_timeout=10s;" for a in addrs]
    if not lines:                                  # nginx menolak upstream kosong
        lines = ["    server 127.0.0.1:9 down;"]
    with open(TEMPLATE) as f:
        return f.read().replace("{{SERVERS}}", "\n".join(lines))


def _boot_command():
    """Perintah container router: tulis app.conf dari env NGINX_CONF, uji, jalankan nginx."""
    return ["sh", "-c",
            f"rm -f {CONF_DIR}/default.conf; echo \"$NGINX_CONF\" | base64 -d > {CONF_DIR}/{CONF} "
            f"&& nginx -t && exec nginx -g 'daemon off;'"]


def _router_body(app, config):
    return {"name": f"{app}-rt", "image": "nginx:alpine", "ports": [80], "expose": "internal",
            "mem_mb": ROUTER_MEM, "cpus": 0.25,
            "env": {"NGINX_CONF": base64.b64encode(config.encode()).decode()},
            "command": _boot_command()}


def _wait_running(name, tok, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        c = get(name, tok)
        if c and c.get("status") == "running":
            return c
        if c and c.get("status") == "error":
            raise RouterError(f"{name} error: {c.get('error')}")
        time.sleep(2)
    raise RouterError(f"{name} belum running setelah {timeout} detik")


def _wait_gone(name, tok, timeout=120):
    """DELETE add-on selesai lebih dulu daripada catatannya hilang: tunggu sampai GET menjawab 404."""
    end = time.time() + timeout
    while time.time() < end:
        if get(name, tok) is None:
            return
        time.sleep(2)
    raise RouterError(f"{name} belum terhapus setelah {timeout} detik")


def _stale_campus_ports(tok):
    """Campus port milik tenant yang targetnya sudah tidak dipakai container mana pun (router lama)."""
    used = {(c.get("host"), p.get("host_port")) for c in containers(tok) for p in (c.get("ports") or [])}
    return sorted(_campus(e) for e in tenant_ports(tok)
                  if (e.get("target"), e.get("port")) not in used and _campus(e))


def _bind_port(rt, tok, cp=None):
    """Pastikan campus port menunjuk ke router `rt`. Pakai `cp` (atau port basi terkecil) bila ada."""
    if cp is None:
        stale = _stale_campus_ports(tok)
        cp = stale[0] if stale else None
    if cp is not None:
        try:
            call("DELETE", f"{API}/tenant/ports/{cp}", tok)
        except RouterError:
            pass
        return reserve_port(rt["host"], rt["ports"][0]["host_port"], tok, first=cp)
    return reserve_port(rt["host"], rt["ports"][0]["host_port"], tok)


def apply(app, config, tok):
    """Pasang config ke <app>-rt TANPA exec: buat ulang container router dengan config baru,
    lalu pastikan campus port yang sama menunjuk ke router baru. Jeda layanan beberapa detik."""
    name = f"{app}-rt"
    old_rt, old_entry = port_of_router(app, tok)
    cp = _campus(old_entry) if old_entry else None
    if old_rt:
        wait_job(call("DELETE", f"{ADDON}/{name}", tok), tok)
        _wait_gone(name, tok)
    wait_job(call("POST", ADDON, tok, _router_body(app, config)), tok)
    rt = _wait_running(name, tok)
    _, entry = port_of_router(app, tok)
    if not entry:                                  # target berubah (host / host_port baru)
        entry = _bind_port(rt, tok, cp)
    if cp and _campus(entry) != cp:
        print(f"PERINGATAN: campus port berubah {cp} -> {_campus(entry)}", file=sys.stderr)
    return rt


# ---------------- campus port ----------------
def tenant_ports(tok):
    r = call("GET", API + "/tenant/ports", tok)
    return r if isinstance(r, list) else r.get("ports", [])


def _campus(e):
    return e.get("campus_port") or e.get("public_port") or e.get("external_port")


def port_of_router(app, tok):
    rt = get(f"{app}-rt", tok)
    if not rt:
        return None, None
    hp = (rt.get("ports") or [{}])[0].get("host_port")
    for e in tenant_ports(tok):
        if e.get("target") == rt.get("host") and e.get("port") == hp:
            return rt, e
    return rt, None


def reserve_port(target, host_port, tok, first=FIRST_CAMPUS_PORT, tries=100):
    """Pesan campus port tetap untuk target:host_port, mulai dari `first`."""
    used = {_campus(e) for e in tenant_ports(tok)}
    last = None
    for cp in range(first, first + tries):
        if cp in used:
            continue
        try:
            return call("POST", API + "/tenant/ports", tok,
                        {"target": target, "port": host_port, "protocol": "tcp", "campus_port": cp})
        except RouterError as e:
            last = e
            if "HTTP 422" in str(e):          # skema tidak mengenal field ini: berhenti, jangan diulang
                raise
            continue                           # nomor dipakai tenant lain: coba berikutnya
    raise RouterError(f"tidak ada campus port bebas mulai {first}: {last}")


# ---------------- perintah uji ----------------
def create_router(app, tok, port=None):
    """Buat <app>-rt (expose internal) bila belum ada, lalu pesan campus port tetap."""
    name = f"{app}-rt"
    rt = get(name, tok)
    if not rt:
        print(f"membuat {name} (beberapa menit bila perlu container host baru)...")
        wait_job(call("POST", ADDON, tok, _router_body(app, nginx_config(replicas_of(app, tok), port))), tok)
        rt = _wait_running(name, tok)
    else:
        print(f"{name} sudah ada")
    _, entry = port_of_router(app, tok)
    if not entry:
        entry = _bind_port(rt, tok)
        print(f"campus port dipesan: {_campus(entry)}")
    return rt


def update_upstream(app, tok, port=None):
    reps = replicas_of(app, tok)
    apply(app, nginx_config(reps, port), tok)
    print(f"{app}-rt: upstream = " + (", ".join(f"{r['name']}@{_addr(r, port)}" for r in reps) or "(kosong)"))
    return reps


def status_url(app, tok):
    _, entry = port_of_router(app, tok)
    if not entry:
        raise RouterError(f"{app}-rt belum punya campus port")
    lab = urllib.parse.urlsplit(API).hostname
    return f"http://{lab}:{_campus(entry)}/nginx_status"


def read_requests(app, tok, url=None):
    """Total request sejak router dibuat, lewat HTTP campus port (tanpa exec).
    Kembali ke 0 setiap router dibuat ulang (apply)."""
    url = url or status_url(app, tok)
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            out = r.read().decode()
        return int(out.splitlines()[2].split()[2])
    except (OSError, IndexError, ValueError) as e:
        raise RouterError(f"tidak bisa membaca {url}: {e}")


def show(app, tok, port=None):
    for r in replicas_of(app, tok, running_only=False):
        print(f"replika  {r['name']:<12} {r.get('status'):<9} {r.get('host')}  {_addr(r, port)}")
    rt, entry = port_of_router(app, tok)
    if not rt:
        print(f"router   {app}-rt belum ada")
        return
    lab = urllib.parse.urlsplit(API).hostname or "<lab-pc>"
    where = f"{lab}:{_campus(entry)}" if entry else "(campus port belum dipesan)"
    print(f"router   {rt['name']:<12} {rt.get('status'):<9} {rt.get('host')}  {where}")


def main():
    ap = argparse.ArgumentParser(description="router nginx per aplikasi PaaS")
    ap.add_argument("action", choices=["create", "update", "requests", "show"])
    ap.add_argument("app")
    ap.add_argument("--port", type=int, help=f"port app di replika (bawaan {APP_PORT})")
    a = ap.parse_args()
    if not (ADDON and API):
        sys.exit("set dulu ADDON dan API (Persiapan A1)")
    try:
        tok = token()
        if a.action == "create":
            create_router(a.app, tok, a.port)
        elif a.action == "update":
            update_upstream(a.app, tok, a.port)
        elif a.action == "requests":
            print(read_requests(a.app, tok))
        else:
            show(a.app, tok, a.port)
    except RouterError as e:
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()
