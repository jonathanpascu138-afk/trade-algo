"""Alles, was die Figuren sagen: ihre Regeln in Alltagssprache und die Begründung zu jedem Trade.

Die Begründungen sind keine erfundenen Sprüche. Sie nennen den Messwert, der die Position ausgelöst hat,
gelesen aus denselben Daten, mit denen die Figur entschieden hat.
"""
from __future__ import annotations

import numpy as np

from .panel import Takt
from .signals import btc_col, change, coin_vol, ewm, lag, rank, rolling_max, rolling_sum
from .workers import (buyer_share, calm_bought, cheap_buyers, crowdedness, features, learn, own_move, quiet_trend, session_share,
                      supported_trend, three_votes, unnoticed_buyers, wildness)

RULES = {
    "trend": [
        "Mira prüft jeden der 40 meistgehandelten Coins einzeln: Steht er am oberen oder am unteren Ende der Spanne der letzten 10 bis 120 Tage? Wie stark ist er gestiegen, gemessen an seiner üblichen Schwankung?",
        "Aufwärtstrend: kaufen. Abwärtstrend: leerverkaufen. Die Hälfte ihrer Varianten kauft nur.",
        "Ruhige Coins bekommen mehr Geld, wilde weniger. So riskiert sie mit jedem etwa gleich viel.",
        "Sie steigt aus, wenn der Trend bricht, zum Beispiel wenn der Kurs unter die Mitte seiner Spanne fällt."],
    "ausbruch": [
        "Bruno kauft, wenn ein Coin über sein Hoch der letzten 3 bis 20 Tage steigt. Die Hälfte seiner Varianten verlangt dazu das 1,5-fache Volumen.",
        "Fällt ein Coin unter sein Tief, verkauft ein Teil der Varianten leer.",
        "Der Stopp wandert mit: 2 bis 5 übliche Tagesschwankungen Abstand zum besten Kurs.",
        "Er handelt sofort zum Marktpreis. Ausbrüche warten nicht."],
    "wallstreet": [
        "Viktor lässt für Bitcoin und Ethereum abstimmen. Die erste Stimme zählt doppelt: Steht der Coin höher als vor 30, 60 oder 90 Tagen?",
        "Zweite Stimme: Liegt der S&P 500 über seinem Durchschnitt der letzten 50 bis 200 Tage?",
        "Dritte Stimme: Greifen eilige Käufer öfter zu als sonst?",
        "Sind alle dafür, kauft er voll. Sind alle dagegen, verkauft er voll leer. Dazwischen handelt er kleiner oder gar nicht."],
    "rotation": [
        "Romy misst, was ein Coin aus eigener Kraft schafft. Den Teil, den Bitcoin vorgibt, rechnet sie heraus.",
        "Dann schaut sie auf die Masse: Bei welchem Anteil der Konten läuft schon eine Wette auf steigende Kurse?",
        "Sie kauft, was steigt und noch wenig beachtet ist. Was fällt und trotzdem beliebt ist, verkauft sie leer.",
        "Mit Bitcoin gleicht sie die Marktrichtung aus. Positionen baut sie über 3 bis 14 Tage um."],
    "momentum": [
        "Kenji misst für jeden Coin den Trend der letzten 14 bis 90 Tage aus eigener Kraft, also ohne Bitcoins Einfluss.",
        "Dazu prüft er, ob echte Käufer dahinterstehen: Wie viel Prozent des Umsatzes kam von eiligen Käufern?",
        "Beides zusammen ergibt die Rangliste. Das obere Ende kauft er, das untere verkauft er leer.",
        "Mit Bitcoin gleicht er die Marktrichtung aus. Positionen baut er über 3 bis 14 Tage um."],
    "funding": [
        "Bei Perps zahlen je nach Andrang die Käufer an die Leerverkäufer oder umgekehrt. Dieser Zins heißt Funding.",
        "Frieda ordnet die Coins nach dem Funding der letzten 3 bis 30 Tage.",
        "Wo Käufer viel zahlen, verkauft sie leer und kassiert. Wo Leerverkäufer zahlen, kauft sie.",
        "Gegen die Marktrichtung sichert sie sich mit Bitcoin ab."],
    "zins": [
        "Zita sucht unter den 20 größten Coins nach hohem Funding. Ab 10 bis 20 % Zins im Jahr steigt sie ein.",
        "Sie kauft den echten Coin und verkauft gleich viel davon als Perp leer. Steigt oder fällt der Kurs, gleicht sich das aus.",
        "Übrig bleibt der Zins. Fällt er unter 0 bis 3 % im Jahr, steigt sie aus.",
        "Weil sie kaum Kursrisiko hat, bekommt sie einen eigenen Topf: höchstens die Hälfte des Kontos."],
    "masse": [
        "Binance veröffentlicht laufend, wie viele Konten bei jedem Coin auf steigende und wie viele auf fallende Kurse setzen.",
        "Gustav ordnet die Coins danach. Wo besonders viele long sind, verkauft er leer. Die unbeliebten kauft er.",
        "Mit Bitcoin gleicht er die Marktrichtung aus.",
        "Die Daten gibt es erst seit Ende 2020. Deshalb durfte er ein Jahr später anfangen als die anderen, 2023."],
    "wetten": [
        "Dora zählt, wie viel Geld in offenen Wetten auf einen Coin steckt, und teilt es durch den üblichen Umsatz.",
        "Dann vergleicht sie mit dem Schnitt der letzten 30 bis 90 Tage: Ist es voller als sonst?",
        "Überlaufene Coins verkauft sie leer, vernachlässigte kauft sie. Mit Bitcoin sichert sie sich ab.",
        "Wie Gustav startete sie erst 2023, weil die Daten vorher fehlen."],
    "ki": [
        "Jeder Coin bekommt jeden Tag 34 Merkmale, jeweils als Platz in der Rangliste: Trends, Funding, Umsatz, Kaufdruck, Stimmung, Alter und mehr.",
        "Alle 30 Tage lernt das Modell neu, welche Merkmale zuletzt gute von schlechten Coins getrennt haben. Es übt nur mit Beispielen, deren Ausgang schon feststeht.",
        "Daraus entsteht für jeden Coin eine Note. Ada kauft die besten 20 bis 35 % und verkauft die schlechtesten leer.",
        "Getestet hat sie auch kompliziertere Modelle (Entscheidungsbäume). Die waren nicht besser."],
    "doppel": [
        "Pia prüft jeden Coin doppelt. Erstens: Wie viel Prozent des Umsatzes der letzten 7 bis 60 Tage kam von eiligen Käufern?",
        "Zweitens: Wie hoch ist der Zins für Hebel-Wetten (Funding)? Ist er hoch, sind die Käufe oft nur Zockerei.",
        "Viele Käufer bei niedrigem Zins: kaufen. Wenige Käufer bei hohem Zins: leerverkaufen.",
        "Mit Bitcoin gleicht sie die Marktrichtung aus. Sie ist neu im Team und sitzt auf dem Platz von Noah."],
    "schnaeppchen": [
        "Jonas sucht Coins, die eilig gekauft werden, obwohl ihr Kurs noch nicht gestiegen ist.",
        "Dafür vergleicht er zwei Ranglisten der letzten 7 bis 60 Tage: Anteil der eiligen Käufer und Kursbewegung aus eigener Kraft.",
        "Viele Käufer und schwacher Kurs: kaufen. Wenige Käufer und starker Kurs: leerverkaufen.",
        "Mit Bitcoin gleicht er die Marktrichtung aus. Er ist neu im Team und sitzt auf dem Platz von Theo."],
    "ruhe": [
        "Carla misst, wie wild ein Coin ist: Wie stark schwankt er aus eigenem Antrieb, also ohne Bitcoins Einfluss? Sie schaut 30 bis 180 Tage zurück.",
        "Dann prüft sie, wie viel Prozent des Umsatzes im letzten Monat von eiligen Käufern kam.",
        "Ruhige Coins mit vielen Käufern kauft sie. Wilde mit wenigen Käufern verkauft sie leer.",
        "Mit Bitcoin gleicht sie die Marktrichtung aus. Positionen baut sie über 3 bis 14 Tage um."],
    "umkehr": [
        "Bei jedem Handel hat es eine Seite eilig. Binance zeigt, ob das der Käufer oder der Verkäufer war.",
        "Olga rechnet für jeden Coin aus, wie viel Prozent des Umsatzes der letzten 7 bis 60 Tage von eiligen Käufern kam.",
        "Wo der Anteil hoch ist, kauft sie. Wo er niedrig ist, verkauft sie leer. Mit Bitcoin gleicht sie die Marktrichtung aus.",
        "Früher wettete sie gegen starke Bewegungen, handelte dreimal am Tag und verlor mit jeder Variante. Jetzt entscheidet sie einmal am Tag und baut langsam um."],
    "uhrzeit": [
        "Nils zählt nur acht Stunden des Tages: ab 12, 14 oder 16 Uhr UTC. Dann ist in Amerika Handelszeit.",
        "Für diese Stunden rechnet er aus, wie viel Prozent des Umsatzes von eiligen Käufern kam, über 14 bis 60 Tage.",
        "Wo der Anteil am höchsten ist, kauft er. Wo er am niedrigsten ist, verkauft er leer. Mit Bitcoin gleicht er die Marktrichtung aus.",
        "Er entscheidet einmal am Tag und baut langsam um. Das spart Gebühren."],
}

