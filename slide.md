---
marp: true
theme: default
size: 16:9
paginate: true
style: |
  :root {
    --bg-main: #0D1117;
    --bg-card: #161B22;
    --bg-code: #010409;
    --border: #30363D;
    --text: #C9D1D9;
    --muted: #8B949E;
    --blue: #58A6FF;
    --green: #3FB950;
    --purple: #D2A8FF;
    --red: #F85149;
    --amber: #D29922;
  }
  section {
    background-color: var(--bg-main);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans TC", sans-serif;
    padding: 36px 48px;
    justify-content: flex-start;
    overflow: hidden;
  }
  section.lead {
    justify-content: center;
  }
  h1 {
    color: #FFFFFF;
    font-size: 1.8em;
    border-bottom: 2px solid var(--border);
    padding-bottom: 8px;
    margin: 0 0 14px 0;
  }
  h2 {
    color: var(--blue);
    font-size: 1.3em;
    margin: 0 0 16px 0;
  }
  h3 {
    color: var(--green);
    font-size: 1.02em;
    margin: 0 0 8px 0;
  }
  ul {
    margin: 0 0 12px 0;
    padding-left: 22px;
  }
  li {
    margin-bottom: 5px;
    font-size: 0.9em;
    line-height: 1.4;
  }
  p {
    font-size: 0.88em;
    line-height: 1.45;
    margin: 0;
  }
  code, pre {
    font-family: "JetBrains Mono", "Fira Code", Consolas, monospace;
  }
  pre {
    background-color: var(--bg-code) !important;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px !important;
    margin: 0 !important;
    font-size: 0.66em !important;
    line-height: 1.38;
    overflow-x: auto;
    white-space: pre;
  }
  .badge {
    display: inline-block;
    font-family: "JetBrains Mono", monospace;
    font-size: 0.76em;
    padding: 4px 12px;
    margin-right: 8px;
    border-radius: 6px;
    background: var(--bg-card);
    border: 1px solid var(--blue);
    color: var(--blue);
  }
  .badge-green {
    border-color: var(--green);
    color: var(--green);
  }
  .grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
    width: 100%;
    align-items: stretch;
  }
  .grid-2 > div, .grid-3 > div {
    min-width: 0;
  }
  .grid-3 {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    width: 100%;
    margin-top: 10px;
  }
  .card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
  }
  .terminal-box {
    background: var(--bg-code);
    border: 1px solid var(--border);
    border-left: 4px solid var(--red);
    border-radius: 6px;
    padding: 12px 14px;
    font-family: "JetBrains Mono", monospace;
    font-size: 0.73em;
    line-height: 1.45;
    color: #FFA198;
  }
  .flow-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 10px;
    font-size: 0.78em;
  }
  .node {
    background: var(--bg-card);
    border: 1px solid var(--blue);
    border-radius: 6px;
    padding: 8px 10px;
    flex: 1;
    text-align: center;
  }
  .node-err {
    background: #2D1215;
    border: 1px solid var(--red);
    color: #FFA198;
    border-radius: 6px;
    padding: 8px 10px;
    flex: 1.15;
    text-align: center;
    font-weight: bold;
  }
  .node-ok {
    background: #12261E;
    border: 1px solid var(--green);
    color: #7EE787;
    border-radius: 6px;
    padding: 8px 10px;
    flex: 1;
    text-align: center;
  }
  .arrow {
    color: var(--muted);
    font-family: "JetBrains Mono", monospace;
    font-weight: bold;
  }
  .arch-box {
    border: 1px solid var(--blue);
    background: var(--bg-card);
    border-radius: 10px;
    padding: 12px;
  }
  .arch-mcu {
    border-color: var(--purple);
  }
  .arch-ipc {
    border-color: var(--green);
    background: #0E1A14;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
  }
  .arch-grid {
    display: grid;
    grid-template-columns: 1.35fr 0.8fr 1.15fr;
    gap: 12px;
    margin-top: 10px;
    align-items: stretch;
  }
  .pill {
    background: var(--bg-main);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 8px;
    margin-top: 6px;
    font-size: 0.78em;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.8em;
    margin-top: 10px;
  }
  th {
    background: var(--bg-card);
    color: var(--blue);
    border: 1px solid var(--border);
    padding: 9px 10px;
    text-align: left;
  }
  td {
    border: 1px solid var(--border);
    padding: 8px 10px;
  }
  .ok { color: var(--green); font-weight: bold; }
  .warn { color: var(--amber); font-family: "JetBrains Mono", monospace; }
  footer {
    color: var(--muted);
    font-family: "JetBrains Mono", monospace;
    font-size: 0.65em;
  }
