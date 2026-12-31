"""Serveur Flask : recoit les photos de la tablette et renvoie la personne reconnue (modele IA).

Lancement : python3 serveur/serveur_AI.py
"""
import os
import sys
import csv
import time
import shutil
import threading
from flask import Flask, request, jsonify, send_from_directory, abort

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "ia"))
from recognition_ia import ServiceIA  # noqa: E402

DOSSIER_PHOTOS = os.path.join(BASE, "photos")
DOSSIER_RETOURS = os.path.join(BASE, "retours")
JOURNAL = os.path.join(BASE, "journal.csv")
os.makedirs(DOSSIER_PHOTOS, exist_ok=True)
os.makedirs(DOSSIER_RETOURS, exist_ok=True)

app = Flask(__name__)
# Seuil "inconnu" optionnel : SEUIL=0.36 python3 serveur/serveur_AI.py
SEUIL = float(os.environ["SEUIL"]) if os.environ.get("SEUIL") else None
service = ServiceIA(seuil=SEUIL)
verrou = threading.Lock()
predictions = {}

# Mode "serveur public" (hebergement en ligne) : SERVEUR_PUBLIC=1
# Seules les routes / et /reconnaitre existent. Les photos recues ne sont PAS enregistrees
# et aucune page ne permet de les voir (/voir, /photos, /stats, /confirmer sont desactivees).
PUBLIC = os.environ.get("SERVEUR_PUBLIC") == "1"


@app.before_request
def mode_public():
    if PUBLIC and request.path not in ("/", "/reconnaitre"):
        abort(404)
    # Clé secrète facultative : si CLE_API est définie, /reconnaitre l'exige
    cle = os.environ.get("CLE_API", "")
    if cle and request.path == "/reconnaitre" and request.headers.get("X-Cle", "") != cle:
        abort(403)


def recharger_retours():
    n = 0
    for nom in sorted(os.listdir(DOSSIER_RETOURS)):
        d = os.path.join(DOSSIER_RETOURS, nom)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            with open(os.path.join(d, f), "rb") as fh:
                if service.ajouter_empreinte(fh.read(), nom):
                    n += 1
    print("Photos de retour rechargees :", n)


def sauver_photo(octets, personne=""):
    propre = "".join(c for c in personne if c.isalnum())
    prefixe = "photo_" + (propre + "_" if propre else "")
    nom = "%s%d.jpg" % (prefixe, int(time.time() * 1000))
    if PUBLIC:
        return nom  # rien n'est ecrit sur le disque en mode public
    with open(os.path.join(DOSSIER_PHOTOS, nom), "wb") as f:
        f.write(octets)
    return nom


@app.route("/")
def accueil():
    return "Serveur de reconnaissance : OK"


@app.route("/photos", methods=["POST"])
def recevoir_photo():
    octets = request.get_data()
    if not octets:
        return jsonify({"erreur": "aucune donnee"}), 400
    return jsonify({"fichier": sauver_photo(octets)})


@app.route("/reconnaitre", methods=["POST"])
def reconnaitre():
    octets = request.get_data()
    if not octets:
        return jsonify({"erreur": "aucune donnee"}), 400
    with verrou:
        res = service.analyser_image(octets)
    nom = res["identite"]
    fichier = sauver_photo(octets, nom)
    score = res["comparaisons"][0]["similarite"] if res["comparaisons"] else 0.0
    predictions[fichier] = nom
    print("Reconnu :", nom, "score", round(score, 3))
    return jsonify({"fichier": fichier, "nom": nom,
                    "score": round(score, 3), "distance": res["distance"]})


@app.route("/personnes")
def personnes():
    return jsonify(sorted(set(service.noms)))


@app.route("/confirmer", methods=["POST"])
def confirmer():
    data = request.get_json(silent=True) or {}
    fichier = os.path.basename(str(data.get("fichier", "")))
    nom = str(data.get("nom", ""))
    if nom not in set(service.noms):
        return jsonify({"erreur": "nom inconnu"}), 400
    source = os.path.join(DOSSIER_PHOTOS, fichier)
    if not fichier or not os.path.isfile(source):
        return jsonify({"erreur": "photo introuvable"}), 404
    dest = os.path.join(DOSSIER_RETOURS, nom)
    os.makedirs(dest, exist_ok=True)
    shutil.copy(source, os.path.join(dest, fichier))
    predit = predictions.get(fichier, "?")
    nouveau = not os.path.isfile(JOURNAL)
    with open(JOURNAL, "a", newline="") as f:
        w = csv.writer(f)
        if nouveau:
            w.writerow(["heure", "fichier", "predit", "reel", "correct"])
        w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), fichier, predit, nom,
                    int(predit == nom)])
    with open(source, "rb") as f:
        with verrou:
            service.ajouter_empreinte(f.read(), nom)
    return jsonify({"ok": True})


@app.route("/stats")
def stats():
    total = bons = 0
    if os.path.isfile(JOURNAL):
        with open(JOURNAL, newline="") as f:
            for ligne in csv.DictReader(f):
                total += 1
                bons += int(ligne["correct"])
    taux = round(100.0 * bons / total, 1) if total else None
    return jsonify({"total": total, "corrects": bons, "taux_pourcent": taux})


@app.route("/photos", methods=["GET"])
def lister():
    return jsonify(sorted(os.listdir(DOSSIER_PHOTOS)))


@app.route("/photos/<nom>")
def une_photo(nom):
    return send_from_directory(DOSSIER_PHOTOS, nom)


@app.route("/voir")
def voir():
    noms = sorted(os.listdir(DOSSIER_PHOTOS), reverse=True)
    html = "<h2>Photos recues (%d)</h2>" % len(noms)
    for n in noms:
        html += ('<div style="display:inline-block;margin:6px;text-align:center">'
                 '<img src="/photos/%s" width="220"><br>%s<br>%s</div>'
                 % (n, n, predictions.get(n, "")))
    return html


if __name__ == "__main__":
    recharger_retours()
    app.run(host="0.0.0.0", port=5000)