VALUES = {
    ("form", "kanal"): "Lage in der Spanne", ("form", "rendite"): "Kursanstieg",
    ("seite", "beide"): "long und short", ("seite", "long"): "nur long",
    ("volumen", 0): "egal", ("volumen", 1.5): "1,5-fach",
    ("ab", 12): "12 Uhr UTC", ("ab", 14): "14 Uhr UTC", ("ab", 16): "16 Uhr UTC",
    ("wer", "alle"): "alle Konten", ("wer", "top"): "nur große Konten", ("gedaechtnis", 3000): "alles",
    ("strenge", 1): "normal",
}
AS_PERCENT = {"anteil", "ein", "aus"}


def number(x: float, digits: int = 0, sign: bool = False) -> str:
    """Deutsche Schreibweise: 1.234,5 und echtes Minuszeichen."""
    s = f"{abs(x):,.{digits}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    zero = float(f"{abs(x):.{digits}f}") == 0
    return ("−" if x < 0 and not zero else "+" if sign and not zero else "") + s


def percent(x: float, digits: int = 0, sign: bool = True) -> str:
    return number(100 * x, digits, sign) + " %"


def feature(name: str) -> str:
    return name.replace(" 1 Tage", " 1 Tag")


def setting(name: str, value) -> str:
    """Eine Einstellung so, wie man sie sagen würde."""
    if (name, value) in VALUES:
        return VALUES[(name, value)]
    if name in AS_PERCENT:
        return percent(value, sign=False)
    return value if isinstance(value, str) else number(value, 0 if float(value).is_integer() else len(str(value).split(".")[1]))


