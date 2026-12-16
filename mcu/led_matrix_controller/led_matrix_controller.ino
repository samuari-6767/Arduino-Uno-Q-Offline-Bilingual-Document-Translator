#include <Arduino_LED_Matrix.h>
#include <Arduino_RouterBridge.h>
#include <ctype.h>
#include <string.h>

Arduino_LED_Matrix matrix;

// Arduino Uno Q 板載 LED 矩陣規格：8 列 (Rows) x 13 行 (Cols) = 104 像素
static const uint8_t MATRIX_ROWS = 8;
static const uint8_t MATRIX_COLS = 13;
static const uint8_t MATRIX_PIXELS = MATRIX_ROWS * MATRIX_COLS;

enum McuState {
  MCU_IDLE,
  MCU_ARMED,
  MCU_BUSY,
  MCU_NO_TEXT,
  MCU_OK_HOLD,
  MCU_MARQUEE
};

McuState currentState = MCU_IDLE;

char marqueeWord[48] = "READY";
uint16_t marqueePixelLen = 0;
int16_t marqueeOffset = 0;

uint8_t frameBuf[MATRIX_PIXELS];

// 非阻塞計時器與動畫步進變數
unsigned long lastAnimMs = 0;
unsigned long stateEnterMs = 0;
int8_t idleRow = 0;
int8_t idleDir = 1;
uint8_t armedStep = 0;
uint8_t busyStep = 0;

// BUSY 狀態旋轉光環座標 (row, col)
static const uint8_t BUSY_RING[][2] = {
  {1, 4}, {1, 5}, {1, 6}, {1, 7}, {1, 8},
  {2, 9}, {3, 9}, {4, 9}, {5, 9},
  {6, 8}, {6, 7}, {6, 6}, {6, 5}, {6, 4},
  {5, 3}, {4, 3}, {3, 3}, {2, 3}
};
static const uint8_t BUSY_RING_LEN = sizeof(BUSY_RING) / sizeof(BUSY_RING[0]);

// 5x7 欄優先 (Column-major) 點陣字型：bit0=最上列, bit6=最下列
struct Glyph5x7 {
  char ch;
  uint8_t cols[5];
};

static const Glyph5x7 FONT_5X7[] = {
  {' ', {0x00, 0x00, 0x00, 0x00, 0x00}},
  {'!', {0x00, 0x00, 0x5F, 0x00, 0x00}},
  {'-', {0x08, 0x08, 0x08, 0x08, 0x08}},
  {'.', {0x00, 0x60, 0x60, 0x00, 0x00}},
  {'?', {0x02, 0x01, 0x51, 0x09, 0x06}},
  {'_', {0x40, 0x40, 0x40, 0x40, 0x40}},
  {'0', {0x3E, 0x51, 0x49, 0x45, 0x3E}},
  {'1', {0x00, 0x42, 0x7F, 0x40, 0x00}},
  {'2', {0x42, 0x61, 0x51, 0x49, 0x46}},
  {'3', {0x21, 0x41, 0x45, 0x4B, 0x31}},
  {'4', {0x18, 0x14, 0x12, 0x7F, 0x10}},
  {'5', {0x27, 0x45, 0x45, 0x45, 0x39}},
  {'6', {0x3C, 0x4A, 0x49, 0x49, 0x30}},
  {'7', {0x01, 0x71, 0x09, 0x05, 0x03}},
  {'8', {0x36, 0x49, 0x49, 0x49, 0x36}},
  {'9', {0x06, 0x49, 0x49, 0x29, 0x1E}},
  {'A', {0x7E, 0x11, 0x11, 0x11, 0x7E}},
  {'B', {0x7F, 0x49, 0x49, 0x49, 0x36}},
  {'C', {0x3E, 0x41, 0x41, 0x41, 0x22}},
  {'D', {0x7F, 0x41, 0x41, 0x22, 0x1C}},
  {'E', {0x7F, 0x49, 0x49, 0x49, 0x41}},
  {'F', {0x7F, 0x09, 0x09, 0x09, 0x01}},
  {'G', {0x3E, 0x41, 0x49, 0x49, 0x7A}},
  {'H', {0x7F, 0x08, 0x08, 0x08, 0x7F}},
  {'I', {0x00, 0x41, 0x7F, 0x41, 0x00}},
  {'J', {0x20, 0x40, 0x41, 0x3F, 0x01}},
  {'K', {0x7F, 0x08, 0x14, 0x22, 0x41}},
  {'L', {0x7F, 0x40, 0x40, 0x40, 0x40}},
  {'M', {0x7F, 0x02, 0x0C, 0x02, 0x7F}},
  {'N', {0x7F, 0x04, 0x08, 0x10, 0x7F}},
  {'O', {0x3E, 0x41, 0x41, 0x41, 0x3E}},
  {'P', {0x7F, 0x09, 0x09, 0x09, 0x06}},
  {'Q', {0x3E, 0x41, 0x51, 0x21, 0x5E}},
  {'R', {0x7F, 0x09, 0x19, 0x29, 0x46}},
  {'S', {0x46, 0x49, 0x49, 0x49, 0x31}},
  {'T', {0x01, 0x01, 0x7F, 0x01, 0x01}},
  {'U', {0x3F, 0x40, 0x40, 0x40, 0x3F}},
  {'V', {0x1F, 0x20, 0x40, 0x20, 0x1F}},
  {'W', {0x3F, 0x40, 0x38, 0x40, 0x3F}},
  {'X', {0x63, 0x14, 0x08, 0x14, 0x63}},
  {'Y', {0x07, 0x08, 0x70, 0x08, 0x07}},
  {'Z', {0x61, 0x51, 0x49, 0x45, 0x43}}
};
static const size_t FONT_5X7_LEN = sizeof(FONT_5X7) / sizeof(FONT_5X7[0]);

