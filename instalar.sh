#!/data/data/com.termux/files/usr/bin/bash
# Instalação no Termux
set -e
pkg update -y
pkg install -y python git
pip install --upgrade pip
pip install git+https://github.com/lukefeix/iqoptionapi.git
# se der erro de websocket, rode:  pip install websocket-client==0.56.0
echo ""
echo "Pronto! Teste primeiro sem enviar ordens:"
echo "  python bot.py --simular"
echo "Depois na conta de treino:"
echo "  python bot.py"