---

<!-- _class: lead -->
<!-- _paginate: false -->

# 雙核異質邊緣離線雙語翻譯終端
## Edge Offline Bilingual Document Translation Terminal on Arduino Uno Q

* **專案定位**：Uno Q 邊緣端離線雙語文件翻譯終端
* **核心能力**：零聯網手勢觸發、OCR 辨識、中英翻譯與雙語語音
* **系統架構**：Linux MPU + Zephyr MCU 雙核異質與 RPC 通訊

<div style="margin-top: 26px;">
  <span class="badge">Python 3.13</span>
  <span class="badge">OpenCV</span>
  <span class="badge">ArgosTranslate</span>
  <span class="badge badge-green">MessagePack-RPC</span>
  <span class="badge badge-green">Arduino_RouterBridge</span>
</div>

<!--
講者口語備忘：
各位好，今天展示的是基於 Arduino Uno Q 雙核異質架構的「離線雙語文件翻譯終端」。本系統完全不依賴雲端 API，直接在邊緣端完成手勢觸發、文件 OCR、中英離線翻譯與雙語語音合成，並透過跨核心 RPC 即時驅動板載 8x13 LED 點陣顯示系統狀態與英文關鍵字跑馬燈。
-->

---

# 01 | Problem Statement（痛點分析）

<div class="grid-2">
<div>

### 核心工程瓶頸
* **雲端依賴**：斷網環境即失效且具文件隱私風險
* **硬體衝突**：裸開 `/dev/ttyHS1` 搶佔 Router 致 MCU 重啟
* **指令集限制**：ARMv8.0 執行預編譯 MediaPipe 觸發閃退

<div class="terminal-box" style="margin-top: 14px;">
$ python3 main.py<br>
[ERROR] /dev/ttyHS1: Input/output error (busy)<br>
[FATAL] SIGILL: Illegal instruction (ARMv8.1 LSE)
</div>

</div>
<div>

### 瓶頸因果鏈（Root Cause）
<div class="flow-row">
  <div class="node">傳統雲端翻譯</div>
  <div class="arrow">-&gt;</div>
  <div class="node-err">斷網中斷 / 隱私外洩</div>
</div>
<div class="flow-row">
  <div class="node">裸開 /dev/ttyHS1</div>
  <div class="arrow">-&gt;</div>
  <div class="node-err">GPIO 70 掉電 / MCU 重啟</div>
</div>
<div class="flow-row">
  <div class="node">預編譯 MediaPipe</div>
  <div class="arrow">-&gt;</div>
  <div class="node-err">Cortex-A53 觸發 SIGILL</div>
</div>

</div>
</div>

<!--
講者口語備忘：
傳統翻譯工具高度依賴雲端，斷網即失效。而在 Uno Q 實機部署時，我們克服了兩個底層架構瓶頸：第一，Linux 端裸開序列埠會與系統常駐的 arduino-router 衝突並拉低 GPIO 70，導致 MCU 反覆重啟；第二，Cortex-A53 僅支援 ARMv8.0 指令集，預編譯 MediaPipe 會直接觸發 Illegal instruction 崩潰。
-->

---

# 02 | Solution & Core Features（解決方案）

<div class="grid-3">
  <div class="card">
    <h3>[NLP-OFFLINE] 全離線閉環</h3>
    <ul>
      <li>本地執行 OCR 與中英雙向翻譯</li>
      <li>替換連網斷句器為本地正規表達式</li>
      <li>整合 OpenCC <code>s2twp</code> 離線繁化</li>
    </ul>
  </div>
  <div class="card">
    <h3>[IPC-BRIDGE] 零相依 RPC</h3>
    <ul>
      <li>保留原廠 <code>arduino-router</code> 託管 GPIO 70</li>
      <li>直連 <code>/var/run/arduino-router.sock</code></li>
      <li>手刻 MessagePack-RPC 封包呼叫 MCU</li>
    </ul>
  </div>
  <div class="card">
    <h3>[CV-LIGHT] 輕量手勢偵測</h3>
    <ul>
      <li>移除不相容之 MediaPipe 套件</li>
      <li>YCrCb + HSV 雙色彩空間膚色遮罩</li>
      <li>凸包指縫（Convexity Defects）辨識五指</li>
    </ul>
  </div>
</div>