HEDGE = "Absicherung: gleicht die Richtung des Gesamtmarkts aus"
HEDGED = {"rotation", "momentum", "funding", "masse", "wetten", "ki", "doppel", "schnaeppchen", "ruhe", "umkehr", "uhrzeit"}


def reasons(key: str, t: Takt):
    """Gibt eine Funktion (Entscheidung k, Coin j, Richtung) -> Begründung zurück."""
    live, v, btc, day = t.tradable, coin_vol(t), btc_col(t), t.per_day

    def place(score, k, j):
        """Platz in der Rangliste, 1 = ganz oben."""
        ok = live[k] & np.isfinite(score[k])
        return f"Platz {int((score[k][ok] > score[k, j]).sum()) + 1} von {int(ok.sum())}" if ok[j] else "nicht mehr in der Rangliste"

    def clearest(moves, k, j, s):
        """Der Zeitraum, der am deutlichsten für diese Richtung spricht. Die Figur mischt mehrere Zeiträume."""
        return max(moves, key=lambda n: np.nan_to_num(s * moves[n][k, j] / np.sqrt(n), nan=-np.inf))

    def strongest(spot, k, j, s):
        """Die Messung, die am deutlichsten für diese Richtung spricht. Die Figur mischt mehrere Messungen."""
        return max(spot, key=lambda q: np.nan_to_num(s * spot[q][k, j], nan=-1.0))

    if key == "trend":
        r = {n: change(t, n) for n in (10, 20, 30, 45, 60, 90)}

        def why(k, j, s):
            n = clearest(r, k, j, s)
            if s * r[n][k, j] <= 0:                    # Kurs hat gerade gedreht, der Ausstieg folgt erst noch
                return f"{'Aufwärtstrend' if s > 0 else 'Abwärtstrend'}, zuletzt schwächer"
            return f"{percent(r[n][k, j])} in {n} Tagen, {'Aufwärtstrend' if s > 0 else 'Abwärtstrend'}"
        return why

    if key == "ausbruch":
        hi = {n: lag(rolling_max(np.nan_to_num(t.high, nan=-np.inf), n * day), 1) for n in (20, 10, 5, 3)}
        lo = {n: lag(-rolling_max(np.nan_to_num(-t.low, nan=-np.inf), n * day), 1) for n in (20, 10, 5, 3)}
        with np.errstate(invalid="ignore", divide="ignore"):
            extra = rolling_sum(t.qvol, day) / (rolling_sum(t.qvol, 20 * day) / 20)

        def why(k, j, s):
            for n in (20, 10, 5, 3):
                if (s > 0 and t.close[k, j] > hi[n][k, j]) or (s < 0 and t.close[k, j] < lo[n][k, j]):
                    return f"Neues {n}-Tage-{'Hoch' if s > 0 else 'Tief'}, Volumen {number(extra[k, j], 1)}-fach"
            return f"Der Ausbruch nach {'oben' if s > 0 else 'unten'} läuft weiter"
        return why

    if key == "wallstreet":
        spx, i = t.wall_street("SPX")
        looks = [(n, d) for n in (50, 100, 200) for d in (30, 60, 90)]
        votes = {q: three_votes(t, *q, 14) for q in looks}

        def why(k, j, s):
            def score(q):
                cols, *yes = votes[q]
                return sum(w * (1 if v[k, cols.index(j)] else -1) for w, v in zip((2, 1, 1), yes))
            q = max(looks, key=lambda q: s * score(q))
            cols, up, good, keen = votes[q]
            c = cols.index(j)
            return (f"Trend über {q[1]} Tage {'aufwärts' if up[k, c] else 'abwärts'}, S&P 500 {'über' if good[k, c] else 'unter'} dem {q[0]}-Tage-Schnitt, "
                    f"{'mehr' if keen[k, c] else 'weniger'} eilige Käufer als üblich")
        return why

    mixed = {"rotation": (quiet_trend, (14, 30, 60, 90)), "momentum": (supported_trend, (14, 30, 60, 90)), "doppel": (cheap_buyers, (7, 14, 30, 60)),
             "schnaeppchen": (unnoticed_buyers, (7, 14, 30, 60)), "ruhe": (calm_bought, (30, 60, 90, 180))}
    if key in mixed:
        fn, spans = mixed[key]
        score = {n: fn(t, n) for n in spans}
        spot = {n: rank(x, live & np.isfinite(v)) for n, x in score.items()}
        moved = {n: np.expm1(np.nan_to_num(rolling_sum(own_move(t), n * day))) for n in spans}
        year = {n: np.nan_to_num(rolling_sum(t.funding_seen, n * day)) / n * 365 for n in spans}
        if key == "rotation":
            crowd = ewm(np.log(t.crowd["accounts"]), 3 * day)

        def why(k, j, s):
            if j == btc:
                return HEDGE
            n = strongest(spot, k, j, s)
            own = percent(moved[n][k, j])
            keen = percent(np.nan_to_num(buyer_share(t, 30 if key == "ruhe" else n)[k, j]), 1, False)
            if key == "rotation":
                x = np.exp(crowd[k, j])
                text = f"{own} aus eigener Kraft in {n} Tagen, {percent(x / (1 + x), 0, False)} der Konten sind long"
            elif key == "doppel":
                text = f"{keen} eilige Käufer in {n} Tagen, Zins {percent(year[n][k, j], 0, False)} pro Jahr"
            elif key == "ruhe":
                text = f"Schwankt aus eigenem Antrieb {percent(np.nan_to_num(wildness(t, n)[k, j]) / np.sqrt(n), 1, False)} am Tag, {keen} eilige Käufer"
            else:
                text = f"{own} aus eigener Kraft in {n} Tagen, {keen} eilige Käufer"
            return f"{text}, {place(score[n], k, j)}"
        return why

    if key == "funding":
        year = {n: rolling_sum(t.funding_seen, n * day) / n * 365 for n in (3, 7, 14, 30)}
        spot = {n: rank(y, live) for n, y in year.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            n = strongest(spot, k, j, -s)
            y = year[n]
            return (f"{'Käufer zahlen' if y[k, j] > 0 else 'Leerverkäufer zahlen'} {percent(abs(y[k, j]), 0, False)} Zins pro Jahr "
                    f"(Schnitt aus {n} Tagen), {place(y, k, j)}")
        return why

    if key == "zins":
        year = {n: rolling_sum(t.funding_seen, n * day) / n * 365 for n in (14, 30)}

        def why(k, j, s):
            n = max(year, key=lambda n: np.nan_to_num(year[n][k, j], nan=-1.0))
            if year[n][k, j] <= 0.10:                  # Einstieg liegt vor dem Prüfungsjahr, die Position lief weiter
                return f"Schon 2025 eingestiegen, Zins zuletzt {percent(year[n][k, j], 0, False)} pro Jahr"
            return f"Zins {percent(year[n][k, j], 0, False)} pro Jahr, Schnitt der letzten {n} Tage"
        return why

    if key == "masse":
        ratio = {(who, n): ewm(np.log(t.crowd[who]), n / 2 * day) for who in ("accounts", "top_accounts") for n in (1, 3, 7, 14)}
        spot = {q: rank(x, live) for q, x in ratio.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            q = strongest(spot, k, j, -s)
            x = np.exp(ratio[q][k, j])
            return f"{percent(x / (1 + x), 0, False)} der {'Konten' if q[0] == 'accounts' else 'größten Konten'} sind long, {place(ratio[q], k, j)}"
        return why

    if key == "wetten":
        x = crowdedness(t)
        more = {(n, m): ewm(x - ewm(x, m * day), n / 2 * day) for n in (1, 3, 7, 14) for m in (30, 60, 90)}
        spot = {q: rank(y, live) for q, y in more.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            q = strongest(spot, k, j, -s)
            return f"Offene Wetten {number(np.exp(more[q][k, j]), 1)}-mal so hoch wie üblich, {place(more[q], k, j)}"
        return why

    if key == "ki":
        names, X, _ = features(t)
        score, weights = learn(t, 7, 730, 1)
        starts = np.array([k0 for k0, _ in weights])

        def why(k, j, s):
            if j == btc:
                return HEDGE
            w = weights[max(int(np.searchsorted(starts, k, side="right")) - 1, 0)][1]
            push = X[k, j] * w * s
            best = [names[f] for f in np.argsort(-push)[:2]]
            return f"Note: {place(score, k, j)}, vor allem wegen „{feature(best[0])}“ und „{feature(best[1])}“"
        return why

    if key == "umkehr":
        share = {n: buyer_share(t, n) for n in (7, 14, 30, 60)}
        spot = {n: rank(x, live) for n, x in share.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            n = strongest(spot, k, j, s)
            return f"{percent(share[n][k, j], 1, False)} des Umsatzes in {n} Tagen kam von eiligen Käufern, {place(share[n], k, j)}"
        return why

    if key == "uhrzeit":
        share = {(first, n): session_share(t, first, n) for first in (12, 14, 16) for n in (14, 30, 60)}
        spot = {q: rank(x, live & np.isfinite(v)) for q, x in share.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            q = strongest(spot, k, j, s)
            return f"{percent(share[q][k, j], 1, False)} des Umsatzes zur US-Handelszeit kam in {q[1]} Tagen von eiligen Käufern, {place(share[q], k, j)}"
        return why

    raise KeyError(key)
