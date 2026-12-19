import os
import re
import sys
from pathlib import Path

import pytest

# Database khusus tes. Isinya DIHAPUS setiap tes, jadi jangan arahkan ke database produksi.
TEST_DB = os.environ.get("TEST_DATABASE_URL")
if not TEST_DB:
    sys.exit("Isi TEST_DATABASE_URL dulu, atau jalankan ./lokal.sh")
os.environ.update(DATABASE_URL=TEST_DB, SECRET_KEY="kunci-tes", USAGE_TOKEN="token-tes")
sys.path.insert(0, str(Path(__file__).parent.parent))

import app as saas  # noqa: E402


class Browser:
    """Klien tes yang mengambil token CSRF dari halaman, seperti browser."""

    def __init__(self):
        self.http = saas.app.test_client()

    def get(self, path):
        return self.http.get(path)

    def post(self, path, page=None, **data):
        html = self.http.get(page or path).get_data(as_text=True)
        token = re.search(r'name="csrf" value="([^"]+)"', html)
        return self.http.post(path, data={"csrf": token.group(1) if token else "", **data})

    def signup(self, name, email, password="password-tes"):
        return self.post("/signup", name=name, email=email, password=password)

    def add(self, title, body=""):
        return self.post("/notes", title=title, body=body)

    def text(self, path="/notes"):
        return self.get(path).get_data(as_text=True)


@pytest.fixture(autouse=True)
def clean_database():
    saas.app.testing = True
    saas._counts.clear()
    saas.query("TRUNCATE customers, users, notes, usage RESTART IDENTITY CASCADE")


@pytest.fixture(autouse=True, scope="session")
def close_pool_at_end():
    yield
    saas.close_pool()


@pytest.fixture
def browser():
    return Browser


@pytest.fixture
def app_module():
    return saas
