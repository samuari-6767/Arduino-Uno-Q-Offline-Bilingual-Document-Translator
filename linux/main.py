import math
import os
import signal
import sys
import threading
import time
from enum import Enum
from typing import List, Optional, Tuple

import cv2
mp = None
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import serial

from ocr_engine import AnalysisResult, BilingualDocumentEngine


# =========================
# 系統硬體與狀態機參數設定
# =========================
VIDEO_DEVICE_INDEX = 0  # /dev/video0
SERIAL_PORT = "/dev/ttyHS1"
SERIAL_BAUD = 115200
ALSA_CARD = 0

ROI_RATIO = 0.70            # 畫面中央 70% 對準框
PALM_HOLD_SECONDS = 0.8     # 五指張開維持 0.8 秒觸發快門
EXIT_BUFFER_SECONDS = 1.0   # 退場緩衝等待 1.0 秒
GRAB_FLUSH_COUNT = 5        # 呼叫 cap.grab() 連續丟棄 5 幀舊緩衝
NO_TEXT_HOLD_SECONDS = 2.0  # 無文字提示停留 2.0 秒自動回 IDLE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "vocab_history.csv")
WINDOW_NAME = "Arduino Uno Q - AIoT Bilingual Terminal"


class SystemState(str, Enum):
    IDLE = "IDLE"
    ARMED = "ARMED"
    BUSY = "BUSY"
    NO_TEXT = "NO_TEXT"
    FEEDBACK = "FEEDBACK"


