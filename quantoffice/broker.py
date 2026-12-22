"""Demo-Konto bei Capital.com: Das Team handelt dort mit Spielgeld mit.

  python -m quantoffice.broker check        # anmelden, Konto zeigen, geplante Orders nennen, nichts handeln
  python -m quantoffice.broker trade        # Demo-Konto an die Positionen des Teams angleichen

Die Zielpositionen schreibt hourly.py nach office/targets.json, als Anteile am Teamkonto. Hier werden sie halbiert:
Capital.com verlangt für Krypto die Hälfte jeder Position als Sicherheit, das Team setzt aber bis zum Dreifachen ein.
Zitas Zinsgeschäft fehlt, weil es dort keinen Kassamarkt gibt. Coins ohne passenden Markt bleiben weg.
Alle Krypto-Positionen im Demo-Konto gehören dem Team: Was nicht auf seiner Liste steht, wird geschlossen.

Dieses Modul kennt nur die Demo-Adresse. Ein echtes Konto kann es nicht erreichen.
E-Mail und API-Passwort stehen in CAPITAL_EMAIL und CAPITAL_PASSWORT, den API-Schlüssel setzt das Netzwerk der
Cloud-Umgebung selbst in jede Anfrage ein. Nichts davon steht im Code oder wird ausgegeben.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

import requests

TARGETS = Path("office/targets.json")
SHARE = 0.5                 # so viel vom Einsatz des Teams
GROSS_CAP = 1.5             # alle Positionen zusammen höchstens das 1,5-Fache des Demo-Kontos
BAND = 0.10                 # kleinere Abweichungen lohnen keine Order
WIDE = 0.02                 # ist die Spanne zwischen Kauf und Verkauf größer, wird nichts aufgebaut, nur abgebaut
SAME = 0.05                 # weicht der Kurs stärker ab, ist es ein anderer Coin gleichen Namens
MAX_AGE = 90                # Minuten. Ältere Ziele werden nicht mehr gehandelt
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


def targets(o) -> dict:
    """Was das Team JETZT halten will: die Entscheidung zur vollen Stunde nach der letzten fertigen Kerze zählt schon mit."""
    from .account import run_account
    from .pipeline import EXAM
    a, end = o.hours(EXAM)
    b = min(end + 1, len(o.panel.hours))
    desks = o.desks(a, b)
    acc = run_account(desks, o.panel.rows(a, b), o.alloc[a // 24:-(-b // 24)], keep_books=True)
    net = acc.books[-1][[not d.pair for d in desks]].sum(0)
    price = o.panel.close[end - 1]
    at = str((o.panel.hours[end - 1] + 1).astype("datetime64[m]")) + "+00:00"
    return {"at": at, "coins": {s: [round(float(w), 6), float(p)] for s, w, p in zip(o.panel.syms, net, price) if abs(w) > 1e-5}}


def epic(sym: str) -> tuple:
    """1000PEPEUSDT -> (PEPEUSD, 1000)"""
    from .live import spot_name
    name = spot_name(sym)
    return name[:-1], int(sym[:-len(name)] or 1)


def whole(size: float, step: float) -> float:
    """Zur Null hin auf die erlaubte Schrittweite runden."""
    step = Decimal(str(step))
    return float((Decimal(repr(size)) / step).to_integral_value(ROUND_DOWN) * step)


def plan(coins: dict, markets: dict, held: dict, money: float) -> tuple:
    """Orders, um von held nach coins zu kommen. money: Demo-Konto in Dollar, held: {epic: Stück mit Vorzeichen}.
    markets: {epic: {"mid", "open", "min", "step", "max"}}. Ergebnis: ([(epic, Stück jetzt, Stück Ziel)], {coin: Grund})."""
    scale = min(SHARE, GROSS_CAP / max(sum(abs(w) for w, _ in coins.values()), 1e-9))
    want, left, keep = {}, {}, set()
    for sym, (w, price) in coins.items():
        e, pack = epic(sym)
        m = markets.get(e)
        if m is None:
            left[sym] = "kein Markt"
        elif abs(m["mid"] * pack / price - 1) > SAME:
            left[sym] = "Kurs passt nicht"
            keep.add(e)
        else:
            size = whole(w * scale * money / m["mid"], m["step"])
            if abs(size) < m["min"]:
                left[sym] = "zu klein"
            else:
                want[e] = max(-m["max"], min(m["max"], size))
    orders = []
    for e in sorted(set(want) | set(held)):
        now, goal, m = held.get(e, 0.0), want.get(e, 0.0), markets.get(e)
        if m is None or e in keep:
            continue
        if goal < 0 and m.get("long_only"):
            goal, left[e] = 0.0, "dort nur kaufen möglich"
        if m.get("spread", 0) > WIDE and (now * goal <= 0 or abs(goal) > abs(now)):
            if goal:
                left[e] = "Spanne zu groß"
            goal = now if now * goal > 0 else 0.0
        if now == goal:
            continue
        if now * goal > 0 and abs(goal - now) <= max(BAND * max(abs(goal), abs(now)), m["min"]):
            continue
        if not m["open"]:
            left[e] = "Markt zu"
            continue
        orders.append((e, now, goal))
    orders.sort(key=lambda x: abs(x[2]) > abs(x[1]))        # erst abbauen, dann aufbauen: So reicht die Sicherheit
    return orders, left


class Desk:
    """Das Demo-Konto mit allem, was plan() braucht."""

    def __init__(self, c: Capital):
        self.c, self.coins = c, {}
        self.markets: dict = {}

    def account(self) -> dict:
        return next(a for a in self.c.get("/accounts")["accounts"] if a["preferred"])

    def dollars(self) -> float:
        a = self.account()
        if a["currency"] == "USD":
            return float(a["balance"]["balance"])
        s = self.c.get(f"/markets/{a['currency']}USD")["snapshot"]
        return float(a["balance"]["balance"]) * (s["bid"] + s["offer"]) / 2

    def crypto(self) -> set:
        return {m["epic"] for m in self.c.get("/markets")["markets"] if m.get("instrumentType") == "CRYPTOCURRENCIES"}

    def deals(self, crypto: set) -> dict:
        out: dict = {}
        for p in self.c.get("/positions")["positions"]:
            if p["market"]["epic"] in crypto:
                size = p["position"]["size"] * (1 if p["position"]["direction"] == "BUY" else -1)
                out.setdefault(p["market"]["epic"], []).append((p["position"]["dealId"], size))
        return out

    def report(self, crypto: set, done: list) -> dict:
        """Alles, was das Büro über das Demo-Konto zeigt."""
        a, held = self.account(), []
        for p in self.c.get("/positions")["positions"]:
            m, q = p["market"], p["position"]
            if m["epic"] in crypto:
                long = q["direction"] == "BUY"
                held.append([m["epic"], q["size"] * (1 if long else -1), q["level"], m["bid"] if long else m["offer"], round(q.get("upl") or 0, 2)])
        return {"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "currency": a["currency"], "balance": a["balance"]["balance"],
                "deposit": a["balance"]["deposit"], "profit": a["balance"]["profitLoss"], "positions": held, "orders": done, "log": self.history(crypto)}

    def history(self, crypto: set, days: int = 7) -> list:
        """Ausgeführte Orders der letzten Tage laut Capital.com. Die Börse gibt höchstens einen Tag je Abfrage heraus."""
        out, now = [], datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
        try:
            for k in range(days):
                got = self.c.get("/history/activity", detailed="true", **{"from": (now - timedelta(days=k + 1)).isoformat(), "to": (now - timedelta(days=k)).isoformat()})
                for x in got.get("activities", []):
                    d = x.get("details") or {}
                    if x.get("epic") in crypto and x.get("status") in ("ACCEPTED", "EXECUTED") and d.get("size") and d.get("direction") and d.get("level"):
                        out.append([(x.get("dateUTC") or x["date"])[:16] + "Z", x["epic"], d["size"] * (1 if d["direction"] == "BUY" else -1), d["level"]])
        except (BrokerError, KeyError, TypeError) as e:         # Die Liste ist nur zum Anschauen und darf den Handel nie stören
            print(f"Verlauf nicht lesbar: {type(e).__name__} {e}")
        return sorted(out, reverse=True)[:200]

    def details(self, epics: list) -> dict:
        out = {}
        for k in range(0, len(epics), 40):
            for d in self.c.get("/markets", epics=",".join(epics[k:k + 40]))["marketDetails"]:
                r, s = d["dealingRules"], d["snapshot"]
                if s.get("bid") and s.get("offer"):
                    out[d["instrument"]["epic"]] = {
                        "mid": (s["bid"] + s["offer"]) / 2, "spread": s["offer"] / s["bid"] - 1, "open": s["marketStatus"] == "TRADEABLE",
                        "long_only": "LONG_ONLY" in (s.get("marketModes") or []),
                        "min": r["minDealSize"]["value"], "step": r["minSizeIncrement"]["value"], "max": r["maxDealSize"]["value"]}
        return out

    def confirm(self, r) -> None:
        d = self.c.get(f"/confirms/{r.json()['dealReference']}")
        if d.get("dealStatus") != "ACCEPTED":
            raise BrokerError(f"abgelehnt: {d.get('rejectReason') or d.get('reason') or d.get('dealStatus')}")

    def order(self, e: str, now: float, goal: float, deals: list) -> None:
        """Von now nach goal. Schließen und Drehen über die offenen Positionen selbst, alles andere als Differenz."""
        if now * goal <= 0:
            for deal, _ in deals:
                self.confirm(self.c.call("DELETE", f"/positions/{deal}"))
            now = 0.0
        diff = float(Decimal(repr(goal)) - Decimal(repr(now)))
        if diff:
            try:
                self.confirm(self.c.call("POST", "/positions", json={"epic": e, "direction": "BUY" if diff > 0 else "SELL", "size": abs(diff)}))
            except BrokerError as x:
                if "LONG_ONLY" not in str(x) or not now > goal > 0:
                    raise
                self.order(e, now, 0.0, deals)          # Teilverkauf nicht erlaubt: ganz schließen und kleiner neu kaufen
                self.order(e, 0.0, goal, [])


def total(deals: dict) -> dict:
    return {e: float(sum(Decimal(repr(s)) for _, s in x)) for e, x in deals.items()}


def read_targets(now: datetime | None = None) -> dict:
    if not TARGETS.exists():
        raise BrokerError(f"{TARGETS} fehlt, erst python -m quantoffice.hourly")
    t = json.loads(TARGETS.read_text(encoding="utf-8"))
    age = ((now or datetime.now(timezone.utc)) - datetime.fromisoformat(t["at"])).total_seconds() / 60
    if not -5 <= age <= MAX_AGE:
        raise BrokerError(f"Die Ziele sind {age:.0f} Minuten alt, gehandelt wird nur bis {MAX_AGE} Minuten")
    return t["coins"]


def show(demo: dict) -> None:
    """Den Stand in die fertige Seite schreiben, falls hourly.py sie gebaut hat."""
    from . import hourly
    file = hourly.SITE / "data.json"
    if file.exists():
        hourly.site({**json.loads(file.read_text(encoding="utf-8")), "demo": demo})


def main(trade: bool, c: Capital | None = None) -> int:
    coins = read_targets()
    c = c or Capital()
    c.login()
    if c.get("/accounts/preferences").get("hedgingMode"):
        raise BrokerError("Hedging ist im Demo-Konto eingeschaltet. Bitte ausschalten, sonst laufen Gegenpositionen nebeneinander")
    desk = Desk(c)
    crypto = desk.crypto()
    deals = desk.deals(crypto)
    money = desk.dollars()
    markets = desk.details(sorted(({epic(s)[0] for s in coins} & crypto) | set(deals)))
    orders, left = plan(coins, markets, total(deals), money)
    print(f"ZIELE {len(coins)} Coins, ausgelassen: " + (", ".join(f"{s} ({w})" for s, w in left.items()) or "keiner"))
    bad, done = 0, []
    for e, now, goal in orders:
        line = f"{e}: {now:g} -> {goal:g} (rund {abs(goal - now) * markets[e]['mid']:.0f} $, Spanne {100 * markets[e]['spread']:.2f} %)"
        if not trade:
            print("PLAN", line)
            continue
        try:
            desk.order(e, now, goal, deals.get(e, []))
            done.append([e, now, goal, round(markets[e]["mid"], 10), ""])
            print("ORDER", line)
        except BrokerError as x:                  # Der nächste Lauf liest die Positionen neu und versucht es wieder
            bad += 1
            done.append([e, now, goal, round(markets[e]["mid"], 10), str(x)])
            print("GESCHEITERT", line, x)
    after, a = total(desk.deals(crypto)), desk.account()
    gross = sum(abs(s) * markets[e]["mid"] for e, s in after.items() if e in markets) / money
    print(f"DEMO {'gehandelt' if trade else 'nur geprüft'}: Konto {a['balance']['balance']:.2f} {a['currency']} (offener Gewinn {a['balance']['profitLoss']:+.2f}), "
          f"{len(orders) - bad if trade else 0} Orders ausgeführt, {bad} gescheitert, {len(after)} offene Positionen, Einsatz {gross:.2f}-fach")
    if trade:
        show(desk.report(crypto, done))
    return bad


if __name__ == "__main__":
    try:
        main({"check": False, "trade": True}[sys.argv[1]])
    except BrokerError as e:
        raise SystemExit(f"DEMO FEHLER: {e}")
