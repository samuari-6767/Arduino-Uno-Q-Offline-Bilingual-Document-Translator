#!/usr/bin/env bash
set -euo pipefail

echo "=================================================="
echo " Arduino Uno Q AIoT 雙語終端 - 離線環境一鍵建置腳本 "
echo "=================================================="

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${PROJECT_DIR}/.venv"

echo "[1/5] 安裝 Debian ARM64 系統相依套件（OpenCV GUI、espeak-ng、ALSA、Noto CJK 字型）..."
sudo apt-get update
sudo apt-get install -y \
  python3 \
  python3-venv \
  python3-pip \
  espeak-ng \
  espeak-ng-data \
  alsa-utils \
  libgl1 \
  libglib2.0-0 \
  libgtk-3-0 \
  libgomp1 \
  fonts-noto-cjk \
  v4l-utils

echo "[2/5] 設定攝影機 (/dev/video0)、音效 (ALSA card 1) 與 RouterBridge 權限..."
sudo usermod -aG dialout,video,audio "${USER}" || true

if [ ! -f "${HOME}/.asoundrc" ]; then
  cat <<'EOF' > "${HOME}/.asoundrc"
pcm.!default {
    type plug
    slave.pcm "hw:1,0"
}
ctl.!default {
    type hw
    card 1
}
EOF
  echo "已建立 ~/.asoundrc（預設輸出 card 1, device 0: USB UAC2Gadget / UNO Q Audio）"
fi

echo "[3/5] 建立 Python 虛擬環境並安裝 requirements.txt..."
python3 -m venv "${VENV_DIR}"
source "${VENV_DIR}/bin/activate"
pip install --upgrade pip wheel
pip install -r "${PROJECT_DIR}/requirements.txt"

echo "[4/5] 預先下載 argostranslate 離線英中翻譯模型 (en -> zh)..."
python3 - <<'PY'
import argostranslate.package

argostranslate.package.update_package_index()
available = argostranslate.package.get_available_packages()
pkg = next((p for p in available if p.from_code == "en" and p.to_code == "zh"), None)
if pkg is None:
    raise RuntimeError("找不到 en -> zh 離線翻譯包")
print(f"下載並安裝離線語言包: {pkg.from_name} -> {pkg.to_name}")
download_path = pkg.download()
argostranslate.package.install_from_path(download_path)
print("argostranslate en -> zh 安裝完成！")
PY

echo "[5/5] 預熱 RapidOCR 離線 ONNX 模型快取..."
python3 - <<'PY'
from rapidocr_onnxruntime import RapidOCR
import numpy as np

ocr = RapidOCR()
dummy = np.zeros((64, 64, 3), dtype=np.uint8)
ocr(dummy)
print("RapidOCR 離線模型快取完成！")
PY

echo ""
echo "建置完成！請注意："
echo "1. 若剛剛首次加入 dialout/video/audio 群組，請重新登入或重開機使權限生效。"
echo "2. 執行主程式前可完全斷網，指令如下："
echo "   source ${VENV_DIR}/bin/activate && python3 ${PROJECT_DIR}/linux/main.py"
