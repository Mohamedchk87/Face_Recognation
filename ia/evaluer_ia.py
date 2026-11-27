"""Calcule les empreintes du dataset et mesure la precision (une photo laissee de cote).

Usage : python3 ia/evaluer_ia.py dataset [sortie.npz]
"""
import os
import sys

import numpy as np

from reco_ia import Visages

BASE = os.path.dirname(os.path.abspath(__file__))
EXT = (".jpg", ".jpeg", ".png")
dossier = sys.argv[1] if len(sys.argv) > 1 else "dataset"
sortie = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, "modeles", "empreintes.npz")

v = Visages()
X, noms, fichiers, sans_visage = [], [], [], []
for personne in sorted(os.listdir(dossier)):
    d = os.path.join(dossier, personne)
    if not os.path.isdir(d):
        continue
    for f in sorted(os.listdir(d)):
        if not f.lower().endswith(EXT):
            continue
        e = v.empreinte_fichier(os.path.join(d, f))
        if e is None:
            sans_visage.append(personne + "/" + f)
        else:
            X.append(e)
            noms.append(personne)
            fichiers.append(personne + "/" + f)

X = np.array(X)
noms = np.array(noms)
print("Images utilisees :", len(X))
for p in sorted(set(noms)):
    print("  ", p, ":", int(np.sum(noms == p)))
print("Images ignorees (illisibles ou sans visage) :", len(sans_visage))
for s in sans_visage:
    print("  ", s)

S = X @ X.T
np.fill_diagonal(S, -2)
voisin = np.argmax(S, axis=1)
bon = noms[voisin] == noms
print()
print("PRECISION (une photo laissee de cote) : %.1f %%" % (100 * bon.mean()))
for p in sorted(set(noms)):
    m = noms == p
    print("  %-10s %.1f %%" % (p, 100 * bon[m].mean()))

os.makedirs(os.path.dirname(sortie), exist_ok=True)
np.savez(sortie, X=X, noms=noms, fichiers=np.array(fichiers))
print()
print("Empreintes enregistrees dans", sortie)
