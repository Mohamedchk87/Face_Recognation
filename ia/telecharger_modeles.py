"""Telecharge YuNet et SFace (OpenCV Zoo) dans ia/modeles/ (equivalent de telecharger_modeles.sh)."""
import os
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.join(BASE, "modeles")
FICHIERS = {
    "sface.onnx": "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx",
    "yunet.onnx": "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
}

os.makedirs(DOSSIER, exist_ok=True)
for nom, url in FICHIERS.items():
    destination = os.path.join(DOSSIER, nom)
    if os.path.isfile(destination) and os.path.getsize(destination) > 100000:
        print("Deja present :", nom)
        continue
    print("Telechargement :", nom)
    urllib.request.urlretrieve(url, destination)
    print("  ->", os.path.getsize(destination), "octets")
