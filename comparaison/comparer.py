"""Comparaison equitable ACP vs IA : exactement les memes images, evaluation "une photo laissee de cote".

Pour chaque photo du dataset :
  - on la retire,
  - on entraine / prepare le modele avec toutes les autres,
  - on regarde si la personne reconnue est la bonne.

Seules les images lisibles ET ou un visage est detecte (par l'IA) sont gardees,
pour que les deux methodes soient notees sur le meme ensemble.

Usage : python3 comparaison/comparer.py dataset [--sortie comparaison/resultats.md]
"""
import argparse
import os
import sys
import time

import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "acp"))
sys.path.insert(0, os.path.join(BASE, "..", "ia"))

from entrainer import apprendre          # noqa: E402
from pretraitement import preparer       # noqa: E402
from reco_ia import Visages              # noqa: E402

EXT = (".jpg", ".jpeg", ".png")
VARIANTES_ACP = {
    "ACP (de base)": {"taille": 100},
    "ACP (carre central)": {"taille": 100, "carre": True},
}


def lister(dossier):
    out = []
    for personne in sorted(os.listdir(dossier)):
        d = os.path.join(dossier, personne)
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(EXT):
                    out.append((personne, os.path.join(d, f)))
    return out


def loo_ia(E, noms, testables):
    S = E @ E.T
    np.fill_diagonal(S, -2)
    pred = noms[np.argmax(S, axis=1)]
    return {i: pred[i] == noms[i] for i in testables}


def loo_acp(X, noms, testables):
    res = {}
    for i in testables:
        train = np.array([j for j in range(len(X)) if j != i])
        _, W, mu = apprendre(X[train], 0, 0)
        Ytr = (X[train] - mu) @ W
        yi = (X[i] - mu) @ W
        proche = np.argmin(np.linalg.norm(Ytr - yi, axis=1))
        res[i] = noms[train][proche] == noms[i]
    return res


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dossier")
    p.add_argument("--sortie", default=os.path.join(BASE, "resultats.md"))
    args = p.parse_args()

    v = Visages()
    elements = lister(args.dossier)
    garde, noms, E, vecteurs = [], [], [], {k: [] for k in VARIANTES_ACP}
    t_ia, t_acp = [], []
    for personne, chemin in elements:
        t0 = time.time()
        e = v.empreinte_fichier(chemin)
        dt_ia = time.time() - t0
        if e is None:
            continue
        try:
            vs, dt = {}, 0.0
            for nom_v, opt in VARIANTES_ACP.items():
                t0 = time.time()
                vs[nom_v] = preparer(chemin, opt)[0]
                dt += time.time() - t0
        except OSError:
            continue
        garde.append(chemin)
        noms.append(personne)
        E.append(e)
        t_ia.append(dt_ia)
        t_acp.append(dt / len(VARIANTES_ACP))
        for nom_v in VARIANTES_ACP:
            vecteurs[nom_v].append(vs[nom_v])

    noms = np.array(noms)
    E = np.array(E)
    comptes = {str(n): int(np.sum(noms == n)) for n in sorted(set(noms))}
    testables = [i for i in range(len(noms)) if comptes[noms[i]] >= 2]
    print("Images communes aux deux methodes :", len(noms), "sur", len(elements))
    print("Images par personne :", comptes)
    print("Images testees (personnes avec au moins 2 images) :", len(testables))
    if not testables:
        sys.exit("Pas assez d'images pour comparer.")

    resultats = {}
    for nom_v in VARIANTES_ACP:
        resultats[nom_v] = loo_acp(np.array(vecteurs[nom_v]), noms, testables)
    resultats["IA (YuNet + SFace)"] = loo_ia(E, noms, testables)
    temps = {"ACP (de base)": np.mean(t_acp), "ACP (carre central)": np.mean(t_acp),
             "IA (YuNet + SFace)": np.mean(t_ia)}

    personnes = [n for n in comptes if comptes[n] >= 2]
    lignes = ["| Methode | Precision globale | " + " | ".join(personnes) + " | Temps / photo |",
              "|---|---|" + "---|" * len(personnes) + "---|"]
    for nom_m, r in resultats.items():
        glob = 100.0 * np.mean(list(r.values()))
        par = []
        for n in personnes:
            vals = [r[i] for i in testables if noms[i] == n]
            par.append("%.0f %%" % (100.0 * np.mean(vals)))
        lignes.append("| %s | **%.1f %%** | %s | %.0f ms |"
                      % (nom_m, glob, " | ".join(par), 1000 * temps[nom_m]))
    texte = ("Evaluation \"une photo laissee de cote\" sur %d images communes "
             "(%d testees).\n\n" % (len(noms), len(testables)) + "\n".join(lignes) + "\n")
    print()
    print(texte)
    with open(args.sortie, "w") as f:
        f.write(texte)
    print("Tableau enregistre dans", args.sortie)


if __name__ == "__main__":
    main()
