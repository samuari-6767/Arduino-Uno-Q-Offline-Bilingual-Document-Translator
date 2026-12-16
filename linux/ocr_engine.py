import csv
import os
import re
import subprocess
import threading
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from typing import List, Tuple

import cv2
import numpy as np

try:
    from rapidocr_onnxruntime import RapidOCR
except ImportError as exc:
    RapidOCR = None
    _RAPIDOCR_IMPORT_ERR = exc
else:
    _RAPIDOCR_IMPORT_ERR = None

try:
    import argostranslate.package
    import argostranslate.sbd, argostranslate.translate
    argostranslate.sbd.StanzaSentencizer.split_sentences = lambda self, t: [x.strip() for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()] or [t]
except ImportError as exc:
    argostranslate = None
    _ARGOS_IMPORT_ERR = exc
else:
    _ARGOS_IMPORT_ERR = None

try:
    from zhconv import convert as zhconv_convert
except ImportError:
    from opencc import OpenCC
    _cc = OpenCC("s2twp")
    zhconv_convert = lambda t, _l="zh-tw": _cc.convert(t)

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None


# 常見英文停用詞（過濾無意義連接詞、代名詞、常見動詞助詞）
ENGLISH_STOPWORDS = {
    "about", "above", "after", "again", "against", "almost", "alone", "along",
    "already", "also", "although", "always", "among", "another", "answer",
    "anyone", "anything", "around", "because", "become", "becomes", "before",
    "behind", "being", "below", "between", "beyond", "cannot", "could",
    "doing", "during", "either", "enough", "every", "everyone", "everything",
    "first", "found", "further", "given", "having", "hence", "however",
    "instead", "into", "itself", "large", "later", "least", "might", "more",
    "mostly", "never", "other", "others", "otherwise", "ought", "ourselves",
    "perhaps", "please", "quite", "rather", "really", "regarding", "seems",
    "several", "shall", "should", "since", "small", "someone", "something",
    "sometimes", "still", "taking", "thank", "thanks", "their", "theirs",
    "there", "therefore", "these", "thing", "things", "think", "those",
    "though", "three", "through", "throughout", "today", "together", "toward",
    "towards", "under", "until", "using", "usually", "various", "water",
    "where", "whereas", "whether", "which", "while", "whose", "within",
    "without", "would", "yours", "yourself",
}

CSV_HEADERS = ["timestamp", "source_text", "zh_tw_translation", "core_word"]


@dataclass
class AnalysisResult:
    has_text: bool
    source_text: str
    zh_tw_translation: str
    core_word: str
    timestamp: str


def contains_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def to_traditional_chinese(text: str) -> str:
    if not text:
        return ""
    if zhconv_convert is not None:
        return zhconv_convert(text, "zh-tw")
    return text


def select_core_word(text: str) -> str:
    """從英文辨識結果挑選 1 個最具代表性的核心單字（長度 >= 5，排除停用詞），轉大寫英數。"""
    if not text:
        return "VOCAB"

    raw_tokens = re.findall(r"[A-Za-z][A-Za-z0-9'-]*", text)
    cleaned_tokens: List[str] = []
    for tok in raw_tokens:
        alnum = re.sub(r"[^A-Za-z0-9]", "", tok)
        if not alnum:
            continue
        if not re.search(r"[A-Za-z]", alnum):
            continue
        cleaned_tokens.append(alnum)

    # 優先篩選長度 >= 5 且不在停用詞表中的單字
    candidates = [
        t for t in cleaned_tokens
        if len(t) >= 5 and t.lower() not in ENGLISH_STOPWORDS
    ]

    if not candidates:
        candidates = [
            t for t in cleaned_tokens
            if len(t) >= 3 and t.lower() not in ENGLISH_STOPWORDS
        ]

    if not candidates:
        return "DOCUMENT"

    freq = Counter(t.lower() for t in candidates)

    def score_word(word_lower: str) -> Tuple[float, int, str]:
        length_weight = min(len(word_lower), 14) / 10.0
        return (freq[word_lower] * (1.0 + length_weight), len(word_lower), word_lower)

    best_lower = max(freq.keys(), key=score_word)
    core = re.sub(r"[^A-Z0-9]", "", best_lower.upper())
    return core[:24] if core else "DOCUMENT"


