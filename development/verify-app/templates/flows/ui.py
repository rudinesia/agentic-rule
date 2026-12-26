"""Langkah UI yang dipakai bersama oleh flow di folder ini (login, ganti role, menutup dialog).

Setiap fungsi memeriksa ready marker layarnya sebelum bertindak.
"""
from lib import creds

# TODO sesuaikan marker dengan aplikasi ini
LOGIN_PATH = "/login"
USERNAME = "input[name=email]"
PASSWORD = "input[type=password]"
SUBMIT = "button[type=submit]"
LOGGED_IN = "role=navigation"


def login(f, account="ADMIN"):
    username, password = creds(account)
    f.goto(LOGIN_PATH, marker=USERNAME).fill(username)
    f.marker(PASSWORD).fill(password)
    submit = f.marker(SUBMIT)
    f.step("Isi akun lalu klik tombol masuk", img=f.shot("login", submit), detail="login")
    submit.click()
    home = f.marker(LOGGED_IN)
    f.step("Halaman setelah login tampil", img=f.shot("home", home), detail=f"url={f.page.url}")
