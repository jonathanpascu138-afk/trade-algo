"""Demo-Konto bei Capital.com: Das Team handelt dort mit Spielgeld mit.

  python -m quantoffice.broker check        # anmelden, Konto und Krypto-Märkte zeigen, nichts handeln

Dieses Modul kennt nur die Demo-Adresse. Ein echtes Konto kann es nicht erreichen.
E-Mail und API-Passwort stehen in CAPITAL_EMAIL und CAPITAL_PASSWORT, den API-Schlüssel setzt das Netzwerk der
Cloud-Umgebung selbst in jede Anfrage ein. Nichts davon steht im Code oder wird ausgegeben.
"""
from __future__ import annotations

import os
import sys
import time

import requests

DEMO = "https://demo-api-capital.backend-capital.com/api/v1"


class BrokerError(RuntimeError):
    pass


class Capital:
    def __init__(self, http=None, pause: float = 0.12):
        self.http, self.pause = http or requests.Session(), pause      # höchstens zehn Anfragen je Sekunde

    def call(self, method: str, path: str, **kw):
        """Nur Lesen wird wiederholt. Eine Order könnte trotz Fehler angekommen sein und darf nie doppelt laufen."""
        tries = 4 if method == "GET" else 1
        for k in range(tries):
            time.sleep(self.pause)
            try:
                r = self.http.request(method, DEMO + path, timeout=30, **kw)
            except requests.RequestException as e:
                if k == tries - 1:
                    raise BrokerError(f"{method} {path.split('?')[0]}: {type(e).__name__}") from None
            else:
                if r.status_code < 400:
                    return r
                if k == tries - 1 or (r.status_code < 500 and r.status_code != 429):
                    try:
                        why = r.json().get("errorCode", "")
                    except ValueError:
                        why = ""
                    raise BrokerError(f"{method} {path.split('?')[0]}: {r.status_code} {why}")
            time.sleep(2 ** k)

    def login(self) -> None:
        mail, word = os.environ.get("CAPITAL_EMAIL"), os.environ.get("CAPITAL_PASSWORT")
        if not mail or not word:
            raise BrokerError("CAPITAL_EMAIL oder CAPITAL_PASSWORT fehlt in der Umgebung")
        r = self.call("POST", "/session", json={"identifier": mail.strip(), "password": word.strip(), "encryptedPassword": False})
        self.http.headers.update({"CST": r.headers["CST"], "X-SECURITY-TOKEN": r.headers["X-SECURITY-TOKEN"]})

    def get(self, path: str, **params) -> dict:
        return self.call("GET", path, params=params).json()


def check() -> None:
    c = Capital()
    c.login()
    print("ANGEMELDET")
    for a in c.get("/accounts")["accounts"]:
        print("KONTO", a.get("accountType"), a.get("currency"), a.get("balance"), "aktiv" if a.get("preferred") else "")
    print("EINSTELLUNG", c.get("/accounts/preferences"))
    print("POSITIONEN", [(p["market"]["epic"], p["position"]["direction"], p["position"]["size"]) for p in c.get("/positions")["positions"]])
    coins = [m for m in c.get("/markets")["markets"] if m.get("instrumentType") == "CRYPTOCURRENCIES"]
    print("KRYPTO", len(coins), " ".join(f"{m['epic']}={m.get('bid')}" for m in coins))
    print("BEISPIEL", c.get("/markets/BTCUSD"))


if __name__ == "__main__":
    try:
        {"check": check}[sys.argv[1]]()
    except BrokerError as e:
        raise SystemExit(f"FEHLER: {e}")
