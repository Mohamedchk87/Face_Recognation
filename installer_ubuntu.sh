#!/bin/sh
# Installation complete sur un PC Ubuntu neuf. Usage : sh installer_ubuntu.sh
set -e
cd "$(dirname "$0")"
if ! command -v pip3 >/dev/null 2>&1 || ! command -v wget >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y python3-pip wget git
fi
pip3 install --user -r requirements.txt
python3 ia/telecharger_modeles.py
mkdir -p dataset
echo
echo "Installation terminee."
echo "Etape suivante : copier le dataset dans dataset/<Prenom>/ puis : python3 ia/evaluer_ia.py dataset"
