#!/bin/sh
# Telecharge les deux reseaux de neurones ONNX (OpenCV Zoo) dans ia/modeles/
set -e
cd "$(dirname "$0")"
mkdir -p modeles
wget -O modeles/sface.onnx https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx
wget -O modeles/yunet.onnx https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
ls -lh modeles
