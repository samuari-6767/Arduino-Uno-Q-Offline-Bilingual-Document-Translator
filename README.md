# Arduino Uno Q — AIoT 雙語文件智慧翻譯與單字記憶終端（全離線版）

本專案整合 **Arduino Uno Q** 雙核架構（Qualcomm Linux MPU + STM32U585 MCU），透過 USB Webcam、板載 8×13 LED 矩陣與系統音訊，在 **100% 離線（Offline-First）** 狀態下提供文件掃描、繁體中文翻譯、核心英文單字挑選、CSV 記憶儲存、TTS 語音朗讀與 LED 跑馬燈輪播。

---

## 硬體與通訊規格

| 項目 | 規格 |
| :--- | :--- |
| 攝影機 | USB Webcam `/dev/video0` (`cv2.VideoCapture(0)`) |
| 板載顯示 | Arduino Uno Q 8×13 LED 矩陣（MCU 控制） |
| 音訊輸出 | Linux ALSA `card 1, device 0`（`~/.asoundrc` 指向 USB `UAC2Gadget`；Windows 端顯示為 `UNO Q Audio`，`espeak-ng` + `pyttsx3`） |
| 雙核通訊 | Linux `/var/run/arduino-router.sock` (MessagePack-RPC) ↔ `arduino-router` ↔ MCU `Arduino_RouterBridge` |

### 雙核 RouterBridge RPC 通訊協定

Linux 端 `SerialBridge` 透過 Unix Socket `/var/run/arduino-router.sock` 發送標準 MessagePack-RPC 封包呼叫 MCU 端 `Bridge.provide` 註冊的方法（保留上層 `STATE:...` / `WORD:...` 介面）：

- `STATE:IDLE` → `set_state("IDLE")`：MCU 顯示水平掃描線待機動畫。
- `STATE:ARMED` → `set_state("ARMED")`：MCU 顯示四角取景框脈衝動畫。
- `STATE:BUSY` → `set_state("BUSY")`：MCU 顯示旋轉光環載入動畫。
- `STATE:OK` → `set_state("OK")`：MCU 顯示勾選符號（`✓`）1 秒後回待機。
- `WORD:NO_TEXT` → `show_word("NO_TEXT")`：MCU 顯示 `X` 圖示 1.5 秒後回待機。
- `WORD:<WORD>`（例如 `WORD:ARCHITECTURE`）→ `show_word("<WORD>")`：MCU 進入非阻塞跑馬燈捲動顯示該英文單字。

---

## 部署步驟

### 步驟一：燒錄 MCU 端韌體

1. 在 Arduino IDE（或 Arduino App Lab）選擇開發板 **Arduino UNO Q**（`arduino:zephyr:unoq`）。
2. 開啟 [mcu/led_matrix_controller/led_matrix_controller.ino](mcu/led_matrix_controller/led_matrix_controller.ino)（使用 `Arduino_LED_Matrix` 與 `Arduino_RouterBridge`）並編譯上傳至 Uno Q MCU 端。
3. 若透過 `arduino-cli` 燒錄：
   ```bash
   arduino-cli compile --fqbn arduino:zephyr:unoq mcu/led_matrix_controller
   arduino-cli upload -p /dev/ttyACM0 --fqbn arduino:zephyr:unoq mcu/led_matrix_controller
   ```

### 步驟二：建置 Linux 端離線環境（僅首次安裝需要網路）

```bash
chmod +x setup_offline.sh
./setup_offline.sh
```

> 安裝完成後請重新登入（或重啟開發板），讓 `dialout`、`video`、`audio` 群組權限生效。

### 步驟三：檢查硬體裝置（可選）

```bash
ls -l /dev/video0 /var/run/arduino-router.sock
sudo systemctl status arduino-router --no-pager
aplay -l   # 確認 card 1, device 0 (UAC2Gadget / UNO Q Audio)

espeak-ng -v en-us "Architecture"
espeak-ng -v zh "架構"
```

> **雙核通訊架構說明**：Uno Q 開機常駐的 `arduino-router.service` 負責橋接 `/dev/ttyHS1` 並維持 `gpiochip1` pin `70` 高電位（防止 MCU 重設播放開機 Logo）。本專案直接透過 `/var/run/arduino-router.sock` 以 MessagePack-RPC 呼叫 MCU，因此**必須保持 `arduino-router.service` 運行（切勿 `stop` 或 `mask`），亦不可裸開 `/dev/ttyHS1` 或 `/dev/ttyS0`**。
>
> **音訊輸出說明**：`setup_offline.sh` 會建立 `~/.asoundrc` 將 ALSA 預設輸出指向 `card 1, device 0`（USB `UAC2Gadget`）；若透過 USB 連接 Windows 電腦收聽，請在 Windows 音效錄音裝置中對 `UNO Q Audio` 開啟「聆聽此裝置」。
>
> **架構相容性說明**：Uno Q 的 Qualcomm QRB2210（ARM Cortex-A53 / ARMv8.0-A）不支援部分預編譯 `mediapipe` 套件所需的 ARMv8.1-A LSE 指令集，因此本專案已改用純 OpenCV（YCrCb + HSV 膚色遮罩與凸包指縫演算法）進行手勢偵測，並搭配 `opencc-python-reimplemented` 與離線分句修補確保 `argostranslate` 全離線運作。

### 步驟四：全離線啟動終端

確認 `arduino-router.service` 正常運作（`/var/run/arduino-router.sock` 存在）後，斷開網路並執行：

```bash
source .venv/bin/activate
python3 linux/main.py
```

> 若環境中仍留有先前的 `hand_landmarker.task`（約 7.5 MB），改用純 OpenCV 偵測後已不再使用，可直接刪除。

---

## 操作流程（4 階段狀態機）

1. **待機預覽 (`IDLE`)**：將雙語文件對準畫面中央 70% 綠色框線，MCU 顯示水平掃描線。
2. **手勢確認與退場緩衝 (`ARMED`)**：對鏡頭比出**五指張開手掌**並維持 **0.8 秒**，MCU 快閃 2 下；畫面出現紅色提示「手勢確認，請移開手部」，等待 **1.0 秒**退場後自動清除 5 幀舊緩衝並擷取乾淨文件畫面。
3. **辨識、翻譯與播報 (`BUSY`)**：執行離線 OCR、翻譯為繁體中文、篩選長度 ≥ 5 之核心單字、寫入 `linux/vocab_history.csv`，並依序唸出英文單字與繁體中文翻譯。
4. **回饋與記憶輪播 (`FEEDBACK`)**：MCU 顯示 `OK` 1.5 秒後持續捲動單字跑馬燈；Linux 畫面並列顯示原文、繁體中文譯文、核心單字卡與最近 5 筆歷史紀錄，並隨時等待下一輪張開手掌觸發掃描。

按下鍵盤 `ESC` 或 `q` 即可安全結束程式。
