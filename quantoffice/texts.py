"""Alles, was die Figuren sagen: ihre Regeln in Alltagssprache und die Begründung zu jedem Trade.

Die Begründungen sind keine erfundenen Sprüche. Sie nennen den Messwert, der die Position ausgelöst hat,
gelesen aus denselben Daten, mit denen die Figur entschieden hat.
"""
from __future__ import annotations

import numpy as np

from .panel import Takt
from .signals import beta_to_btc, btc_col, change, coin_vol, ewm, lag, log_returns, rank, rolling_max, rolling_sum
from .workers import crowdedness, features, hours_only, learn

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
    "absturz": [
        "Theo wartet, bis ein Coin in 2 bis 5 Tagen ungewöhnlich stark fällt: mindestens das 2- bis 3-Fache seiner üblichen Schwankung.",
        "Dann kauft er sofort. Ein Teil der Varianten kauft nur, wenn der Coin oder Bitcoin in den letzten 60 Tagen gestiegen ist.",
        "Nach 1 bis 5 Tagen verkauft er wieder, egal wie es steht.",
        "Wilde Coins kauft er kleiner. Meistens steckt nur wenig Geld in seinen Trades. Dann wartet er auf den nächsten Absturz."],
    "wallstreet": [
        "Viktor schaut nach Börsenschluss in New York auf den S&P 500: Liegt er über seinem Durchschnitt der letzten 50 bis 200 Tage?",
        "Dann prüft er die Angst: Ist der VIX für einen Monat niedriger als der für drei Monate, gibt es keine akute Panik. Ein Drittel der Varianten lässt diese Prüfung weg.",
        "Passt beides, kauft er Bitcoin und Ethereum. Ein Teil der Varianten verlangt zusätzlich, dass der Coin selbst steigt.",
        "Passt es nicht, hält er Bargeld."],
    "rotation": [
        "Romy vergleicht jeden Coin mit Bitcoin statt mit dem Dollar.",
        "Sie kauft, was in den letzten 10 bis 90 Tagen besser lief als Bitcoin, und verkauft leer, was schlechter lief.",
        "Mit einer Gegenposition in Bitcoin gleicht sie die Richtung des Gesamtmarkts aus.",
        "Sie baut ihre Positionen über 3 bis 14 Tage um. Das spart Gebühren."],
    "momentum": [
        "Kenji ordnet die 40 meistgehandelten Coins nach ihrem Anstieg der letzten 14 bis 90 Tage, geteilt durch ihre Schwankung.",
        "Er kauft das obere Ende der Rangliste und verkauft das untere leer.",
        "Eine Gegenposition in Bitcoin sorgt dafür, dass nur der Unterschied zwischen den Coins zählt.",
        "Positionen baut er über 3 bis 14 Tage um."],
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
        "Jeder Coin bekommt jeden Tag 26 Merkmale, jeweils als Platz in der Rangliste: Trends, Funding, Umsatz, Kaufdruck, Stimmung, Alter und mehr.",
        "Alle 30 Tage lernt das Modell neu, welche Merkmale zuletzt gute von schlechten Coins getrennt haben. Es übt nur mit Beispielen, deren Ausgang schon feststeht.",
        "Daraus entsteht für jeden Coin eine Note. Ada kauft die besten 20 bis 35 % und verkauft die schlechtesten leer.",
        "Getestet hat sie auch kompliziertere Modelle (Entscheidungsbäume). Die waren nicht besser."],
    "neulinge": [
        "Noah schaut auf das Alter: Wie lange ist der Coin schon an der Börse?",
        "Er verkauft frisch gelistete Coins leer und kauft dafür solche, die mindestens ein Jahr dabei sind.",
        "Je nach Variante gilt ein Coin 120 bis 365 Tage lang als Neuling.",
        "Gibt es unter den 40 Coins weniger als fünf Neulinge, wartet er. Sonst hinge zu viel an einem einzelnen Coin."],
    "ruhe": [
        "Carla misst, wie wild ein Coin ist: Wie stark schwankt er aus eigenem Antrieb, also ohne Bitcoins Einfluss? Und wie weit liegen Tageshoch und Tagestief auseinander?",
        "Sie schaut 60 bis 180 Tage zurück. Die ruhigen kauft sie, die wilden verkauft sie leer.",
        "Mit Bitcoin gleicht sie die Marktrichtung aus.",
        "Positionen baut sie langsam über 7 bis 14 Tage um."],
    "umkehr": [
        "Bei jedem Handel hat es eine Seite eilig. Binance zeigt, ob das der Käufer oder der Verkäufer war.",
        "Olga rechnet für jeden Coin aus, wie viel Prozent des Umsatzes der letzten 7 bis 60 Tage von eiligen Käufern kam.",
        "Wo der Anteil hoch ist, kauft sie. Wo er niedrig ist, verkauft sie leer. Mit Bitcoin gleicht sie die Marktrichtung aus.",
        "Früher wettete sie gegen starke Bewegungen, handelte dreimal am Tag und verlor mit jeder Variante. Jetzt entscheidet sie einmal am Tag und baut langsam um."],
    "uhrzeit": [
        "Nils zählt nur, was ein Coin in acht Stunden des Tages macht: ab 12, 14 oder 16 Uhr UTC. Dann ist in Amerika Handelszeit.",
        "Er ordnet die Coins nach ihrer Bewegung in diesen Stunden über 14 bis 90 Tage, geteilt durch ihre Schwankung.",
        "Die stärksten kauft er, die schwächsten verkauft er leer. Mit Bitcoin gleicht er die Marktrichtung aus.",
        "Früher kaufte und verkaufte er jede Stunde. Die Gebühren haben alles aufgefressen. Jetzt entscheidet er einmal am Tag."],
}