class SerialBridge:
    SOCK_PATH = "/var/run/arduino-router.sock"

    def __init__(self, port: str = "", baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.connected = False
        self._msgid = 1
        self.connect()

    def connect(self) -> bool:
        import os
        self.connected = os.path.exists(self.SOCK_PATH)
        return self.connected

    @staticmethod
    def _pack_str(text: str) -> bytes:
        b = text.encode("utf-8")
        n = len(b)
        if n <= 31:
            return bytes([0xA0 | n]) + b
        if n <= 255:
            return bytes([0xD9, n]) + b
        return bytes([0xDA]) + n.to_bytes(2, "big") + b

    def _rpc_call(self, method: str, arg: str) -> bool:
        import socket
        msgid = self._msgid
        self._msgid = (self._msgid % 120) + 1
        payload = bytes([0x94, 0x00, msgid]) + self._pack_str(method) + bytes([0x91]) + self._pack_str(arg)
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(2.0)
            sock.connect(self.SOCK_PATH)
            sock.sendall(payload)
            resp = sock.recv(256)
        return len(resp) > 0 and (0xC3 in resp[-2:])

    def send_command(self, cmd: str) -> bool:
        if not self.connected and not self.connect():
            return False
        try:
            if cmd.startswith("STATE:"):
                state = cmd.split(":", 1)[1].strip()
                return self._rpc_call("set_state", state)
            if cmd.startswith("WORD:"):
                word = cmd.split(":", 1)[1].strip()
                return self._rpc_call("show_word", word)
            return False
        except Exception as e:
            print(f"[RouterSocket RPC] Call failed ({cmd}): {e}")
            return False

    def close(self) -> None:
        self.connected = False


class _LandmarkPt:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y


class OpenPalmDetector:
    def __init__(self):
        pass

    def detect_open_palm(self, frame_bgr: np.ndarray) -> Tuple[bool, Optional[List]]:
        h, w = 240, 320
        small = cv2.resize(frame_bgr, (w, h))
        blurred = cv2.GaussianBlur(small, (5, 5), 0)
        ycrcb = cv2.cvtColor(blurred, cv2.COLOR_BGR2YCrCb)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
        mask1 = cv2.inRange(ycrcb, np.array([0, 133, 77], dtype=np.uint8), np.array([255, 173, 127], dtype=np.uint8))
        mask2 = cv2.inRange(hsv, np.array([0, 30, 50], dtype=np.uint8), np.array([25, 220, 255], dtype=np.uint8))
        mask = cv2.bitwise_and(mask1, mask2)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return False, None
        cnt = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(cnt)
        if area < 3500 or area > (w * h * 0.65):
            return False, None
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw < 40 or bh < 40:
            return False, None
        hull_idx = cv2.convexHull(cnt, returnPoints=False)
        if hull_idx is None or len(hull_idx) < 5:
            return False, None
        defects = cv2.convexityDefects(cnt, hull_idx)
        if defects is None:
            return False, None
        valleys = 0
        pts = [_LandmarkPt((x + bw * 0.5) / w, (y + bh * 0.5) / h)]
        for i in range(defects.shape[0]):
            s_idx, e_idx, f_idx, depth = defects[i, 0]
            if depth / 256.0 < bh * 0.16:
                continue
            sp = cnt[s_idx][0]
            ep = cnt[e_idx][0]
            fp = cnt[f_idx][0]
            a = math.hypot(ep[0] - sp[0], ep[1] - sp[1])
            b = math.hypot(fp[0] - sp[0], fp[1] - sp[1])
            c = math.hypot(ep[0] - fp[0], ep[1] - fp[1])
            if b * c == 0:
                continue
            cos_ang = max(-1.0, min(1.0, (b * b + c * c - a * a) / (2.0 * b * c)))
            angle = math.degrees(math.acos(cos_ang))
            if angle < 85.0:
                valleys += 1
                pts.append(_LandmarkPt(float(sp[0]) / w, float(sp[1]) / h))
        if valleys >= 4:
            return True, pts
        return False, None

    def close(self) -> None:
        pass


class CJKRenderer:
    """使用 Pillow 在 OpenCV 影像上繪製清晰繁體中文介面。"""

    FONT_CANDIDATES = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/arphic/uming.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]

    def __init__(self):
        self.font_path = next((p for p in self.FONT_CANDIDATES if os.path.exists(p)), None)
        self._fonts = {}

    def get_font(self, size: int) -> ImageFont.ImageFont:
        if size not in self._fonts:
            if self.font_path:
                try:
                    self._fonts[size] = ImageFont.truetype(self.font_path, size=size)
                except Exception:
                    self._fonts[size] = ImageFont.load_default()
            else:
                self._fonts[size] = ImageFont.load_default()
        return self._fonts[size]

    @staticmethod
    def wrap_text(text: str, draw: ImageDraw.ImageDraw, font: ImageFont.ImageFont, max_width: int, max_lines: int) -> List[str]:
        if not text:
            return []
        lines: List[str] = []
        for para in text.splitlines():
            para = para.strip()
            if not para:
                continue
            current = ""
            for ch in para:
                candidate = current + ch
                bbox = draw.textbbox((0, 0), candidate, font=font)
                if (bbox[2] - bbox[0]) <= max_width:
                    current = candidate
                else:
                    if current:
                        lines.append(current)
                    current = ch
                    if len(lines) >= max_lines:
                        break
            if current and len(lines) < max_lines:
                lines.append(current)
            if len(lines) >= max_lines:
                break
        return lines[:max_lines]


def compute_roi_box(frame_w: int, frame_h: int, ratio: float = ROI_RATIO) -> Tuple[int, int, int, int]:
    roi_w = int(frame_w * ratio)
    roi_h = int(frame_h * ratio)
    x1 = (frame_w - roi_w) // 2
    y1 = (frame_h - roi_h) // 2
    return x1, y1, x1 + roi_w, y1 + roi_h


def open_camera_with_retry(device_idx: int = VIDEO_DEVICE_INDEX) -> Optional[cv2.VideoCapture]:
    for backend in (cv2.CAP_V4L2, cv2.CAP_ANY):
        cap = cv2.VideoCapture(device_idx, backend)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return cap
        cap.release()
    return None


