"""Horloge précise : GitHub lance ce script en retard (parfois 2-3 h).
Il regarde donc loin devant (5 h) : s'il y a une publication à venir, il attend
l'heure exacte, récupère le suivi le plus récent, puis lance publish.py.
Il enchaîne les publications suivantes tant qu'il lui reste du temps."""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from common import load_plan, parse_date, now  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUDGET_MIN = 330          # durée max d'une exécution (le job est limité à 350 min)
START = time.time()


def prochaine():
    best = None
    for it in load_plan()["publications"]:
        if it.get("statut") != "programmé":
            continue
        try:
            d = parse_date(it["date"])
        except (KeyError, ValueError):
            continue
        if best is None or d < best[0]:
            best = (d, it["id"])
    return best


def publier():
    subprocess.run(["git", "pull", "--rebase", "--quiet"], cwd=ROOT, check=False)
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "publish.py")], cwd=ROOT, check=False)
    subprocess.run(["bash", "-c",
                    'git add -A plan.json rapports && (git diff --cached --quiet || '
                    '(git commit -qm "Suivi automatique (horloge)" && git pull --rebase -q && git push -q))'],
                   cwd=ROOT, check=False)


def main():
    while True:
        p = prochaine()
        if not p:
            print("Rien de programmé.")
            return
        quand, ident = p
        reste_budget = BUDGET_MIN * 60 - (time.time() - START)
        attente = (quand - now()).total_seconds()
        if attente > reste_budget - 120:
            print(f"Prochaine publication ({ident}, {quand:%d/%m %H:%M}) trop loin : une autre exécution s'en chargera.")
            return
        if attente > 0:
            print(f"Attente jusqu'à {quand:%d/%m %H:%M} pour {ident} ({attente/60:.0f} min).")
            time.sleep(attente + 5)
        print(f"Publication : {ident}")
        publier()
        p2 = prochaine()
        if p2 and p2[1] == ident:
            print("Toujours programmé après tentative : arrêt pour éviter une boucle.")
            return


if __name__ == "__main__":
    main()