VALUES = {
    ("form", "kanal"): "Lage in der Spanne", ("form", "rendite"): "Kursanstieg",
    ("seite", "beide"): "long und short", ("seite", "long"): "nur long",
    ("volumen", 0): "egal", ("volumen", 1.5): "1,5-fach",
    ("filter", "ohne"): "ohne", ("filter", "coin"): "Coin steigt seit 60 Tagen", ("filter", "btc"): "Bitcoin steigt seit 60 Tagen",
    ("vix", 9.0): "ohne", ("trend", 0): "ohne", ("coins", "BTCUSDT"): "nur Bitcoin", ("coins", "BTCUSDT+ETHUSDT"): "Bitcoin und Ethereum",
    ("neigung", 1): "voll", ("neigung", 0.5): "halb", ("neigung", 0): "keine", ("auslassen", 0): "keine", ("auslassen", 1): "1",
    ("mass", "eigen"): "eigene Schwankung", ("mass", "spanne"): "Tagesspanne", ("ab", 12): "12 Uhr UTC", ("ab", 14): "14 Uhr UTC", ("ab", 16): "16 Uhr UTC",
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
HEDGED = {"rotation", "momentum", "funding", "masse", "wetten", "ki", "neulinge", "ruhe", "umkehr", "uhrzeit"}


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

    if key == "absturz":
        z = {n: change(t, n) / (lag(v, n * day) * np.sqrt(n)) for n in (2, 3, 5)}
        r = {n: change(t, n) for n in z}

        def why(k, j, s):
            for back in range(0, 5 * day):             # der Absturz kann ein paar Entscheidungen her sein
                n = min(z, key=lambda m: np.nan_to_num(z[m][k - back, j]))
                if z[n][k - back, j] < -2:
                    return f"{percent(r[n][k - back, j])} in {n} {'Tag' if n == 1 else 'Tagen'}, das {number(-z[n][k - back, j], 1)}-Fache des Üblichen"
            return "Erholung nach einem Absturz"
        return why

    if key == "wallstreet":
        (spx, i), (v1, a), (v3, b) = t.wall_street("SPX"), t.wall_street("VIX"), t.wall_street("VIX3M")

        def why(k, j, s):
            n, gap = max(((n, spx[i[k]] / spx[i[k] - n + 1:i[k] + 1].mean() - 1) for n in (50, 100, 200)), key=lambda x: x[1])
            return (f"S&P 500 {percent(abs(gap), 1, False)} {'über' if gap > 0 else 'unter'} dem {n}-Tage-Schnitt, "
                    f"VIX/VIX3M bei {number(v1[a[k]] / v3[b[k]], 2)}")
        return why

    if key == "rotation":
        r = {n: (1 + c) / (1 + c[:, [btc]]) - 1 for n, c in ((n, change(t, n)) for n in (10, 20, 30, 45, 60, 90))}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            n = clearest(r, k, j, s)
            return f"{percent(r[n][k, j])} gegen Bitcoin in {n} Tagen"
        return why

    if key == "momentum":
        r = {n: change(t, n) for n in (14, 21, 30, 45, 60, 90)}
        spot = {n: rank(c / v, live & np.isfinite(v)) for n, c in r.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            n = strongest(spot, k, j, s)
            return f"{percent(r[n][k, j])} in {n} Tagen, {place(r[n] / v, k, j)}"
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

    if key == "neulinge":
        age = np.cumsum(np.isfinite(t.close), 0) / day

        def why(k, j, s):
            if j == btc:
                return HEDGE
            return f"Seit {number(age[k, j])} Tagen an der Börse"
        return why

    if key == "ruhe":
        lr = np.nan_to_num(log_returns(t))
        own = (lr - beta_to_btc(t) * lr[:, [btc]]) ** 2
        with np.errstate(invalid="ignore", divide="ignore"):
            span = np.nan_to_num(np.log(t.high / t.low))
        look = {("eigen", n): np.sqrt(rolling_sum(own, n * day) / n) for n in (60, 90, 180)}
        look.update({("spanne", n): rolling_sum(span, n * day) / n for n in (60, 90, 180)})
        spot = {q: rank(x, live) for q, x in look.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            q = strongest(spot, k, j, -s)
            what = "Schwankt aus eigenem Antrieb" if q[0] == "eigen" else "Tageshoch und Tagestief liegen im Schnitt"
            return f"{what} {percent(look[q][k, j], 1, False)} {'am Tag' if q[0] == 'eigen' else 'auseinander'}, {place(look[q], k, j)}"
        return why

    if key == "umkehr":
        share = {n: rolling_sum(t.tbuy, n * day) / np.maximum(rolling_sum(t.qvol, n * day), 1) for n in (7, 14, 30, 60)}
        spot = {n: rank(x, live) for n, x in share.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            n = strongest(spot, k, j, s)
            return f"{percent(share[n][k, j], 1, False)} des Umsatzes in {n} Tagen kam von eiligen Käufern, {place(share[n], k, j)}"
        return why

    if key == "uhrzeit":
        move = {}
        for first in (12, 14, 16):
            c = hours_only(t, first)
            move.update({(first, n): c[t.t] - c[np.maximum(t.t - n * 24, 0)] for n in (14, 30, 60, 90)})
        spot = {q: rank(x / v, live & np.isfinite(v)) for q, x in move.items()}

        def why(k, j, s):
            if j == btc:
                return HEDGE
            q = strongest(spot, k, j, s)
            return f"{percent(np.expm1(move[q][k, j]))} in {q[1]} Tagen, nur zur US-Handelszeit gezählt, {place(move[q] / v, k, j)}"
        return why

    raise KeyError(key)