void clearBuffer() {
  memset(frameBuf, 0, MATRIX_PIXELS);
}

void setPixel(int8_t row, int8_t col, uint8_t val) {
  if (row < 0 || row >= MATRIX_ROWS || col < 0 || col >= MATRIX_COLS) return;
  frameBuf[row * MATRIX_COLS + col] = val ? 1 : 0;
}

void flushMatrix() {
  matrix.loadPixels(frameBuf, MATRIX_PIXELS);
}

const uint8_t* findGlyphCols(char c) {
  char up = (char)toupper((unsigned char)c);
  for (size_t i = 0; i < FONT_5X7_LEN; i++) {
    if (FONT_5X7[i].ch == up) {
      return FONT_5X7[i].cols;
    }
  }
  return FONT_5X7[0].cols;  // 未知字元回傳空白
}

void enterState(McuState nextState) {
  currentState = nextState;
  stateEnterMs = millis();
  lastAnimMs = 0;

  if (nextState == MCU_IDLE) {
    idleRow = 0;
    idleDir = 1;
  } else if (nextState == MCU_ARMED) {
    armedStep = 0;
  } else if (nextState == MCU_BUSY) {
    busyStep = 0;
  }
}

void startMarquee(const char* word) {
  size_t len = strlen(word);
  if (len == 0) return;
  if (len >= sizeof(marqueeWord)) {
    len = sizeof(marqueeWord) - 1;
  }
  for (size_t i = 0; i < len; i++) {
    marqueeWord[i] = (char)toupper((unsigned char)word[i]);
  }
  marqueeWord[len] = '\0';

  // 每字 5 欄 + 1 欄字距
  marqueePixelLen = (uint16_t)(len * 6);
  marqueeOffset = -(int16_t)MATRIX_COLS;
  currentState = MCU_MARQUEE;
  stateEnterMs = millis();
  lastAnimMs = 0;
}

void renderIdleFrame() {
  clearBuffer();
  for (uint8_t c = 2; c <= 10; c++) {
    setPixel(idleRow, c, 1);
  }
  flushMatrix();

  idleRow += idleDir;
  if (idleRow >= (int8_t)(MATRIX_ROWS - 1)) {
    idleRow = MATRIX_ROWS - 1;
    idleDir = -1;
  } else if (idleRow <= 0) {
    idleRow = 0;
    idleDir = 1;
  }
}

void renderArmedFrame() {
  clearBuffer();
  // 四角取景框脈衝動畫
  uint8_t span = (armedStep % 2 == 0) ? 2 : 3;
  for (uint8_t i = 0; i < span; i++) {
    setPixel(0, i, 1);
    setPixel(i, 0, 1);
    setPixel(0, MATRIX_COLS - 1 - i, 1);
    setPixel(i, MATRIX_COLS - 1, 1);
    setPixel(MATRIX_ROWS - 1, i, 1);
    setPixel(MATRIX_ROWS - 1 - i, 0, 1);
    setPixel(MATRIX_ROWS - 1, MATRIX_COLS - 1 - i, 1);
    setPixel(MATRIX_ROWS - 1 - i, MATRIX_COLS - 1, 1);
  }
  setPixel(3, 6, 1);
  setPixel(4, 6, 1);
  flushMatrix();
  armedStep++;
}

