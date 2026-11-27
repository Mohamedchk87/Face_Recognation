"""Service de reconnaissance IA : compare l'empreinte d'une photo a celles du dataset (similarite cosinus)."""
import os

import numpy as np

from reco_ia import Visages

BASE = os.path.dirname(os.path.abspath(__file__))


class ServiceIA:
    def __init__(self, dossier_modele=None, seuil=None):
        self.visages = Visages()
        d = np.load(os.path.join(BASE, "modeles", "empreintes.npz"))
        self.X = d["X"]
        self.noms = list(d["noms"])
        self.seuil = seuil

    def ajouter_empreinte(self, octets, nom):
        e = self.visages.empreinte_octets(octets)
        if e is None:
            return False
        self.X = np.vstack([self.X, e])
        self.noms.append(nom)
        return True

    def analyser_image(self, octets):
        e = self.visages.empreinte_octets(octets)
        if e is None:
            return {"identite": "aucun visage", "classe": -1,
                    "distance": None, "comparaisons": []}
        sims = self.X @ e
        meilleur = {}
        for nom, s in zip(self.noms, sims):
            if nom not in meilleur or s > meilleur[nom]:
                meilleur[nom] = float(s)
        classement = sorted(meilleur.items(), key=lambda t: -t[1])
        comparaisons = [{"identite": n, "distance": 1.0 - s,
                         "similarite": max(0.0, s)} for n, s in classement]
        nom_top, sim_top = classement[0]
        if self.seuil is not None and sim_top < self.seuil:
            nom_top = "inconnu"
        return {"identite": nom_top,
                "classe": sorted(meilleur).index(classement[0][0]),
                "distance": 1.0 - sim_top, "comparaisons": comparaisons}
