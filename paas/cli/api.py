
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


# Default untuk CLI yang dijalankan langsung di PC lab.
# Jika dijalankan dari laptop/PC kampus, atur melalui environment variable.
VDC_API = os.getenv(
    "VDC_API",
    "http://127.0.0.1:36100"
).rstrip("/")

VDC_ADDON = os.getenv(
    "VDC_ADDON",
    "http://127.0.0.1:8091/addon/containers"
).rstrip("/")


class APIError(RuntimeError):
    pass


def request(method, url, token=None, body=None, timeout=30):
    headers = {"Accept": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    data = None

    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=data,
        headers=headers,
        method=method
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read()

            if not raw:
                return None

            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                return raw.decode("utf-8", errors="replace")

    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise APIError(
            f"{method} {url} -> HTTP {exc.code}: {detail}"
        ) from exc

    except urllib.error.URLError as exc:
        raise APIError(
            f"Koneksi API gagal: {exc}"
        ) from exc


def addon(method, path="", token=None, body=None):
    url = VDC_ADDON

    if path:
        url += "/" + path.lstrip("/")

    return request(method, url, token, body)


def vdc(method, path, token=None, body=None):
    url = f"{VDC_API}/{path.lstrip('/')}"
    return request(method, url, token, body)


def get_token():
    username = os.getenv("VDC_USER")
    password = os.getenv("VDC_PASS")

    if not username or not password:
        raise RuntimeError(
            "Atur VDC_USER dan VDC_PASS terlebih dahulu."
        )

    data = urllib.parse.urlencode({
        "username": username,
        "password": password
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{VDC_API}/auth/token",
        data=data,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            result = json.loads(response.read())

        token = result.get("access_token")

        if not token:
            raise RuntimeError("access_token tidak ditemukan.")

        return token

    except (urllib.error.HTTPError, urllib.error.URLError) as exc:
        raise RuntimeError(
            f"Gagal autentikasi: {exc}"
        ) from exc

    except (json.JSONDecodeError, AttributeError) as exc:
        raise RuntimeError(
            f"Respons autentikasi tidak valid: {exc}"
        ) from exc


def wait_job(job_id, token, timeout=1200):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        job = addon("GET", f"jobs/{job_id}", token) or {}
        status = job.get("state", "unknown")

        print(f"Job {job_id}: {status}")

        if status == "finished":
            return job

        if status == "failed":
            raise RuntimeError(
                f"Job {job_id} gagal: {job}"
            )

        time.sleep(2)

    raise RuntimeError(
        f"Timeout menunggu job {job_id}."
    )
