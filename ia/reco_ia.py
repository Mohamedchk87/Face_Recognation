"""Reconnaissance par reseau de neurones : OpenCV YuNet (detection) + SFace (empreinte de 128 nombres)."""
import os

import cv2
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
MAX_COTE = 1000


class Visages:
    def __init__(self):
        self.detecteur = cv2.FaceDetectorYN.create(
            os.path.join(BASE, "modeles", "yunet.onnx"), "", (320, 320), 0.8, 0.3, 5000)
        self.reco = cv2.FaceRecognizerSF.create(
            os.path.join(BASE, "modeles", "sface.onnx"), "")

    def empreinte_image(self, img):
        """Retourne l'empreinte (128 nombres, norme 1) du plus grand visage, ou None."""
        if img is None:
            return None
        h, w = img.shape[:2]
        echelle = min(1.0, MAX_COTE / max(h, w))
        if echelle < 1.0:
            img = cv2.resize(img, (int(w * echelle), int(h * echelle)),
                             interpolation=cv2.INTER_AREA)
            h, w = img.shape[:2]
        self.detecteur.setInputSize((w, h))
        _, visages = self.detecteur.detect(img)
        if visages is None or len(visages) == 0:
            return None
        plus_grand = visages[np.argmax(visages[:, 2] * visages[:, 3])]
        aligne = self.reco.alignCrop(img, plus_grand)
        f = self.reco.feature(aligne).flatten().astype(np.float64)
        return f / np.linalg.norm(f)

    def empreinte_fichier(self, chemin):
        return self.empreinte_image(cv2.imread(chemin))

    def empreinte_octets(self, octets):
        img = cv2.imdecode(np.frombuffer(octets, np.uint8), cv2.IMREAD_COLOR)
        return self.empreinte_image(img)