def draw_hand_skeleton(frame: np.ndarray, hand_lm, color=(0, 255, 255)) -> None:
    if not hand_lm:
        return
    h, w = frame.shape[:2]
    for pt in hand_lm:
        cx, cy = int(pt.x * w), int(pt.y * h)
        cv2.circle(frame, (cx, cy), 3, color, -1)


def render_ui(
    frame_bgr: np.ndarray,
    state: SystemState,
    roi_box: Tuple[int, int, int, int],
    hold_progress: float,
    exit_remaining: float,
    serial_ok: bool,
    last_result: Optional[AnalysisResult],
    recent_history: List[dict],
    cjk: CJKRenderer,
) -> np.ndarray:
    canvas = frame_bgr.copy()
    h, w = canvas.shape[:2]
    x1, y1, x2, y2 = roi_box

    if state == SystemState.ARMED:
        roi_color = (0, 0, 255)
    elif state == SystemState.BUSY:
        roi_color = (0, 180, 255)
    elif state == SystemState.NO_TEXT:
        roi_color = (0, 100, 255)
    else:
        roi_color = (0, 230, 80)

    cv2.rectangle(canvas, (x1, y1), (x2, y2), roi_color, 3)

    overlay = canvas.copy()
    cv2.rectangle(overlay, (0, 0), (w, 54), (15, 20, 28), -1)

    panel_w = max(360, int(w * 0.34))
    show_panel = last_result is not None and last_result.has_text
    if show_panel:
        cv2.rectangle(overlay, (w - panel_w, 54), (w, h), (18, 22, 30), -1)

    if state in (SystemState.ARMED, SystemState.BUSY, SystemState.NO_TEXT):
        banner_h = 64
        cv2.rectangle(
            overlay,
            (x1, y1 - banner_h if y1 > banner_h else y1),
            (x2, y1 if y1 > banner_h else y1 + banner_h),
            (20, 20, 20),
            -1,
        )

    canvas = cv2.addWeighted(overlay, 0.72, canvas, 0.28, 0)

    if hold_progress > 0.0 and state in (SystemState.IDLE, SystemState.FEEDBACK):
        bar_w = int((x2 - x1) * min(hold_progress, 1.0))
        cv2.rectangle(canvas, (x1, y2 + 8), (x2, y2 + 24), (50, 50, 50), -1)
        cv2.rectangle(canvas, (x1, y2 + 8), (x1 + bar_w, y2 + 24), (0, 240, 120), -1)

    pil_img = Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_img)

    font_title = cjk.get_font(22)
    font_banner = cjk.get_font(26)
    font_word = cjk.get_font(30)
    font_body = cjk.get_font(18)
    font_small = cjk.get_font(15)

    serial_badge = "MCU: 已連線" if serial_ok else "MCU: 離線重試中"
    top_text = f"狀態: {state.value}  |  {serial_badge}  |  張開手掌維持 0.8s 掃描 (ESC 離開)"
    draw.text((18, 14), top_text, font=font_title, fill=(235, 245, 255))

    if hold_progress > 0.0 and state in (SystemState.IDLE, SystemState.FEEDBACK):
        pct = int(min(hold_progress, 1.0) * 100)
        draw.text((x1, min(y2 + 28, h - 32)), f"手勢鎖定中... {pct}%", font=font_body, fill=(100, 255, 160))

    banner_y = y1 - 52 if y1 > 64 else y1 + 12
    if state == SystemState.ARMED:
        draw.text(
            (x1 + 14, banner_y),
            f"手勢確認，請移開手部 ({exit_remaining:.1f}s)",
            font=font_banner,
            fill=(255, 80, 80),
        )
    elif state == SystemState.BUSY:
        draw.text(
            (x1 + 14, banner_y),
            "正在執行離線 OCR、翻譯與語音播報...",
            font=font_banner,
            fill=(255, 210, 70),
        )
    elif state == SystemState.NO_TEXT:
        draw.text(
            (x1 + 14, banner_y),
            "未偵測到文字，2 秒後返回待機...",
            font=font_banner,
            fill=(255, 120, 90),
        )

    if show_panel and last_result is not None:
        px = w - panel_w + 16
        max_text_w = panel_w - 32
        py = 68

        draw.rectangle([px - 6, py, w - 12, py + 74], outline=(70, 200, 255), width=2)
        draw.text((px + 4, py + 6), "本輪核心單字", font=font_small, fill=(130, 220, 255))
        draw.text((px + 4, py + 28), last_result.core_word, font=font_word, fill=(255, 245, 120))
        py += 86

        draw.text((px, py), "辨識原文：", font=font_small, fill=(150, 220, 170))
        py += 22
        src_lines = cjk.wrap_text(last_result.source_text, draw, font_body, max_text_w, max_lines=4)
        for ln in src_lines:
            draw.text((px, py), ln, font=font_body, fill=(235, 235, 235))
            py += 24
        py += 10

        draw.text((px, py), "繁體中文翻譯：", font=font_small, fill=(255, 200, 120))
        py += 22
        zh_lines = cjk.wrap_text(last_result.zh_tw_translation, draw, font_body, max_text_w, max_lines=5)
        for ln in zh_lines:
            draw.text((px, py), ln, font=font_body, fill=(255, 255, 255))
            py += 24
        py += 14

        draw.line([(px, py), (w - 16, py)], fill=(90, 100, 120), width=1)
        py += 8
        draw.text((px, py), "最近 5 筆單字紀錄：", font=font_small, fill=(170, 200, 255))
        py += 22
        for idx, row in enumerate(recent_history[:5], start=1):
            if py > h - 24:
                break
            cw = row.get("core_word", "")
            zh = row.get("zh_tw_translation", "")
            entry = f"{idx}. {cw} - {zh}"
            trimmed = cjk.wrap_text(entry, draw, font_small, max_text_w, max_lines=1)
            if trimmed:
                draw.text((px, py), trimmed[0], font=font_small, fill=(205, 215, 225))
            py += 22

    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)