void renderBusyFrame() {
  clearBuffer();
  for (uint8_t tail = 0; tail < 5; tail++) {
    uint8_t idx = (busyStep + BUSY_RING_LEN - tail) % BUSY_RING_LEN;
    setPixel(BUSY_RING[idx][0], BUSY_RING[idx][1], 1);
  }
  flushMatrix();
  busyStep = (busyStep + 1) % BUSY_RING_LEN;
}

void renderNoTextFrame() {
  clearBuffer();
  // 中央顯示 X 符號 1.5 秒後自動回 IDLE
  for (int8_t d = -2; d <= 2; d++) {
    setPixel(3 + d, 6 + d, 1);
    setPixel(3 + d, 6 - d, 1);
  }
  flushMatrix();
  if (millis() - stateEnterMs >= 1500) {
    enterState(MCU_IDLE);
  }
}

void renderOkHoldFrame() {
  clearBuffer();
  // 勾選符號 ✓
  setPixel(4, 4, 1);
  setPixel(5, 5, 1);
  setPixel(6, 6, 1);
  setPixel(5, 7, 1);
  setPixel(4, 8, 1);
  setPixel(3, 9, 1);
  setPixel(2, 10, 1);
  flushMatrix();
  if (millis() - stateEnterMs >= 1000) {
    enterState(MCU_IDLE);
  }
}

void renderMarqueeFrame() {
  clearBuffer();
  for (uint8_t screenCol = 0; screenCol < MATRIX_COLS; screenCol++) {
    int16_t virtualCol = marqueeOffset + (int16_t)screenCol;
    if (virtualCol < 0 || virtualCol >= (int16_t)marqueePixelLen) continue;

    uint16_t charIdx = (uint16_t)virtualCol / 6;
    uint8_t colInChar = (uint16_t)virtualCol % 6;
    if (colInChar == 5) continue;  // 字元間 1 欄空白

    const uint8_t* glyph = findGlyphCols(marqueeWord[charIdx]);
    uint8_t colBits = glyph[colInChar];
    for (uint8_t r = 0; r < 7; r++) {
      if (colBits & (1 << r)) {
        setPixel((int8_t)r, (int8_t)screenCol, 1);
      }
    }
  }
  flushMatrix();

  marqueeOffset++;
  if (marqueeOffset > (int16_t)marqueePixelLen) {
    enterState(MCU_IDLE);
  }
}

void updateMatrixAnimation() {
  unsigned long now = millis();
  unsigned long interval = 90;

  switch (currentState) {
    case MCU_IDLE:
      interval = 110;
      break;
    case MCU_ARMED:
      interval = 180;
      break;
    case MCU_BUSY:
      interval = 65;
      break;
    case MCU_NO_TEXT:
    case MCU_OK_HOLD:
      interval = 120;
      break;
    case MCU_MARQUEE:
      interval = 85;
      break;
  }

  if (lastAnimMs != 0 && (now - lastAnimMs < interval)) return;
  lastAnimMs = now;

  switch (currentState) {
    case MCU_IDLE:
      renderIdleFrame();
      break;
    case MCU_ARMED:
      renderArmedFrame();
      break;
    case MCU_BUSY:
      renderBusyFrame();
      break;
    case MCU_NO_TEXT:
      renderNoTextFrame();
      break;
    case MCU_OK_HOLD:
      renderOkHoldFrame();
      break;
    case MCU_MARQUEE:
      renderMarqueeFrame();
      break;
  }
}

// ==========================================
// RouterBridge RPC 註冊函式 (供 Linux 端呼叫)
// ==========================================
bool rpc_set_state(String state) {
  state.trim();
  state.toUpperCase();
  if (state == "IDLE") {
    enterState(MCU_IDLE);
    return true;
  }
  if (state == "ARMED") {
    enterState(MCU_ARMED);
    return true;
  }
  if (state == "BUSY") {
    enterState(MCU_BUSY);
    return true;
  }
  if (state == "OK") {
    enterState(MCU_OK_HOLD);
    return true;
  }
  return false;
}

bool rpc_show_word(String word) {
  word.trim();
  if (word.length() == 0) return false;
  if (word.equalsIgnoreCase("NO_TEXT")) {
    enterState(MCU_NO_TEXT);
    return true;
  }
  startMarquee(word.c_str());
  return true;
}

void setup() {
  matrix.begin();
  Bridge.begin();
  Bridge.provide("set_state", rpc_set_state);
  Bridge.provide("show_word", rpc_show_word);
  enterState(MCU_IDLE);
}

void loop() {
  updateMatrixAnimation();
}