class OfflineTTS:
    """100% 離線語音播報（優先 pyttsx3 + espeak-ng，失敗時自動降級直接呼叫 espeak-ng）。"""

    def __init__(self, alsa_card: int = 0):
        self._lock = threading.Lock()
        self.alsa_card = alsa_card
        self._configure_alsa_env()

    def _configure_alsa_env(self) -> None:
        os.environ.setdefault("ALSA_CARD", str(self.alsa_card))

    def _speak_with_pyttsx3(self, text: str, lang_hint: str) -> bool:
        if pyttsx3 is None or not text.strip():
            return False
        engine = None
        try:
            engine = pyttsx3.init(driverName="espeak")
            engine.setProperty("rate", 145 if lang_hint == "en" else 160)
            engine.setProperty("volume", 1.0)

            voices = engine.getProperty("voices") or []
            target_id = None
            for v in voices:
                vid = (getattr(v, "id", "") or "").lower()
                vname = (getattr(v, "name", "") or "").lower()
                if lang_hint == "zh" and any(k in vid or k in vname for k in ("zh", "cmn", "cantonese", "chinese")):
                    target_id = v.id
                    break
                if lang_hint == "en" and ("en" in vid or "english" in vname):
                    target_id = v.id
                    break
            if target_id:
                engine.setProperty("voice", target_id)

            engine.say(text)
            engine.runAndWait()
            return True
        except Exception as exc:
            print(f"[TTS][pyttsx3] 播報異常，切換至 espeak-ng 指令備援: {exc}")
            return False
        finally:
            if engine is not None:
                try:
                    engine.stop()
                except Exception:
                    pass

    def _speak_with_espeak_cli(self, text: str, lang_hint: str) -> None:
        if not text.strip():
            return
        voice = "en-us" if lang_hint == "en" else "zh"
        speed = "145" if lang_hint == "en" else "160"
        try:
            subprocess.run(
                ["espeak-ng", "-v", voice, "-s", speed, text],
                check=False,
                timeout=15,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as exc:
            print(f"[TTS][espeak-ng] 語音輸出失敗（請確認 ALSA card {self.alsa_card}）: {exc}")

    def speak_sequence(self, core_word: str, zh_translation: str) -> None:
        with self._lock:
            if core_word:
                if not self._speak_with_pyttsx3(core_word, "en"):
                    self._speak_with_espeak_cli(core_word, "en")
                time.sleep(0.25)

            if zh_translation:
                spoken_zh = zh_translation[:120]
                if not self._speak_with_pyttsx3(spoken_zh, "zh"):
                    self._speak_with_espeak_cli(spoken_zh, "zh")


class BilingualDocumentEngine:
    """整合離線 OCR、離線翻譯、核心單字篩選、CSV 歷史紀錄與 TTS。"""

    def __init__(self, csv_path: str = "vocab_history.csv", alsa_card: int = 0):
        self.csv_path = csv_path
        self.tts = OfflineTTS(alsa_card=alsa_card)
        self._ocr = None
        self._en_zh_translator = None

        self._init_csv()
        self._init_ocr()
        self._init_translator()

    def _init_csv(self) -> None:
        csv_dir = os.path.dirname(os.path.abspath(self.csv_path))
        if csv_dir:
            os.makedirs(csv_dir, exist_ok=True)
        if not os.path.exists(self.csv_path) or os.path.getsize(self.csv_path) == 0:
            with open(self.csv_path, mode="w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(CSV_HEADERS)

    def _init_ocr(self) -> None:
        if RapidOCR is None:
            raise RuntimeError(
                f"無法載入 rapidocr-onnxruntime，請先執行 setup_offline.sh 安裝相依套件: {_RAPIDOCR_IMPORT_ERR}"
            )
        self._ocr = RapidOCR()

    def _init_translator(self) -> None:
        if argostranslate is None:
            print(f"[Translator] 未安裝 argostranslate ({_ARGOS_IMPORT_ERR})，將以原文模式運作。")
            return
        try:
            installed_languages = argostranslate.translate.get_installed_languages()
            en_lang = next((lang for lang in installed_languages if lang.code == "en"), None)
            zh_lang = next((lang for lang in installed_languages if lang.code.startswith("zh")), None)
            if en_lang and zh_lang:
                self._en_zh_translator = en_lang.get_translation(zh_lang)
            if self._en_zh_translator is None:
                print("[Translator] 警告：找不到離線 en->zh 模型，請執行 setup_offline.sh 下載語言包。")
        except Exception as exc:
            print(f"[Translator] 初始化翻譯模型失敗: {exc}")

    @staticmethod
    def _preprocess_roi(roi_bgr: np.ndarray) -> np.ndarray:
        if roi_bgr is None or roi_bgr.size == 0:
            return roi_bgr
        h, w = roi_bgr.shape[:2]
        if max(h, w) < 640:
            scale = 640.0 / max(h, w)
            roi_bgr = cv2.resize(roi_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
        return roi_bgr

    def recognize_text(self, roi_bgr: np.ndarray) -> str:
        if self._ocr is None or roi_bgr is None or roi_bgr.size == 0:
            return ""
        try:
            processed = self._preprocess_roi(roi_bgr)
            result, _ = self._ocr(processed)
            if not result:
                return ""

            valid_items = []
            for item in result:
                box, text, score = item[0], str(item[1]).strip(), float(item[2])
                if not text or score < 0.45:
                    continue
                ys = [pt[1] for pt in box]
                xs = [pt[0] for pt in box]
                valid_items.append((sum(ys) / len(ys), sum(xs) / len(xs), text))

            if not valid_items:
                return ""

            valid_items.sort(key=lambda x: (round(x[0] / 18.0), x[1]))
            lines = [item[2] for item in valid_items]
            return "\n".join(lines).strip()
        except Exception as exc:
            print(f"[OCR] 辨識發生例外: {exc}")
            return ""

    def translate_to_zh_tw(self, text: str) -> str:
        if not text:
            return ""

        has_chinese = contains_cjk(text)
        has_english = bool(re.search(r"[A-Za-z]{2,}", text))

        if has_chinese and not has_english:
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            organized = "；".join(lines)
            return to_traditional_chinese(organized)

        if has_chinese and has_english:
            translated_lines: List[str] = []
            for raw_line in text.splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                if contains_cjk(line):
                    translated_lines.append(to_traditional_chinese(line))
                elif self._en_zh_translator is not None:
                    try:
                        zh = self._en_zh_translator.translate(line)
                        translated_lines.append(to_traditional_chinese(zh))
                    except Exception:
                        translated_lines.append(line)
                else:
                    translated_lines.append(line)
            return "\n".join(translated_lines)

        if self._en_zh_translator is None:
            return "[未安裝離線 en->zh 翻譯模型]"

        try:
            joined = re.sub(r"\s+", " ", text).strip()
            zh_raw = self._en_zh_translator.translate(joined)
            return to_traditional_chinese(zh_raw)
        except Exception as exc:
            print(f"[Translator] 離線翻譯失敗: {exc}")
            return "[離線翻譯失敗]"

    def append_history(self, timestamp: str, source_text: str, zh_tw: str, core_word: str) -> None:
        compact_src = re.sub(r"\s+", " ", source_text).strip()
        compact_zh = re.sub(r"\s+", " ", zh_tw).strip()
        try:
            with open(self.csv_path, mode="a", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([timestamp, compact_src, compact_zh, core_word])
        except Exception as exc:
            print(f"[CSV] 寫入 {self.csv_path} 失敗: {exc}")

    def load_recent_history(self, limit: int = 5) -> List[dict]:
        if not os.path.exists(self.csv_path):
            return []
        rows: List[dict] = []
        try:
            with open(self.csv_path, mode="r", newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("core_word") or row.get("source_text"):
                        rows.append(row)
        except Exception as exc:
            print(f"[CSV] 讀取歷史紀錄失敗: {exc}")
            return []
        return list(reversed(rows[-limit:]))

    def process_roi(self, roi_bgr: np.ndarray, speak: bool = True) -> AnalysisResult:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        source_text = self.recognize_text(roi_bgr)
        if not source_text:
            return AnalysisResult(
                has_text=False,
                source_text="",
                zh_tw_translation="",
                core_word="NO_TEXT",
                timestamp=timestamp,
            )

        zh_tw = self.translate_to_zh_tw(source_text)
        core_word = select_core_word(source_text)
        self.append_history(timestamp, source_text, zh_tw, core_word)

        if speak:
            self.tts.speak_sequence(core_word, zh_tw)

        return AnalysisResult(
            has_text=True,
            source_text=source_text,
            zh_tw_translation=zh_tw,
            core_word=core_word,
            timestamp=timestamp,
        )