<!--
講者口語備忘：
針對三大瓶頸，我們重構了系統底層設計。首先剝離所有連網依賴，將斷句與繁簡轉換全數本地化；其次對接官方 arduino-router 的 Unix Socket 走 MessagePack-RPC 協定，徹底消除序列埠搶佔；最後以純 OpenCV 雙色彩遮罩與凸包缺陷演算法取代 MediaPipe，兼顧低延遲與指令集相容性。
-->

---

# 03 | System Architecture（系統架構）

* **MPU 端**：影像擷取、手勢偵測、離線 OCR/NLP 與 USB 語音輸出
* **IPC 層**：透過 Unix Domain Socket 執行標準 MessagePack-RPC
* **MCU 端**：`Arduino_RouterBridge` 接收指令並驅動非阻塞 LED 狀態機

<div class="arch-grid">
  <div class="arch-box">
    <h3 style="color: var(--blue);">Linux MPU (QRB2210)</h3>
    <div class="pill">USB Webcam -&gt; OpenCV 手勢偵測</div>
    <div class="pill">離線 OCR + ArgosTranslate + OpenCC</div>
    <div class="pill">espeak-ng -&gt; USB UAC2 雙語語音</div>
    <div class="pill" style="border-color: var(--green);">Socket MessagePack-RPC Client</div>
  </div>
  <div class="arch-box arch-ipc">
    <h3 style="color: var(--green);">IPC 橋接層</h3>
    <div class="pill"><code>arduino-router.sock</code></div>
    <div class="arrow" style="margin: 6px 0;">&lt;-- Unix Socket --&gt;</div>
    <div class="pill"><code>arduino-router</code><br>+ GPIO 70 Hold</div>
  </div>
  <div class="arch-box arch-mcu">
    <h3 style="color: var(--purple);">Zephyr MCU (STM32)</h3>
    <div class="pill"><code>Bridge.provide("set_state")</code></div>
    <div class="pill"><code>Bridge.provide("show_word")</code></div>
    <div class="pill" style="border-color: var(--purple);">非阻塞 8x13 LED 點陣狀態機</div>
  </div>
</div>

<!--
講者口語備忘：
系統採用標準雙核異質分工。Linux MPU 負責高算力的影像擷取、OCR、離線翻譯與 USB 音訊輸出；當狀態切換或產生英文關鍵字時，透過 /var/run/arduino-router.sock 發送 MessagePack 封包，呼叫 MCU 註冊的 set_state 與 show_word 函式，即時驅動 8x13 LED 點陣。
-->

---

# 04 | Key Technical Challenges & Implementations（技術難點與實作）

* **零相依 IPC**：純 Python `socket` 封裝 MessagePack 二進位格式
* **非阻塞狀態機**：MCU 端以 `millis()` 控制幀率，不阻塞 RPC 輪詢

<div class="grid-2">
<div>

```python
# Linux MPU: 手刻 MessagePack-RPC Request
def _rpc_call(self, method: str, arg: str) -> bool:
    payload = (
        bytes([0x94, 0x00, self._msgid])
        + self._pack_str(method)
        + bytes([0x91])
        + self._pack_str(arg)
    )
    with socket.socket(
        socket.AF_UNIX, socket.SOCK_STREAM
    ) as s:
        s.connect("/var/run/arduino-router.sock")
        s.sendall(payload)
        return 0xC3 in s.recv(256)[-2:]
```

</div>
<div>

```cpp
// STM32 MCU: 註冊 RouterBridge RPC 端點
void setup() {
  matrix.begin();
  Bridge.begin();
  Bridge.provide("set_state", rpc_set_state);
  Bridge.provide("show_word", rpc_show_word);
  enterState(MCU_IDLE);
}

void loop() {
  // 非阻塞 millis() 刷新 8x13 點陣
  updateMatrixAnimation();
}
```

</div>
</div>

<!--
講者口語備忘：
技術實作上最關鍵的突破在於跨核通訊。由於宿主機虛擬環境無法直接載入容器內的 arduino.app_utils，我們依據 MessagePack-RPC 規範，直接用 Python 內建 socket 組裝二進位封包直連 Router Socket，零外部相依即達成微秒級 RPC 呼叫；MCU 端則以 millis() 實作非阻塞狀態機，確保動畫流暢不卡住指令接收。
-->

---

# 05 | Performance & Benchmarks（效能評估）

* **系統穩定度**：消除指令集閃退，MCU 異常重啟率降至 **0%**
* **待測指標**：實機手勢推論 FPS 與端到端翻譯延遲 `[建議補充測試數據]`