def main() -> int:
    running = True

    def handle_sigint(_sig, _frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, handle_sigint)
    signal.signal(signal.SIGTERM, handle_sigint)

    print("[System] 初始化離線 OCR / 翻譯 / TTS 引擎...")
    engine = BilingualDocumentEngine(csv_path=CSV_PATH, alsa_card=ALSA_CARD)
    serial_bridge = SerialBridge(port=SERIAL_PORT, baudrate=SERIAL_BAUD)
    palm_detector = OpenPalmDetector()
    cjk_renderer = CJKRenderer()

    cap = open_camera_with_retry(VIDEO_DEVICE_INDEX)
    if cap is None:
        print("[Camera] 錯誤：無法開啟 /dev/video0，請確認 USB Webcam 已接妥。")
        return 1

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    state = SystemState.IDLE
    serial_bridge.send_command("STATE:IDLE")

    palm_hold_start: Optional[float] = None
    armed_start_ts: float = 0.0
    no_text_start_ts: float = 0.0
    last_serial_ping_ts: float = time.monotonic()

    worker_thread: Optional[threading.Thread] = None
    worker_lock = threading.Lock()
    pending_result: Optional[AnalysisResult] = None

    last_result: Optional[AnalysisResult] = None
    recent_history: List[dict] = engine.load_recent_history(limit=5)
    cam_fail_count = 0

    try:
        while running:
            ret, frame = cap.read()
            if not ret or frame is None:
                cam_fail_count += 1
                if cam_fail_count >= 15:
                    print("[Camera] 讀取影像連續失敗，嘗試重新開啟 /dev/video0...")
                    cap.release()
                    time.sleep(0.5)
                    new_cap = open_camera_with_retry(VIDEO_DEVICE_INDEX)
                    if new_cap is not None:
                        cap = new_cap
                    cam_fail_count = 0
                if cv2.waitKey(30) & 0xFF in (27, ord("q")):
                    break
                continue
            cam_fail_count = 0

            h, w = frame.shape[:2]
            roi_box = compute_roi_box(w, h, ROI_RATIO)
            now = time.monotonic()

            if not serial_bridge.connected and (now - last_serial_ping_ts >= 2.5):
                last_serial_ping_ts = now
                if serial_bridge.connect():
                    serial_bridge.send_command(f"STATE:{state.value}")

            hold_progress = 0.0
            exit_remaining = 0.0

            if state in (SystemState.IDLE, SystemState.FEEDBACK):
                is_open, hand_lm = palm_detector.detect_open_palm(frame)
                if hand_lm is not None:
                    draw_hand_skeleton(frame, hand_lm)

                if is_open:
                    if palm_hold_start is None:
                        palm_hold_start = now
                    elapsed = now - palm_hold_start
                    hold_progress = min(elapsed / PALM_HOLD_SECONDS, 1.0)
                    if elapsed >= PALM_HOLD_SECONDS:
                        palm_hold_start = None
                        state = SystemState.ARMED
                        armed_start_ts = now
                        serial_bridge.send_command("STATE:ARMED")
                else:
                    palm_hold_start = None

            elif state == SystemState.ARMED:
                elapsed_exit = now - armed_start_ts
                exit_remaining = max(0.0, EXIT_BUFFER_SECONDS - elapsed_exit)
                if elapsed_exit >= EXIT_BUFFER_SECONDS:
                    for _ in range(GRAB_FLUSH_COUNT):
                        cap.grab()
                    ok_clean, clean_frame = cap.retrieve()
                    if not ok_clean or clean_frame is None:
                        ok_clean, clean_frame = cap.read()

                    if ok_clean and clean_frame is not None:
                        x1, y1, x2, y2 = roi_box
                        roi_crop = clean_frame[y1:y2, x1:x2].copy()
                        state = SystemState.BUSY
                        serial_bridge.send_command("STATE:BUSY")

                        def _run_analysis(crop_img: np.ndarray) -> None:
                            nonlocal pending_result
                            res = engine.process_roi(crop_img, speak=True)
                            with worker_lock:
                                pending_result = res

                        worker_thread = threading.Thread(
                            target=_run_analysis,
                            args=(roi_crop,),
                            daemon=True,
                        )
                        worker_thread.start()
                    else:
                        state = SystemState.IDLE
                        serial_bridge.send_command("STATE:IDLE")

            elif state == SystemState.BUSY:
                finished_res: Optional[AnalysisResult] = None
                with worker_lock:
                    if pending_result is not None:
                        finished_res = pending_result
                        pending_result = None

                if finished_res is not None:
                    if not finished_res.has_text:
                        serial_bridge.send_command("WORD:NO_TEXT")
                        state = SystemState.NO_TEXT
                        no_text_start_ts = now
                    else:
                        last_result = finished_res
                        recent_history = engine.load_recent_history(limit=5)
                        serial_bridge.send_command(f"WORD:{finished_res.core_word}")
                        state = SystemState.FEEDBACK

            elif state == SystemState.NO_TEXT:
                if now - no_text_start_ts >= NO_TEXT_HOLD_SECONDS:
                    state = SystemState.IDLE
                    serial_bridge.send_command("STATE:IDLE")

            ui_frame = render_ui(
                frame_bgr=frame,
                state=state,
                roi_box=roi_box,
                hold_progress=hold_progress,
                exit_remaining=exit_remaining,
                serial_ok=serial_bridge.connected,
                last_result=last_result,
                recent_history=recent_history,
                cjk=cjk_renderer,
            )
            cv2.imshow(WINDOW_NAME, ui_frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                break

    finally:
        print("[System] 正在釋放硬體資源...")
        palm_detector.close()
        cap.release()
        serial_bridge.close()
        cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    sys.exit(main())
