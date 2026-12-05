"""Convertit ia/modeles/empreintes.npz en empreintes.json (fichier texte).

Le JSON sert de « Secret File » sur un hebergeur en ligne : il ne doit JAMAIS etre publie sur GitHub.
Usage : python3 ia/exporter_empreintes.py
"""
import json
import os

import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
entree = os.path.join(BASE, "modeles", "empreintes.npz")
sortie = os.path.join(BASE, "modeles", "empreintes.json")

d = np.load(entree)
with open(sortie, "w", encoding="utf-8") as f:
    json.dump({"X": np.round(d["X"], 6).tolist(), "noms": [str(n) for n in d["noms"]]}, f)
print("Ecrit :", sortie, "(%d empreintes)" % len(d["noms"]))
