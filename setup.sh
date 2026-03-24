#!/bin/bash
# ============================================================
#  PharmaManage — Setup automatique (Pop OS / Ubuntu / Debian)
# ============================================================
set -e

GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║       PharmaManage — Installation           ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════╝${NC}"
echo ""

# 1. Vérifier Python 3.8+
echo -e "${CYAN}[1/6] Vérification de Python...${NC}"
python3 --version || { echo "Python3 requis. Installe-le avec : sudo apt install python3 python3-venv python3-pip"; exit 1; }

# 2. Créer l'environnement virtuel
echo -e "${CYAN}[2/6] Création de l'environnement virtuel...${NC}"
python3 -m venv venv
source venv/bin/activate

# 3. Installer les dépendances
echo -e "${CYAN}[3/6] Installation des dépendances Python...${NC}"
pip install --upgrade pip -q
pip install -r requirements.txt

# 4. Migrations
echo -e "${CYAN}[4/6] Création de la base de données...${NC}"
python manage.py makemigrations accounts products orders sales alerts core
python manage.py migrate

# 5. Données de démonstration
echo -e "${CYAN}[5/6] Chargement des données de démonstration...${NC}"
python manage.py seed_data

# 6. Collecter les fichiers statiques (optionnel en dev)
echo -e "${CYAN}[6/6] Setup terminé !${NC}"

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   ✅  PharmaManage est prêt !                   ║${NC}"
echo -e "${GREEN}╠══════════════════════════════════════════════════╣${NC}"
echo -e "${GREEN}║                                                  ║${NC}"
echo -e "${GREEN}║  Lance le serveur :                              ║${NC}"
echo -e "${YELLOW}║    source venv/bin/activate                      ║${NC}"
echo -e "${YELLOW}║    python manage.py runserver                    ║${NC}"
echo -e "${GREEN}║                                                  ║${NC}"
echo -e "${GREEN}║  Ouvre dans ton navigateur :                     ║${NC}"
echo -e "${CYAN}║    http://127.0.0.1:8000                         ║${NC}"
echo -e "${GREEN}║                                                  ║${NC}"
echo -e "${GREEN}║  Comptes disponibles :                           ║${NC}"
echo -e "${GREEN}║    admin         →  admin123                     ║${NC}"
echo -e "${GREEN}║    caissier      →  caissier123                  ║${NC}"
echo -e "${GREEN}║    gestionnaire  →  stock123                     ║${NC}"
echo -e "${GREEN}║                                                  ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════╝${NC}"
echo ""