| 評估指標 | 原始架構（Raw UART + MediaPipe） | 優化後架構（Socket RPC + OpenCV） | 工程效益 |
| :--- | :--- | :--- | :--- |
| **系統穩定性** | 啟動即觸發 `SIGILL` 閃退 | <span class="ok">零崩潰、連續穩定運行</span> | 相容性 100% 解決 |
| **MCU 異常重啟** | 搶佔 UART 導致頻繁重啟 | <span class="ok">0 次重啟（託管 GPIO 70）</span> | 雙核通訊完全隔離 |
| **手勢偵測幀率** | 無法執行（0 FPS） | <span class="warn">[建議補充實測數據，如 25+ FPS]</span> | CPU 輕量化推論 |
| **端到端翻譯延遲** | 離線斷句報錯（Timeout） | <span class="warn">[建議補充實測數據，如 &lt; 2.5s]</span> | 100% 離線可用 |

<!--
講者口語備忘：
架構重構前後最顯著的指標是系統可靠度：原本程式啟動即因指令集不相容而崩潰，且序列埠衝突會引發 MCU 重啟迴圈；改版後達成零崩潰與零重啟穩定運行。簡報前建議補測單幀手勢推論 FPS 與單張文件從 OCR 到語音輸出的端到端秒數，讓效能數據更加完整。
-->

---

# 06 | Live Demo / UI Showcase（系統展示）

* **階段一**：張開五指觸發 `ARMED` 四角脈衝取景框
* **階段二**：擷取文件轉 `BUSY` 旋轉光環執行離線 OCR 與翻譯
* **階段三**：USB 音訊播報雙語語音，LED 同步捲動單字跑馬燈

<div class="grid-3" style="margin-top: 16px;">
  <div class="card" style="border-top: 4px solid var(--blue);">
    <h3>Step 1 | 手勢觸發</h3>
    <div class="pill">使用者對鏡頭張開五指</div>
    <div class="pill">RPC: <code>set_state("ARMED")</code></div>
    <div class="node-ok" style="margin-top: 8px;">LED：四角脈衝取景框</div>
  </div>
  <div class="card" style="border-top: 4px solid var(--amber);">
    <h3>Step 2 | 離線辨識翻譯</h3>
    <div class="pill">自動擷取文件 ROI 影像</div>
    <div class="pill">RPC: <code>set_state("BUSY")</code></div>
    <div class="node-ok" style="margin-top: 8px;">LED：旋轉等待光環</div>
  </div>
  <div class="card" style="border-top: 4px solid var(--green);">
    <h3>Step 3 | 雙語多模態輸出</h3>
    <div class="pill">USB 音訊播報英中雙語</div>
    <div class="pill">RPC: <code>show_word("HELLO")</code></div>
    <div class="node-ok" style="margin-top: 8px;">LED：向左捲動 HELLO 跑馬燈</div>
  </div>
</div>

<!--
講者口語備忘：
現場展示將呈現完整的零接觸互動閉環。使用者對鏡頭張開手掌後，LED 矩陣由上下掃描的待命線切換為四角脈衝 ARMED 取景框；自動擷取文件後轉為 BUSY 旋轉光環進行離線辨識與翻譯；最後透過 USB 音訊通道播報雙語語音，LED 同步捲動英文關鍵字跑馬燈。
-->

---

# 07 | Future Work & Q&A（未來展望）

<div class="grid-3">
  <div class="card">
    <h3>Phase 1：模型量化加速</h3>
    <p>導入 INT8 量化壓縮 OCR 與翻譯模型，降低記憶體佔用並縮短推論延遲。</p>
  </div>
  <div class="card">
    <h3>Phase 2：多語系擴充</h3>
    <p>整合日、韓文離線語言包與多語 TTS 引擎，支援動態語系切換。</p>
  </div>
  <div class="card">
    <h3>Phase 3：系統級封裝</h3>
    <p>註冊為 <code>systemd</code> 開機常駐服務，實現免終端機隨插即用終端。</p>
  </div>
</div>

<div class="terminal-box" style="margin-top: 24px; border-left-color: #3FB950; color: #3FB950;">
arduino@676767:~/aiot_bilingual$ ./run_terminal.sh --offline<br>
[READY] Bilingual Edge Terminal Online. Any Questions? _
</div>

<!--
講者口語備忘：
目前系統已完成核心雙核架構與離線閉環驗證。未來規劃三個演進方向：第一是將 OCR 與翻譯模型進行 INT8 量化壓縮以降低記憶體佔用與推論延遲；第二是擴充日韓等多語系離線模型包；第三是封裝為 systemd 常駐服務，實現隨插即用的獨立邊緣翻譯終端。以上報告，歡迎各位提問。
-->
