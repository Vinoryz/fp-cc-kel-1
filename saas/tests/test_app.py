import re


def note_ids(browser):
    return re.findall(r"/notes/(\d+)/delete", browser.text())


def test_public_pages(browser):
    b = browser()
    assert b.get("/health").json["status"] == "ok" #test
    assert b.get("/ready").status_code == 200
    home = b.get("/")
    assert home.status_code == 200
    assert "Set-Cookie" not in home.headers


def test_notes_need_login(browser):
    response = browser().get("/notes")
    assert response.status_code == 302
    assert response.location == "/login"


def test_signup_add_delete(browser):
    b = browser()
    assert b.signup("Toko Maju", "a@toko.test").location == "/notes"
    b.add("Stok beras", "Sisa 20 karung")
    assert "Stok beras" in b.text()
    (note_id,) = note_ids(b)
    b.post(f"/notes/{note_id}/delete", page="/notes")
    assert "Stok beras" not in b.text()


def test_customer_cannot_see_other_notes(browser):
    a, b = browser(), browser()
    a.signup("Toko Maju", "a@toko.test")
    b.signup("Klinik Sehat", "b@klinik.test")
    a.add("Rahasia toko")
    b.add("Rahasia klinik")
    assert "Rahasia toko" in a.text() and "Rahasia klinik" not in a.text()
    assert "Rahasia klinik" in b.text() and "Rahasia toko" not in b.text()


def test_customer_cannot_delete_other_notes(browser):
    a, b = browser(), browser()
    a.signup("Toko Maju", "a@toko.test")
    b.signup("Klinik Sehat", "b@klinik.test")
    a.add("Rahasia toko")
    (note_id,) = note_ids(a)
    assert b.post(f"/notes/{note_id}/delete", page="/notes").status_code == 404
    assert "Rahasia toko" in a.text()


def test_customer_id_from_form_is_ignored(browser):
    a, b = browser(), browser()
    a.signup("Toko Maju", "a@toko.test")
    b.signup("Klinik Sehat", "b@klinik.test")
    b.post("/notes", title="Titipan", customer_id="1")
    assert "Titipan" not in a.text()
    assert "Titipan" in b.text()


def test_same_organisation_name_stays_separate(browser):
    a, b = browser(), browser()
    a.signup("Toko Maju", "a@toko.test")
    assert b.signup("Toko Maju", "b@toko.test").location == "/notes"
    a.add("Punya A")
    assert "Punya A" not in b.text()


def test_login_and_logout(browser):
    browser().signup("Toko Maju", "a@toko.test")
    b = browser()
    assert b.post("/login", email="a@toko.test", password="salah-sekali").status_code == 401
    assert b.post("/login", email="tidak@ada.test", password="salah-sekali").status_code == 401
    assert b.post("/login", email="A@toko.test", password="password-tes").location == "/notes"
    b.post("/logout", page="/notes")
    assert b.get("/notes").status_code == 302


def test_signup_rejects_bad_input(browser):
    assert browser().signup("", "a@toko.test").status_code == 400
    assert browser().signup("Toko", "bukan-email").status_code == 400
    for email in ("a@@toko.test", "a@.toko.test", "a@toko..test", "a@toko.test "):
        assert browser().signup("Toko", email).status_code == 400
    assert browser().signup("Toko", "a@toko.test", "pendek").status_code == 400
    browser().signup("Toko", "a@toko.test")
    assert browser().signup("Lain", "a@toko.test").status_code == 409


def test_post_without_csrf_is_rejected(browser):
    b = browser()
    b.signup("Toko Maju", "a@toko.test")
    assert b.http.post("/notes", data={"title": "x"}).status_code == 400
    assert browser().http.post("/login", data={"csrf": ""}).status_code == 400


def test_html_is_escaped(browser):
    b = browser()
    b.signup("<b>Toko</b>", "a@toko.test")
    b.add("<script>alert(1)</script>")
    assert "<script>" not in b.text()
    assert "<b>Toko" not in b.text()


def test_non_ascii_text(browser):
    b = browser()
    b.signup("Kafé Süd", "a@toko.test")
    b.add("Résumé 日本 🍚")
    assert "Kafé Süd" in b.text() and "Résumé 日本 🍚" in b.text()


def test_usage_counts_every_request_per_customer(browser, app_module):
    a = browser()
    a.signup("Toko Maju", "a@toko.test")  # GET + POST tanpa login
    for _ in range(3):
        a.get("/notes")
    guest = browser()
    assert guest.get("/internal/usage").status_code == 404
    auth = {"Authorization": "Bearer token-tes"}
    usage = guest.http.get("/internal/usage", headers=auth).json["requests"]
    assert usage == {"toko-maju": 3, app_module.ANONYMOUS: 3}


def test_database_down(browser, app_module, monkeypatch):
    monkeypatch.setattr(app_module, "_pool", None)
    monkeypatch.setattr(app_module, "DATABASE_URL", "postgresql://x@127.0.0.1:1/x")
    b = browser()
    assert b.get("/health").status_code == 200
    assert b.get("/").status_code == 200
    assert b.get("/ready").status_code == 503
    assert b.post("/login", email="a@toko.test", password="password-tes").status_code == 503
