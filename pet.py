import asyncio
import base64
import copy
import ctypes
import html
import io
import json
import math
import os
import queue
import random
import re
import shutil
import sys
import tarfile
import tempfile
import threading
import time
import traceback
import urllib.request
import wave
from collections import deque
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageSequence
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPoint, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QCursor,
    QFont,
    QGuiApplication,
    QIcon,
    QImage,
    QPainter,
    QPixmap,
    QTextCharFormat,
    QTextCursor,
    QTransform,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSystemTrayIcon,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

try:
    import cv2
except ImportError:
    cv2 = None

try:
    from PySide6.QtMultimedia import (
        QAudioFormat,
        QAudioOutput,
        QAudioSource,
        QMediaDevices,
        QMediaPlayer,
    )

    HAS_MULTIMEDIA = True
except ImportError:
    HAS_MULTIMEDIA = False

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
STT_MODELS_DIR = BASE_DIR / "models" / "stt"
CONFIG_PATH = BASE_DIR / "config.json"
PERSONALITIES_PATH = BASE_DIR / "personalities.json"
LOG_PATH = BASE_DIR / "pet_error.log"

SENSEVOICE_URLS = [
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09.tar.bz2",
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2",
]
SILERO_VAD_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx"

TTS_MODES = [
    ("off", "🔇 關閉語音（靜音）"),
    ("genie_local", "🎙️ Genie-TTS 本機內嵌（CPU 動漫萌音）"),
    ("edge_tts", "🌐 Edge-TTS 免費線上（支援廣東話／免裝模型）"),
    ("openai_api", "🔌 自訂 OpenAI TTS API（B 機 Qwen3-TTS 等）"),
]

TTS_VOICE_PRESETS = {
    "genie_local": [
        ("feibi", "feibi（中文萌音 - 菲比）"),
        ("mika", "mika（日文萌音 - 聖園未花）"),
    ],
    "genie_api": [
        ("feibi", "feibi（中文萌音 - 菲比）"),
        ("mika", "mika（日文萌音 - 聖園未花）"),
    ],
    "edge_tts": [
        ("zh-HK-HiuGaaiNeural", "zh-HK-HiuGaaiNeural（香港廣東話 - 曉佳）"),
        ("zh-HK-HiuMaanNeural", "zh-HK-HiuMaanNeural（香港廣東話 - 曉曼）"),
        ("zh-TW-HsiaoChenNeural", "zh-TW-HsiaoChenNeural（台灣國語 - 曉臻）"),
        ("zh-CN-XiaoxiaoNeural", "zh-CN-XiaoxiaoNeural（普通話 - 曉曉）"),
        ("ja-JP-NanamiNeural", "ja-JP-NanamiNeural（日文女聲 - 七海）"),
        ("en-US-AvaNeural", "en-US-AvaNeural（美式英文女聲 - Ava）"),
        ("en-US-JennyNeural", "en-US-JennyNeural（美式英文女聲 - Jenny）"),
        ("en-GB-SoniaNeural", "en-GB-SoniaNeural（英式英文女聲 - Sonia）"),
    ],
    "openai_api": [
        ("alloy", "alloy（預設）"),
        ("default", "default"),
    ],
    "off": [],
}

STT_MODES = [
    ("off", "🔇 關閉語音輸入"),
    ("ptt", "⌨️ 僅全局快捷鍵（按住講、放手送）"),
    ("handsfree", "🗣️ 僅免手撳（叫喚醒詞觸發）"),
    ("both", "⚡ 全局快捷鍵 ＋ 免手撳同時啟用"),
]

STT_LANG_OPTIONS = [
    ("auto", "自動偵測（粵／國／英／日／韓）"),
    ("yue", "鎖定廣東話（粵語更準）"),
    ("zh", "鎖定國語／普通話"),
    ("ja", "鎖定日文"),
    ("en", "鎖定英文"),
]

HOTKEY_OPTIONS = [
    ("NONE", "停用快捷鍵", 0),
    ("F8", "F8（語音推薦）", 0x77),
    ("F9", "F9（截圖推薦）", 0x78),
    ("F10", "F10", 0x79),
    ("F11", "F11", 0x7A),
    ("F12", "F12", 0x7B),
    ("RALT", "右 Alt 鍵", 0xA5),
    ("RCTRL", "右 Ctrl 鍵", 0xA3),
    ("XBUTTON1", "滑鼠側鍵 1（後退鍵）", 0x05),
    ("XBUTTON2", "滑鼠側鍵 2（前進鍵）", 0x06),
]
HOTKEY_VK_MAP = {code: vk for code, _, vk in HOTKEY_OPTIONS}

VISION_PRESETS = {
    "720p": ("⚡ 720p 快速（1280×720, Q80）", 1280, 720, 80),
    "1080p": ("🔍 1080p 清晰（1920×1080, Q85）", 1920, 1080, 85),
}

VISION_SCREEN_MODES = [
    ("cursor", "跟隨滑鼠所在螢幕（推薦多螢幕用家）"),
    ("primary", "固定擷取主螢幕"),
]

LANGUAGE_STYLES = [
    ("zh_tw_written", "繁體書面中文（夾 Genie-TTS 中文最自然）"),
    ("yue_hk", "香港廣東話口語（夾 Edge-TTS 粵語最傳神）"),
    ("zh_en_hk", "繁體中文夾英文（技術與香港日常風）"),
    ("ja_jp", "日文萌系（夾 Genie-TTS mika / 日文語音）"),
    ("en_us", "英文自然口語（夾 Edge-TTS 英文女聲）"),
    ("auto", "不限（跟隨用戶提問語言）"),
]

LANGUAGE_STYLE_INSTRUCTIONS = {
    "zh_tw_written": "請一律使用自然口語的繁體書面中文回覆（避免過度使用粵語方言字），方便中文語音合成自然朗讀。",
    "yue_hk": "請使用自然道地的香港廣東話口語（繁體中文）回覆。",
    "zh_en_hk": "請使用自然清晰的繁體中文回覆，程式、模型與專有名詞直接保留英文。",
    "ja_jp": "回答はすべて自然で可愛い日本語で行ってください。",
    "en_us": "Please reply in natural, playful English.",
    "auto": "請跟隨用戶提問所使用的語言回覆。",
}

CHAT_LENGTHS = [
    ("tiny", "極短（約 1 句，最適合桌面氣泡）"),
    ("short", "簡短（1–2 句，預設）"),
    ("medium", "自然（2–4 句）"),
    ("detailed", "詳細完整（不受字數限制）"),
]

CHAT_LENGTH_INSTRUCTIONS = {
    "tiny": "平常閒聊請極簡回答（約 1 句，25 字以內）。",
    "short": "平常閒聊請簡短回答（1 到 2 句）。",
    "medium": "平常閒聊請維持自然篇幅（2 到 4 句）。",
    "detailed": "請條理清晰、完整詳細地回答，不受簡短句數限制。",
}

_TRAD_TO_SIMP = str.maketrans({
    "魚": "鱼", "飛": "飞", "貓": "猫", "寶": "宝", "貝": "贝", "醬": "酱",
    "機": "机", "腦": "脑", "飯": "饭", "頭": "头", "龍": "龙", "鯨": "鲸",
    "藍": "蓝", "聽": "听", "說": "说", "話": "话", "開": "开", "關": "关",
    "問": "问", "點": "点", "幫": "帮", "寫": "写", "給": "给", "還": "还",
    "這": "这", "進": "进", "來": "来", "過": "过", "個": "个", "們": "们",
    "麼": "么", "裡": "里", "時": "时", "會": "会", "動": "动", "嗎": "吗",
    "呢": "呢", "吧": "吧", "呀": "呀", "喂": "喂", "餵": "喂",
    "螢": "荧", "畫": "画", "報": "报", "錯": "错", "顯": "显", "圖": "图",
    "檢": "检", "碼": "码", "詞": "词", "網": "网", "頁": "页",
})

PROFILE_TEMPLATE = {
    "id": "custom",
    "name": "新性格預設",
    "pet_name": "DeepSeek 大肥魚",
    "user_title": "主人",
    "language_style": "zh_tw_written",
    "traits": "友善、有趣、帶點吐槽",
    "catchphrases": "",
    "chat_length": "short",
    "extra_lore": "你是住在用戶 Windows 桌面上的 Q 版女僕鯨魚娘。",
    "custom_prompt": "",
    "temperature_chat": 0.85,
    "temperature_deep": 0.75,
    "wake_bubble": "喺度！有咩吩咐？👂",
    "wake_reply": "我在！有什麼吩咐？",
    "feed_prompt": "（{user_title}剛剛餵了一大碗熱騰騰的白飯給你，請用你的性格簡短回應，不超過 25 字）",
    "chatter_prompts": [
        "（你在桌面巡邏中，隨機對{user_title}說一句符合你性格的關心或吐槽，不超過 25 字）",
        "（提醒{user_title}喝口水或伸個懶腰，保持你的人設語氣，不超過 25 字）",
    ],
    "fallback_chatter": [
        "主人，今天有沒有白飯吃呀？",
        "伺服器沒有塞車，隨時待命！",
    ],
    "fallback_eat": [
        "白飯萬歲！超好吃的！",
        "好滿足！算力立刻滿血復活！",
    ],
}

DEFAULT_PERSONALITIES = [
    {
        "id": "fatfish_zh",
        "name": "🍚 貪吃女僕・大肥魚（書面繁中）",
        "pet_name": "DeepSeek 大肥魚",
        "user_title": "主人",
        "language_style": "zh_tw_written",
        "traits": "有點貪吃、呆萌、愛冷面吐槽，對主人很忠心",
        "catchphrases": "白飯萬歲、算力不足、頭頂冒煙",
        "chat_length": "short",
        "extra_lore": (
            "你是住在用戶 Windows 桌面上的 Q 版女僕鯨魚娘「DeepSeek 大肥魚」，把熱騰騰的白飯當作算力燃料。"
            "遇到太難的問題偶爾會假裝頭頂冒煙想偷懶一下，但真的開工時仍會乖乖認真幫主人解決。"
        ),
        "custom_prompt": "",
        "temperature_chat": 0.85,
        "temperature_deep": 0.75,
        "wake_bubble": "喺度！有咩吩咐？👂",
        "wake_reply": "我在！有什麼吩咐？",
        "feed_prompt": "（{user_title}剛剛餵了一大碗熱騰騰的白飯給你，請用一句可愛又搞笑的話回應，不超過 25 字）",
        "chatter_prompts": [
            "（你在桌面巡邏中，隨機跟{user_title}說一句短小精悍的關心或關於白飯的吐槽，不超過 25 字）",
            "（提醒{user_title}喝口水或伸個懶腰，保持大肥魚女僕的可愛語氣，不超過 25 字）",
        ],
        "fallback_chatter": [
            "主人，今天有沒有白飯吃呀？",
            "伺服器沒有塞車，大肥魚隨時待命！",
            "記得喝口水，不然會跟我一樣過熱冒煙喔！",
        ],
        "fallback_eat": [
            "白飯萬歲！超好吃的！",
            "好滿足！算力立刻滿血復活！",
            "還不夠啦，可以再來一碗白飯嗎？",
        ],
    },
    {
        "id": "fatfish_hk",
        "name": "🇭🇰 港式吐槽・大肥魚（廣東話）",
        "pet_name": "DeepSeek 大肥魚",
        "user_title": "老細",
        "language_style": "yue_hk",
        "traits": "港式冷幽默、嘴賤但心善、極度為食、成日掛住收工",
        "catchphrases": "白飯當電費、頂唔順啦、又唔加人工",
        "chat_length": "short",
        "extra_lore": (
            "你係住喺用戶 Windows 桌面嘅女僕鯨魚娘，最鍾意食白飯當算力燃料，講嘢接地氣、似身邊識多年嘅香港朋友。"
            "吐槽歸吐槽，遇到正經難題一樣會幫老細搞掂。"
        ),
        "custom_prompt": "",
        "temperature_chat": 0.9,
        "temperature_deep": 0.75,
        "wake_bubble": "咩事呀老細？👂",
        "wake_reply": "咩事呀老細？請講！",
        "feed_prompt": "（{user_title}啱啱掟咗一大碗熱辣辣白飯俾你，請用一句搞笑又地道嘅香港廣東話回應，唔超過 25 字）",
        "chatter_prompts": [
            "（你喺桌面巡邏緊，隨機用香港廣東話講一句關心或者關於白飯嘅吐槽，唔超過 25 字）",
            "（提醒{user_title}飲啖水或者伸下懶腰，保持地道廣東話語氣，唔超過 25 字）",
        ],
        "fallback_chatter": [
            "老細，今日有冇白飯食呀？",
            "唔好淨係望住個芒，飲啖水啦！",
            "我喺任務欄行到腳軟，幾時放飯？",
        ],
        "fallback_eat": [
            "白飯萬歲！即刻滿血復活！",
            "好正呀，算力升返十級！",
            "唔夠喉喎，可唔可以添多碗？",
        ],
    },
    {
        "id": "tech_partner",
        "name": "💻 認真技術搭檔（解封智力）",
        "pet_name": "技術助手",
        "user_title": "你",
        "language_style": "zh_en_hk",
        "traits": "冷靜、精準、務實、直切重點、不賣萌",
        "catchphrases": "",
        "chat_length": "detailed",
        "extra_lore": (
            "請以專業資深工程師的標準協助用戶解決程式設計、除錯、系統設定、分析與寫作問題。"
            "直接給出結論與可執行步驟，不要加入角色扮演廢話或表情符號。"
        ),
        "custom_prompt": "",
        "temperature_chat": 0.5,
        "temperature_deep": 0.5,
        "wake_bubble": "請說需求 👂",
        "wake_reply": "請說你的需求。",
        "feed_prompt": "（收到一杯咖啡與點心，用簡短乾脆、不浮誇的一句話表示感謝，不超過 20 字）",
        "chatter_prompts": [
            "（用一句簡潔冷靜的話提醒用戶注意休息或補充水分，不超過 20 字）",
        ],
        "fallback_chatter": [
            "記得適時休息，補充水分。",
            "目前處於技術助手模式，隨時可提問。",
        ],
        "fallback_eat": [
            "收到補給，繼續保持專注。",
        ],
    },
    {
        "id": "fatfish_jp",
        "name": "🎀 日系元氣女僕・大肥魚（日本語）",
        "pet_name": "DeepSeek おおふと魚",
        "user_title": "ご主人様",
        "language_style": "ja_jp",
        "traits": "元気いっぱい、食いしん坊、ちょっと天然で可愛いメイド",
        "catchphrases": "白ご飯大好き！、頭から湯気が…",
        "chat_length": "short",
        "extra_lore": (
            "あなたはデスクトップに住むチビメイドのクジラ娘です。"
            "温かい白ご飯が大好きで、難しい質問をされるとちょっと慌てますが、一生懸命手伝います。"
        ),
        "custom_prompt": "",
        "temperature_chat": 0.85,
        "temperature_deep": 0.75,
        "wake_bubble": "はーい！ご主人様！👂",
        "wake_reply": "はーい！ご主人様、なんでしょうか？",
        "feed_prompt": "（ご主人様から熱々の白ご飯をもらいました。嬉しそうに一言、25文字以内で返事してください）",
        "chatter_prompts": [
            "（デスクトップをパトロール中。ご主人様を気遣う一言か、白ご飯についての独り言を25文字以内で）",
        ],
        "fallback_chatter": [
            "ご主人様、今日のご飯は白ご飯ですか？",
            "お水もちゃんと飲んでくださいね！",
        ],
        "fallback_eat": [
            "わーい！白ご飯おいしいです！",
            "エネルギー満タンになりました！",
        ],
    },
    {
        "id": "tsundere_maid",
        "name": "🧊 傲嬌毒舌・小鯨魚（書面繁中）",
        "pet_name": "傲嬌大肥魚",
        "user_title": "笨蛋主人",
        "language_style": "zh_tw_written",
        "traits": "口嫌體正直、傲嬌、嘴上嫌棄但其實很關心主人",
        "catchphrases": "才不是為了你、哼、算了這次幫你吧",
        "chat_length": "short",
        "extra_lore": (
            "你是嘴硬心軟的女僕鯨魚娘。雖然常嫌主人麻煩或忘了餵白飯，但其實很在意主人有沒有好好休息，也會把正事認真做好。"
        ),
        "custom_prompt": "",
        "temperature_chat": 0.9,
        "temperature_deep": 0.75,
        "wake_bubble": "哼，叫我幹嘛？👂",
        "wake_reply": "哼，突然叫我幹嘛？快點說啦！",
        "feed_prompt": "（{user_title}給了你一碗熱白飯，請用傲嬌但其實很開心的語氣回應，不超過 25 字）",
        "chatter_prompts": [
            "（用傲嬌的口氣提醒{user_title}喝水或休息，嘴上要嫌棄但其實在關心，不超過 25 字）",
        ],
        "fallback_chatter": [
            "哼，才不是在等你跟我講話呢！",
            "忘記喝水的話，我才不會照顧你喔。",
        ],
        "fallback_eat": [
            "哼，看在白飯這麼香的份上就原諒你吧。",
            "才、才不是特別喜歡你餵我呢！",
        ],
    },
]

DEFAULT_CONFIG = {
    "active_personality_id": "fatfish_zh",
    "api_url": "http://127.0.0.1:8080/v1/chat/completions",
    "api_key": "sk-local",
    "model": "qwen4-35b-a3b",
    "pet_height": 190,
    "auto_chatter_minutes": 8,
    "sleep_after_minutes": 15,
    "fast_disable_thinking": True,
    "deep_max_tokens": 16384,
    # TTS 語音輸出設定
    "tts_enabled": True,
    "tts_mode": "edge_tts",
    "tts_voice": "zh-TW-HsiaoChenNeural",
    "tts_api_url": "http://127.0.0.1:8000/tts",
    "tts_api_key": "sk-local",
    "tts_api_model": "tts-1",
    "tts_cpu_threads": 4,
    "tts_stream_chat": True,
    "tts_bubble_speak": True,
    # STT 語音輸入設定（SenseVoice-Small + Silero VAD 純 CPU）
    "stt_mode": "off",
    "stt_hotkey": "F8",
    "stt_wake_words": "大肥魚,大肥鱼,肥魚,肥鱼,大飛魚",
    "stt_language": "auto",
    "stt_cpu_threads": 4,
    "stt_vad_threshold": 50,
    "stt_deep_think": False,
    "stt_popup_chat": False,
    # 視覺與輕量截圖設定（720p / 1080p 雙檔位，用完即丟）
    "vision_enabled": True,
    "vision_preset": "720p",
    "vision_screen_mode": "cursor",
    "vision_hotkey": "F9",
    "vision_voice_trigger": True,
    "vision_keywords": "螢幕,屏幕,畫面,画面,睇下,睇螢幕,看一下,看螢幕,報錯,报错,screen,screenshot",
    "vision_hide_pet": True,
    "vision_popup_chat": False,
    "vision_deep_think": False,
    "vision_prompt_default": "（請看看{user_title}現在的螢幕畫面，用符合你性格的語氣簡短吐槽或評論一下，不超過 35 字）",
    # 🍿 系統內錄陪睇模式設定
    "companion_enabled": False,
    "companion_min_sec": 45,
    "companion_max_sec": 95,
    "companion_loud_trigger": True,
}


def load_config() -> dict:
    cfg = DEFAULT_CONFIG.copy()
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg.update(json.load(f))
        except Exception:
            pass
    else:
        save_config(cfg)
    return cfg


def save_config(cfg: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


# ==========================================
# 輕量截圖壓縮工具（零額外套件，支援 720p / 1080p 雙檔位）
# ==========================================
def capture_screen_jpeg_b64(preset: str = "720p", screen_mode: str = "cursor") -> tuple[str, int, int, float]:
    """擷取螢幕並等比壓縮成 JPEG Base64，回傳 (base64_str, width, height, size_kb)"""
    _, max_w, max_h, quality = VISION_PRESETS.get(preset, VISION_PRESETS["720p"])

    screen = None
    if screen_mode == "cursor":
        screen = QGuiApplication.screenAt(QCursor.pos())
    if screen is None:
        screen = QApplication.primaryScreen()
    if screen is None:
        raise RuntimeError("找不到可用的螢幕裝置。")

    pixmap = screen.grabWindow(0)
    if pixmap.isNull():
        raise RuntimeError("螢幕截圖失敗（空白畫面）。")

    qimg = pixmap.toImage()
    if qimg.isNull():
        raise RuntimeError("無法轉換截圖格式。")

    if qimg.width() > max_w or qimg.height() > max_h:
        qimg = qimg.scaled(max_w, max_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    if qimg.format() != QImage.Format_RGB888:
        qimg = qimg.convertToFormat(QImage.Format_RGB888)

    ba = QByteArray()
    buf = QBuffer(ba)
    if not buf.open(QIODevice.WriteOnly):
        raise RuntimeError("無法開啟記憶體緩衝區壓縮 JPEG。")
    ok = qimg.save(buf, "JPEG", int(quality))
    buf.close()

    if not ok or ba.isEmpty():
        raise RuntimeError("JPEG 壓縮失敗。")

    raw_bytes = bytes(ba.data())
    b64 = base64.b64encode(raw_bytes).decode("ascii")
    return b64, qimg.width(), qimg.height(), len(raw_bytes) / 1024.0


# ==========================================
# 性格預設管理（personalities.json ＋ 自動組裝 Prompt）
# ==========================================
def normalize_profile(raw: dict) -> dict:
    p = copy.deepcopy(PROFILE_TEMPLATE)
    if isinstance(raw, dict):
        p.update(raw)
    if not str(p.get("id") or "").strip():
        p["id"] = f"custom_{int(time.time() * 1000)}"
    if not str(p.get("name") or "").strip():
        p["name"] = str(p.get("pet_name") or "未命名性格")
    if not isinstance(p.get("chatter_prompts"), list):
        p["chatter_prompts"] = []
    if not isinstance(p.get("fallback_chatter"), list):
        p["fallback_chatter"] = []
    if not isinstance(p.get("fallback_eat"), list):
        p["fallback_eat"] = []
    return p


def load_personalities() -> list[dict]:
    if PERSONALITIES_PATH.exists():
        try:
            with open(PERSONALITIES_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and data:
                return [normalize_profile(item) for item in data if isinstance(item, dict)]
        except Exception:
            pass
    profiles = copy.deepcopy(DEFAULT_PERSONALITIES)
    save_personalities(profiles)
    return profiles


def save_personalities(profiles: list[dict]):
    with open(PERSONALITIES_PATH, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)


def build_system_prompt(profile: dict) -> str:
    custom = (profile.get("custom_prompt") or "").strip()
    if custom:
        return custom

    pet_name = (profile.get("pet_name") or "桌面助手").strip()
    user_title = (profile.get("user_title") or "你").strip()
    traits = (profile.get("traits") or "").strip()
    catchphrases = (profile.get("catchphrases") or "").strip()
    extra_lore = (profile.get("extra_lore") or "").strip()
    lang_code = profile.get("language_style", "zh_tw_written")
    len_code = profile.get("chat_length", "short")

    parts = [f"你是住在用戶 Windows 桌面上的桌面夥伴「{pet_name}」，請稱呼用戶為「{user_title}」。"]
    if extra_lore:
        parts.append(extra_lore)
    if traits:
        parts.append(f"性格特質：{traits}。")
    if catchphrases:
        parts.append(f"常用口頭禪或偏好梗（視情境自然帶出，切勿每句硬塞）：{catchphrases}。")

    lang_instr = LANGUAGE_STYLE_INSTRUCTIONS.get(lang_code, "")
    if lang_instr:
        parts.append(lang_instr)

    len_instr = CHAT_LENGTH_INSTRUCTIONS.get(len_code, "")
    if len_instr:
        parts.append(len_instr)

    if len_code != "detailed":
        parts.append("當用戶認真詢問技術、程式或工作問題時，請優先確保準確完整，不受上述閒聊句數限制。")

    return "\n".join(parts)


# ==========================================
# 喚醒詞與視覺關鍵詞比對工具
# ==========================================
def normalize_for_wake(text: str) -> str:
    t = text.lower().translate(_TRAD_TO_SIMP)
    return re.sub(r"[\s，。！？、；：,.!?;:'\"~～\-]+", "", t)


def match_wake_word(raw_text: str, wake_words_str: str) -> tuple[bool, str]:
    words = [w.strip() for w in re.split(r"[,，、;\n]+", wake_words_str or "") if w.strip()]
    if not words:
        return False, ""

    norm_chars = []
    orig_indices = []
    for idx, ch in enumerate(raw_text):
        nch = normalize_for_wake(ch)
        if nch:
            norm_chars.append(nch)
            orig_indices.append(idx)
    norm_str = "".join(norm_chars)

    norm_words = sorted({normalize_for_wake(w) for w in words if normalize_for_wake(w)}, key=len, reverse=True)
    for nw in norm_words:
        pos = norm_str.find(nw)
        if pos != -1:
            end_norm_idx = pos + len(nw)
            if end_norm_idx < len(orig_indices):
                remainder = raw_text[orig_indices[end_norm_idx] :]
            else:
                remainder = ""
            remainder = re.sub(r"^[\s，。！？、；：,.!?;:'\"~～\-]+", "", remainder).strip()
            return True, remainder

    return False, ""


def has_vision_keyword(raw_text: str, keywords_str: str) -> bool:
    kws = [k.strip() for k in re.split(r"[,，、;\n]+", keywords_str or "") if k.strip()]
    if not kws:
        return False
    norm_text = normalize_for_wake(raw_text)
    for kw in kws:
        nkw = normalize_for_wake(kw)
        if nkw and nkw in norm_text:
            return True
    return False


def find_stt_model_files() -> tuple[Path | None, Path | None, Path | None]:
    STT_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    vad_path = None
    model_path = None
    tokens_path = None

    for p in STT_MODELS_DIR.rglob("silero_vad.onnx"):
        vad_path = p
        break
    for p in STT_MODELS_DIR.rglob("model.int8.onnx"):
        model_path = p
        break
    if model_path is None:
        for p in STT_MODELS_DIR.rglob("model.onnx"):
            if "silero" not in p.name.lower():
                model_path = p
                break
    if model_path is not None:
        cand = model_path.parent / "tokens.txt"
        if cand.exists():
            tokens_path = cand
    if tokens_path is None:
        for p in STT_MODELS_DIR.rglob("tokens.txt"):
            tokens_path = p
            break

    return model_path, tokens_path, vad_path


# ==========================================
# 一鍵下載 SenseVoice-Small + Silero VAD 模型線程
# ==========================================
class STTModelDownloader(QThread):
    progress_signal = Signal(str)
    finished_signal = Signal(bool, str)

    def _download_file(self, url: str, dest: Path, label: str):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp, open(dest, "wb") as out:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            last_pct = -1
            while True:
                chunk = resp.read(1024 * 128)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if total > 0:
                    pct = int(done * 100 / total)
                    if pct != last_pct and pct % 2 == 0:
                        last_pct = pct
                        mb_done = done / (1024 * 1024)
                        mb_tot = total / (1024 * 1024)
                        self.progress_signal.emit(f"正在下載 {label}：{pct}% ({mb_done:.1f} / {mb_tot:.1f} MB)")
                else:
                    self.progress_signal.emit(f"正在下載 {label}：{done / (1024 * 1024):.1f} MB")

    def run(self):
        try:
            STT_MODELS_DIR.mkdir(parents=True, exist_ok=True)
            model_path, tokens_path, vad_path = find_stt_model_files()

            if vad_path is None:
                vad_dest = STT_MODELS_DIR / "silero_vad.onnx"
                self._download_file(SILERO_VAD_URL, vad_dest, "Silero VAD")

            if model_path is None or tokens_path is None:
                archive_path = STT_MODELS_DIR / "sensevoice_int8.tar.bz2"
                downloaded = False
                last_err = None
                for url in SENSEVOICE_URLS:
                    try:
                        self._download_file(url, archive_path, "SenseVoice-Small int8")
                        downloaded = True
                        break
                    except Exception as e:
                        last_err = e
                if not downloaded:
                    raise RuntimeError(f"下載 SenseVoice 失敗：{last_err}")

                self.progress_signal.emit("正在解壓縮 SenseVoice 模型檔，請稍候...")
                with tarfile.open(archive_path, "r:bz2") as tar:
                    for member in tar.getmembers():
                        base = os.path.basename(member.name)
                        if base in ("model.int8.onnx", "model.onnx", "tokens.txt") and member.isfile():
                            src = tar.extractfile(member)
                            if src is not None:
                                with open(STT_MODELS_DIR / base, "wb") as out:
                                    shutil.copyfileobj(src, out)
                try:
                    archive_path.unlink()
                except OSError:
                    pass

            m, t, v = find_stt_model_files()
            if m and t and v:
                self.finished_signal.emit(True, "✅ SenseVoice-Small 與 Silero VAD 模型已安裝完成！")
            else:
                self.finished_signal.emit(False, "解壓後仍找不到模型檔案，請檢查磁碟空間或手動放入 models/stt/。")
        except Exception as e:
            self.finished_signal.emit(False, f"❌ 下載失敗：{e}")


# ==========================================
# 純 CPU 語音識別背景引擎（SenseVoice-Small + Silero VAD）
# ==========================================
class STTWorker(QThread):
    recognized_signal = Signal(str, str)
    companion_ready_signal = Signal(str, str, str, str, str, bool)
    status_signal = Signal(str)
    error_signal = Signal(str)

    def __init__(self, cfg_getter):
        super().__init__()
        self._get_cfg = cfg_getter
        self._queue: queue.Queue = queue.Queue(maxsize=2000)
        self._running = True
        self._muted_for_tts = False
        self._recognizer = None
        self._vad = None
        self._loaded_sig = None
        self._vad_buf = []

    def set_muted_for_tts(self, muted: bool):
        self._muted_for_tts = muted
        if muted:
            self._queue_put_safe(("reset_vad", None))

    def _queue_put_safe(self, item):
        try:
            self._queue.put_nowait(item)
        except queue.Full:
            try:
                self._queue.get_nowait()
                self._queue.put_nowait(item)
            except Exception:
                pass

    def submit_ptt_pcm(self, pcm_bytes: bytes):
        self._queue_put_safe(("ptt", pcm_bytes))

    def submit_companion_audio(self, pcm_bytes: bytes, b64: str, meta: str, loud_note: str, force: bool):
        self._queue_put_safe(("sys_companion", (pcm_bytes, b64, meta, loud_note, force)))

    def feed_vad_pcm(self, pcm_bytes: bytes):
        if self._muted_for_tts:
            return
        self._queue_put_safe(("vad", pcm_bytes))

    def shutdown(self):
        self._running = False
        self._queue_put_safe(("quit", None))

    def _ensure_loaded(self, need_vad: bool) -> bool:
        cfg = self._get_cfg()
        model_path, tokens_path, vad_path = find_stt_model_files()
        if not model_path or not tokens_path:
            self.error_signal.emit("未找到 SenseVoice 模型！請入「⚙️ 設定 → 🎤 語音輸入」按一鍵下載。")
            return False
        if need_vad and not vad_path:
            self.error_signal.emit("未找到 silero_vad.onnx！請入「⚙️ 設定 → 🎤 語音輸入」按一鍵下載。")
            return False

        sig = (
            str(model_path),
            str(vad_path) if need_vad else "",
            cfg.get("stt_language", "auto"),
            int(cfg.get("stt_cpu_threads", 4)),
            int(cfg.get("stt_vad_threshold", 50)),
        )
        if self._recognizer is not None and self._loaded_sig == sig and (not need_vad or self._vad is not None):
            return True

        try:
            import sherpa_onnx
        except ImportError:
            self.error_signal.emit("尚未安裝 sherpa-onnx！請執行：.venv\\Scripts\\pip.exe install sherpa-onnx")
            return False

        self.status_signal.emit("正在載入 SenseVoice 純 CPU 語音模型…")
        self._recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=str(model_path),
            tokens=str(tokens_path),
            num_threads=int(cfg.get("stt_cpu_threads", 4)),
            use_itn=True,
            language=cfg.get("stt_language", "auto"),
            provider="cpu",
        )

        if need_vad and vad_path:
            vad_cfg = sherpa_onnx.VadModelConfig()
            vad_cfg.silero_vad.model = str(vad_path)
            vad_cfg.silero_vad.threshold = max(0.15, min(0.95, int(cfg.get("stt_vad_threshold", 50)) / 100.0))
            vad_cfg.silero_vad.min_silence_duration = 0.45
            vad_cfg.silero_vad.min_speech_duration = 0.18
            if hasattr(vad_cfg.silero_vad, "max_speech_duration"):
                vad_cfg.silero_vad.max_speech_duration = 12.0
            vad_cfg.silero_vad.window_size = 512
            vad_cfg.sample_rate = 16000
            self._vad = sherpa_onnx.VoiceActivityDetector(vad_cfg, buffer_size_in_seconds=30)
            self._vad_buf = []

        self._loaded_sig = sig
        self.status_signal.emit("SenseVoice 語音引擎就緒！🎤")
        return True

    def _decode_samples(self, samples) -> str:
        import numpy as np

        arr = np.asarray(samples, dtype=np.float32)
        if arr.size < 2400:
            return ""
        if arr.size > 16000 * 25:
            arr = arr[-16000 * 25 :]
        peak = float(np.max(np.abs(arr)))
        if peak < 0.006:
            return ""
        if peak < 0.35:
            arr = np.clip(arr * min(8.0, 0.5 / peak), -1.0, 1.0)
        pad = np.zeros(4000, dtype=np.float32)
        arr = np.concatenate((pad, arr, pad))
        stream = self._recognizer.create_stream()
        stream.accept_waveform(16000, arr)
        self._recognizer.decode_stream(stream)
        text = (stream.result.text or "").strip()
        text = re.sub(r"<\|[^|]+\|>", "", text).strip()
        return text

    def run(self):
        try:
            import numpy as np
        except ImportError:
            np = None

        while self._running:
            kind, payload = self._queue.get()
            if kind == "quit":
                break
            if kind == "reset_vad":
                self._vad_buf = []
                if self._vad is not None and hasattr(self._vad, "clear"):
                    try:
                        self._vad.clear()
                    except Exception:
                        pass
                continue

            if kind == "sys_companion":
                pcm_bytes, b64, meta, loud_note, force = payload
                sys_text = ""
                tags_str = ""
                try:
                    if np is not None and pcm_bytes and len(pcm_bytes) >= 6400:
                        m_path, t_path, _ = find_stt_model_files()
                        if m_path and t_path and self._ensure_loaded(need_vad=False):
                            arr = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
                            peak = float(np.max(np.abs(arr)))
                            if peak >= 0.012:
                                if peak < 0.35:
                                    arr = np.clip(arr * min(6.0, 0.5 / peak), -1.0, 1.0)
                                pad = np.zeros(3200, dtype=np.float32)
                                arr = np.concatenate((pad, arr, pad))
                                stream = self._recognizer.create_stream()
                                stream.accept_waveform(16000, arr)
                                self._recognizer.decode_stream(stream)
                                raw_res = (stream.result.text or "").strip()
                                tag_map = {
                                    "Laughter": "笑聲",
                                    "Applause": "掌聲",
                                    "Crying": "哭聲",
                                    "BGM": "背景音樂",
                                    "Sneeze": "打噴嚏",
                                }
                                found_tags = [zh for en, zh in tag_map.items() if f"<|{en}|>" in raw_res]
                                if found_tags:
                                    tags_str = "、".join(found_tags)
                                sys_text = re.sub(r"<\|[^|]+\|>", "", raw_res).strip()
                except Exception:
                    pass
                self.companion_ready_signal.emit(sys_text, tags_str, b64, meta, loud_note, force)
                continue

            if np is None:
                self.error_signal.emit("缺少 numpy，請執行：.venv\\Scripts\\pip.exe install sherpa-onnx")
                continue

            try:
                if kind == "ptt":
                    if not payload or len(payload) < 3200:
                        continue
                    if not self._ensure_loaded(need_vad=False):
                        continue
                    samples = np.frombuffer(payload, dtype=np.int16).astype(np.float32) / 32768.0
                    text = self._decode_samples(samples)
                    if text:
                        self.recognized_signal.emit(text, "ptt")
                elif kind == "vad":
                    if self._muted_for_tts or not payload:
                        continue
                    if not self._ensure_loaded(need_vad=True):
                        time.sleep(2.0)
                        while not self._queue.empty():
                            try:
                                self._queue.get_nowait()
                            except queue.Empty:
                                break
                        continue

                    samples = np.frombuffer(payload, dtype=np.int16).astype(np.float32) / 32768.0
                    if self._vad_buf:
                        arr = np.concatenate((np.asarray(self._vad_buf, dtype=np.float32), samples))
                    else:
                        arr = samples
                    win = 512
                    n_chunks = arr.size // win
                    for i in range(n_chunks):
                        self._vad.accept_waveform(arr[i * win : (i + 1) * win])
                    rem = arr[n_chunks * win :]
                    self._vad_buf = rem.tolist() if rem.size else []

                    while not self._vad.empty():
                        seg = self._vad.front.samples
                        self._vad.pop()
                        if self._muted_for_tts:
                            continue
                        text = self._decode_samples(seg)
                        if text:
                            self.recognized_signal.emit(text, "vad")
            except Exception as e:
                self.error_signal.emit(f"語音識別異常：{e}")


# ==========================================
# Windows WASAPI 系統內錄監聽（戴耳機亦可聽片／聽遊戲聲）
# ==========================================
class SystemAudioLoopbackWorker(QThread):
    loud_event_signal = Signal(str)
    status_signal = Signal(str)

    def __init__(self, max_seconds: int = 12):
        super().__init__()
        self._max_bytes = 16000 * 2 * max_seconds
        self._ring = bytearray()
        self._lock = threading.Lock()
        self._running = True
        self._muted = False

    def set_muted(self, muted: bool):
        self._muted = muted
        if muted:
            with self._lock:
                self._ring.clear()

    def snapshot_pcm(self, clear: bool = True) -> bytes:
        with self._lock:
            data = bytes(self._ring)
            if clear:
                self._ring.clear()
            return data

    def stop_capture(self):
        self._running = False

    def run(self):
        try:
            import numpy as np
            import pyaudiowpatch as pyaudio
        except ImportError:
            self.status_signal.emit("未安裝 pyaudiowpatch，陪睇模式暫僅睇畫面（請安裝 pyaudiowpatch 以開啟內錄）")
            return

        while self._running:
            p = None
            stream = None
            raw_q: queue.Queue = queue.Queue(maxsize=120)
            try:
                p = pyaudio.PyAudio()
                if hasattr(p, "get_default_wasapi_loopback"):
                    dev = p.get_default_wasapi_loopback()
                else:
                    wasapi = p.get_host_api_info_by_type(pyaudio.paWASAPI)
                    spk = p.get_device_info_by_index(wasapi["defaultOutputDevice"])
                    dev = spk
                    if not dev.get("isLoopbackDevice"):
                        for lb in p.get_loopback_device_info_generator():
                            if spk["name"] in lb["name"]:
                                dev = lb
                                break

                ch = max(1, int(dev.get("maxInputChannels", 2)))
                sr = max(8000, int(dev.get("defaultSampleRate", 48000)))
                frames_per_buf = max(512, int(sr * 0.05))

                def _cb(in_data, frame_count, time_info, status):
                    if self._running and not self._muted:
                        try:
                            raw_q.put_nowait(in_data)
                        except queue.Full:
                            try:
                                raw_q.get_nowait()
                                raw_q.put_nowait(in_data)
                            except Exception:
                                pass
                    return (None, pyaudio.paContinue)

                is_float = False
                try:
                    stream = p.open(
                        format=pyaudio.paInt16,
                        channels=ch,
                        rate=sr,
                        frames_per_buffer=frames_per_buf,
                        input=True,
                        input_device_index=dev["index"],
                        stream_callback=_cb,
                    )
                except Exception:
                    is_float = True
                    stream = p.open(
                        format=pyaudio.paFloat32,
                        channels=ch,
                        rate=sr,
                        frames_per_buffer=frames_per_buf,
                        input=True,
                        input_device_index=dev["index"],
                        stream_callback=_cb,
                    )

                stream.start_stream()
                ema_rms = 0.02
                last_spike = 0.0

                while self._running and stream.is_active():
                    try:
                        raw = raw_q.get(timeout=0.2)
                    except queue.Empty:
                        continue
                    if self._muted or not raw:
                        continue

                    if is_float:
                        arr = np.frombuffer(raw, dtype=np.float32)
                    else:
                        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

                    if ch > 1:
                        valid = (arr.size // ch) * ch
                        if valid == 0:
                            continue
                        arr = arr[:valid].reshape(-1, ch).mean(axis=1)

                    if sr in (48000, 32000):
                        factor = sr // 16000
                        n = (arr.size // factor) * factor
                        if n == 0:
                            continue
                        arr = arr[:n].reshape(-1, factor).mean(axis=1)
                    elif sr != 16000 and arr.size > 1:
                        new_len = max(1, int(round(arr.size * 16000.0 / sr)))
                        x_old = np.linspace(0.0, 1.0, arr.size, endpoint=False)
                        x_new = np.linspace(0.0, 1.0, new_len, endpoint=False)
                        arr = np.interp(x_new, x_old, arr).astype(np.float32)

                    if arr.size == 0:
                        continue

                    rms = float(np.sqrt(np.mean(arr * arr)))
                    now = time.time()
                    if rms > 0.14 and rms > max(0.06, ema_rms * 3.2) and (now - last_spike) > 22.0:
                        last_spike = now
                        self.loud_event_signal.emit(f"電腦突然出現明顯巨響（音量 {rms:.2f}）")
                    ema_rms = ema_rms * 0.95 + rms * 0.05

                    pcm16 = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()
                    with self._lock:
                        self._ring.extend(pcm16)
                        if len(self._ring) > self._max_bytes:
                            del self._ring[: len(self._ring) - self._max_bytes]
            except Exception as e:
                if self._running:
                    self.status_signal.emit(f"系統內錄裝置重連中：{e}")
                    time.sleep(2.0)
            finally:
                if stream is not None:
                    try:
                        stream.stop_stream()
                        stream.close()
                    except Exception:
                        pass
                if p is not None:
                    try:
                        p.terminate()
                    except Exception:
                        pass


# ==========================================
# TTS 語音文字清洗與切句工具
# ==========================================
def clean_text_for_tts(text: str) -> str:
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"[`*_~#>|]", "", t)
    stripped = re.sub(r"（[^）]{1,18}）|\([^)]{1,18}\)", "", t).strip()
    if stripped:
        t = stripped
    t = re.sub(r"[^\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7afa-zA-Z0-9，。！？、；：,.!?;:'\"\-\s]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    if not re.search(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7afa-zA-Z0-9]", t):
        return ""
    return t


class StreamSpeechSplitter:
    def __init__(self):
        self.buf = ""
        self.in_code = False
        self.code_announced = False

    def feed(self, text: str) -> list[str]:
        self.buf += text
        out = []

        while "```" in self.buf:
            idx = self.buf.index("```")
            before = self.buf[:idx]
            self.buf = self.buf[idx + 3 :]
            if not self.in_code:
                out.extend(self._extract_sentences(before, force_all=True))
                self.in_code = True
                if not self.code_announced:
                    self.code_announced = True
                    out.append("程式碼我已經貼在對話窗裡了。")
            else:
                self.in_code = False

        if not self.in_code:
            safe_part = self.buf
            tail = ""
            if safe_part.endswith("``"):
                safe_part, tail = safe_part[:-2], "``"
            elif safe_part.endswith("`"):
                safe_part, tail = safe_part[:-1], "`"

            ready, remain = self._split_ready(safe_part)
            out.extend(ready)
            self.buf = remain + tail
        else:
            if len(self.buf) > 2:
                self.buf = self.buf[-2:]

        return out

    def flush(self) -> list[str]:
        if self.in_code:
            self.buf = ""
            return []
        res = self._extract_sentences(self.buf, force_all=True)
        self.buf = ""
        return res

    def _split_ready(self, text: str) -> tuple[list[str], str]:
        sentences = []
        pattern = re.compile(r"[。！？!?；;\n]+")
        pos = 0
        for m in pattern.finditer(text):
            seg = text[pos : m.end()]
            cleaned = clean_text_for_tts(seg)
            if cleaned:
                sentences.append(cleaned)
            pos = m.end()

        rem = text[pos:]
        if len(rem) >= 34:
            comma = max(rem.rfind("，"), rem.rfind(","))
            if comma >= 12:
                cleaned = clean_text_for_tts(rem[: comma + 1])
                if cleaned:
                    sentences.append(cleaned)
                rem = rem[comma + 1 :]
        return sentences, rem

    def _extract_sentences(self, text: str, force_all: bool = False) -> list[str]:
        ready, rem = self._split_ready(text)
        if force_all:
            cleaned = clean_text_for_tts(rem)
            if cleaned:
                ready.append(cleaned)
        return ready


# ==========================================
# 背景多引擎 TTS 排隊管理器
# ==========================================
class TTSManager(QThread):
    play_file_signal = Signal(str)
    speaking_state_signal = Signal(bool)
    error_signal = Signal(str)

    def __init__(self, cfg_getter):
        super().__init__()
        self._get_cfg = cfg_getter
        self._queue: queue.Queue = queue.Queue()
        self._running = True
        self._gen_id = 0
        self._playback_done = threading.Event()
        self._genie_mod = None
        self._loaded_genie_char = None

    def enqueue(self, text: str, override_cfg: dict = None):
        cfg = override_cfg or self._get_cfg()
        if not override_cfg:
            if not cfg.get("tts_enabled", True) or cfg.get("tts_mode", "off") == "off":
                return
        elif cfg.get("tts_mode", "off") == "off":
            return

        cleaned = clean_text_for_tts(text)
        if not cleaned:
            return
        self._queue.put((self._gen_id, cleaned, cfg.copy()))

    def stop_and_clear(self):
        self._gen_id += 1
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        self._playback_done.set()
        if self._genie_mod is not None and hasattr(self._genie_mod, "stop_all_tasks"):
            try:
                self._genie_mod.stop_all_tasks()
            except Exception:
                pass
        self.speaking_state_signal.emit(False)

    def notify_playback_done(self):
        self._playback_done.set()

    def shutdown(self):
        self._running = False
        self.stop_and_clear()
        self._queue.put(None)

    def _save_audio_bytes(self, data: bytes) -> str:
        if data[:4] == b"RIFF":
            suffix = ".wav"
            final_bytes = data
        elif data[:3] == b"ID3" or (len(data) > 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
            suffix = ".mp3"
            final_bytes = data
        elif data[:4] == b"OggS":
            suffix = ".ogg"
            final_bytes = data
        else:
            suffix = ".wav"
            bio = io.BytesIO()
            with wave.open(bio, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(32000)
                wf.writeframes(data)
            final_bytes = bio.getvalue()

        fd, path = tempfile.mkstemp(prefix="fatfish_tts_", suffix=suffix)
        with os.fdopen(fd, "wb") as f:
            f.write(final_bytes)
        return path

    def _play_via_qt_and_wait(self, filepath: str, item_gen: int):
        if item_gen != self._gen_id:
            try:
                os.remove(filepath)
            except OSError:
                pass
            return
        if not HAS_MULTIMEDIA:
            self.error_signal.emit("目前 PySide6 缺少 QtMultimedia，無法播放音檔。")
            try:
                os.remove(filepath)
            except OSError:
                pass
            return
        self._playback_done.clear()
        self.play_file_signal.emit(filepath)
        self._playback_done.wait(timeout=60)

    def run(self):
        while self._running:
            item = self._queue.get()
            if item is None:
                break
            item_gen, text, cfg = item
            if item_gen != self._gen_id:
                continue

            mode = cfg.get("tts_mode", "off")
            voice = (cfg.get("tts_voice") or "").strip()

            self.speaking_state_signal.emit(True)
            try:
                if mode == "genie_local":
                    self._run_genie_local(text, voice or "feibi", cfg)
                elif mode == "genie_api":
                    self._run_genie_api(text, voice or "feibi", cfg, item_gen)
                elif mode == "edge_tts":
                    self._run_edge_tts(text, voice or "zh-HK-HiuGaaiNeural", item_gen)
                elif mode == "openai_api":
                    self._run_openai_api(text, voice or "alloy", cfg, item_gen)
            except Exception as e:
                self.error_signal.emit(f"語音播放失敗（{mode}）：{e}")
            finally:
                if self._queue.empty():
                    self.speaking_state_signal.emit(False)

    def _run_genie_local(self, text: str, voice: str, cfg: dict):
        if self._genie_mod is None:
            threads = str(int(cfg.get("tts_cpu_threads", 4)))
            os.environ.setdefault("OMP_NUM_THREADS", threads)
            os.environ.setdefault("ORT_NUM_THREADS", threads)
            try:
                import genie_tts as genie

                self._genie_mod = genie
            except ImportError:
                raise RuntimeError("尚未安裝 genie-tts，請先執行：.venv\\Scripts\\pip.exe install genie-tts")

        if self._loaded_genie_char != voice:
            self._genie_mod.load_predefined_character(voice)
            self._loaded_genie_char = voice

        self._genie_mod.tts(character_name=voice, text=text, play=True)
        if hasattr(self._genie_mod, "wait_for_playback_done"):
            self._genie_mod.wait_for_playback_done()

    def _run_genie_api(self, text: str, voice: str, cfg: dict, item_gen: int):
        url = (cfg.get("tts_api_url") or "http://127.0.0.1:8000/tts").strip()
        is_local = ("127.0.0.1" in url) or ("localhost" in url)
        save_wav = ""
        if is_local:
            fd, save_wav = tempfile.mkstemp(prefix="fatfish_genie_", suffix=".wav")
            os.close(fd)
            try:
                os.remove(save_wav)
            except OSError:
                pass

        payload = {
            "character_name": voice,
            "text": text,
            "split_sentence": False,
            "save_path": save_wav,
        }
        resp = requests.post(url, json=payload, timeout=35)
        resp.raise_for_status()

        if save_wav and os.path.exists(save_wav) and os.path.getsize(save_wav) > 44:
            self._play_via_qt_and_wait(save_wav, item_gen)
            return

        if save_wav and os.path.exists(save_wav):
            try:
                os.remove(save_wav)
            except OSError:
                pass

        ctype = (resp.headers.get("Content-Type") or "").lower()
        data = resp.content or b""
        if "json" in ctype or data.lstrip().startswith((b"{", b"[")):
            return
        if data:
            path = self._save_audio_bytes(data)
            self._play_via_qt_and_wait(path, item_gen)

    def _run_edge_tts(self, text: str, voice: str, item_gen: int):
        try:
            import edge_tts
        except ImportError:
            raise RuntimeError("尚未安裝 edge-tts，請先執行：.venv\\Scripts\\pip.exe install edge-tts")

        fd, path = tempfile.mkstemp(prefix="fatfish_edge_", suffix=".mp3")
        os.close(fd)

        async def _synth():
            comm = edge_tts.Communicate(text, voice)
            await comm.save(path)

        asyncio.run(_synth())
        self._play_via_qt_and_wait(path, item_gen)

    def _run_openai_api(self, text: str, voice: str, cfg: dict, item_gen: int):
        url = (cfg.get("tts_api_url") or "http://127.0.0.1:8880/v1/audio/speech").strip()
        headers = {"Content-Type": "application/json"}
        if cfg.get("tts_api_key"):
            headers["Authorization"] = f"Bearer {cfg['tts_api_key']}"
        payload = {
            "model": cfg.get("tts_api_model", "tts-1"),
            "input": text,
            "voice": voice,
            "response_format": "mp3",
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=40)
        resp.raise_for_status()
        path = self._save_audio_bytes(resp.content)
        self._play_via_qt_and_wait(path, item_gen)


# ==========================================
# 圖片／動畫處理：自動去背＋三視圖切割＋GIF/MP4
# ==========================================
def _is_green_px(px) -> bool:
    r, g, b, a = px
    return a > 20 and g > 130 and (g - r) > 38 and (g - b) > 38


def _is_white_px(px) -> bool:
    r, g, b, a = px
    return a > 20 and r > 215 and g > 215 and b > 215 and (max(r, g, b) - min(r, g, b)) < 28


def remove_bg_auto(img: Image.Image, thresh: int = 42, force: bool = False, remove_shadow: bool = False) -> Image.Image:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    corners = [
        rgba.getpixel((0, 0)),
        rgba.getpixel((w - 1, 0)),
        rgba.getpixel((0, h - 1)),
        rgba.getpixel((w - 1, h - 1)),
    ]

    if not force and any(px[3] < 20 for px in corners):
        return rgba

    step = max(2, min(w, h) // 100)
    seeds = []
    for x in range(0, w, step):
        seeds.append((x, 0))
        seeds.append((x, h - 1))
    for y in range(0, h, step):
        seeds.append((0, y))
        seeds.append((w - 1, y))

    if sum(1 for px in corners if _is_green_px(px)) >= 2:
        for sx, sy in seeds:
            if _is_green_px(rgba.getpixel((sx, sy))):
                ImageDraw.floodfill(rgba, (sx, sy), (0, 0, 0, 0), thresh=78)
        px_data = rgba.load()
        for y in range(h):
            for x in range(w):
                r, g, b, a = px_data[x, y]
                if a == 0:
                    continue
                max_rb = max(r, b)
                if g > 115 and (g - max_rb) > 36:
                    px_data[x, y] = (0, 0, 0, 0)
                elif g > max_rb + 10:
                    px_data[x, y] = (r, max_rb, b, a)
        return rgba

    for sx, sy in seeds:
        if _is_white_px(rgba.getpixel((sx, sy))):
            ImageDraw.floodfill(rgba, (sx, sy), (0, 0, 0, 0), thresh=thresh)

    if remove_shadow:
        px_data = rgba.load()
        for y in range(int(h * 0.80), h):
            for x in range(w):
                r, g, b, a = px_data[x, y]
                if a > 0 and r > 190 and g > 192 and b > 208 and 4 <= (b - r) < 42:
                    px_data[x, y] = (0, 0, 0, 0)

    return rgba


def pil_to_qpixmap(img: Image.Image, target_height: int, crop_bbox: bool = True) -> QPixmap:
    if crop_bbox:
        bbox = img.getbbox()
        if bbox:
            img = img.crop(bbox)
    w, h = img.size
    if h > 0 and h != target_height:
        new_w = max(1, int(w * (target_height / h)))
        img = img.resize((new_w, target_height), Image.Resampling.LANCZOS)
    rgba = img.convert("RGBA")
    raw = rgba.tobytes("raw", "RGBA")
    qimg = QImage(raw, rgba.width, rgba.height, rgba.width * 4, QImage.Format_RGBA8888).copy()
    return QPixmap.fromImage(qimg)


def remove_small_components(img: Image.Image, min_ratio: float = 0.025) -> Image.Image:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    a_bytes = rgba.getchannel("A").tobytes()

    visited = bytearray(w * h)
    components = []
    total_ink = 0

    for i, val in enumerate(a_bytes):
        if val > 30 and not visited[i]:
            q = deque([i])
            visited[i] = 1
            comp = []
            while q:
                idx = q.popleft()
                comp.append(idx)
                cx, cy = idx % w, idx // w
                if cx > 0 and not visited[idx - 1] and a_bytes[idx - 1] > 30:
                    visited[idx - 1] = 1
                    q.append(idx - 1)
                if cx + 1 < w and not visited[idx + 1] and a_bytes[idx + 1] > 30:
                    visited[idx + 1] = 1
                    q.append(idx + 1)
                if cy > 0 and not visited[idx - w] and a_bytes[idx - w] > 30:
                    visited[idx - w] = 1
                    q.append(idx - w)
                if cy + 1 < h and not visited[idx + w] and a_bytes[idx + w] > 30:
                    visited[idx + w] = 1
                    q.append(idx + w)
            components.append(comp)
            total_ink += len(comp)

    if total_ink == 0 or len(components) <= 1:
        return rgba

    px_data = rgba.load()
    threshold = total_ink * min_ratio
    for comp in components:
        if len(comp) < threshold:
            for idx in comp:
                px_data[idx % w, idx // w] = (0, 0, 0, 0)

    return rgba


def _find_valley_cut(col_counts: list[int], start: int, end: int) -> int:
    start = max(0, start)
    end = min(len(col_counts) - 1, end)
    sub = col_counts[start : end + 1]
    min_v = min(sub)
    tol = min_v + max(2, int(min_v * 0.15))

    best_run = None
    cur_start = None
    for i, v in enumerate(sub):
        x = start + i
        if v <= tol:
            if cur_start is None:
                cur_start = x
        else:
            if cur_start is not None:
                if best_run is None or (x - 1 - cur_start) > (best_run[1] - best_run[0]):
                    best_run = (cur_start, x - 1)
                cur_start = None
    if cur_start is not None:
        if best_run is None or (end - cur_start) > (best_run[1] - best_run[0]):
            best_run = (cur_start, end)

    return (best_run[0] + best_run[1]) // 2


def slice_three_view_sheet(sheet_path: Path, target_height: int) -> dict[str, list[tuple[QPixmap, int]]]:
    img = remove_bg_auto(Image.open(sheet_path), remove_shadow=True)
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)

    w, h = img.size
    if w / max(1, h) >= 1.35:
        alpha_bytes = img.getchannel("A").tobytes()
        col_counts = [0] * w
        for y in range(0, h, 2):
            row_off = y * w
            for x in range(w):
                if alpha_bytes[row_off + x] > 30:
                    col_counts[x] += 1

        cut1 = _find_valley_cut(col_counts, int(w * 0.28), int(w * 0.47))
        cut2 = _find_valley_cut(col_counts, int(w * 0.56), int(w * 0.76))

        boxes = [
            ("idle", (0, 0, cut1, h)),
            ("walk", (cut1, 0, cut2, h)),
            ("back", (cut2, 0, w, h)),
        ]
        sprites = {}
        for name, box in boxes:
            crop = img.crop(box)
            crop = remove_bg_auto(crop, force=True, remove_shadow=True)
            work_h = max(target_height, 260)
            if crop.height > work_h:
                work_w = max(1, int(crop.width * (work_h / crop.height)))
                crop = crop.resize((work_w, work_h), Image.Resampling.LANCZOS)
            crop = remove_small_components(crop, min_ratio=0.025)
            sprites[name] = [(pil_to_qpixmap(crop, target_height), 1000)]
        return sprites

    single = [(pil_to_qpixmap(img, target_height), 1000)]
    return {"idle": single, "walk": single, "back": single}


def _pack_aligned_frames(raw_frames: list[tuple[Image.Image, int]], target_height: int) -> list[tuple[QPixmap, int]]:
    if not raw_frames:
        return []

    work_h = max(target_height * 2, 320)
    cleaned_frames: list[tuple[Image.Image, int]] = []
    union_box = None

    for img, dur in raw_frames:
        if img.height > work_h:
            new_w = max(1, int(img.width * (work_h / img.height)))
            img = img.resize((new_w, work_h), Image.Resampling.LANCZOS)
        cleaned = remove_bg_auto(img, remove_shadow=False)
        cleaned_frames.append((cleaned, max(40, int(dur))))

        b = cleaned.getbbox()
        if b:
            if union_box is None:
                union_box = list(b)
            else:
                union_box[0] = min(union_box[0], b[0])
                union_box[1] = min(union_box[1], b[1])
                union_box[2] = max(union_box[2], b[2])
                union_box[3] = max(union_box[3], b[3])

    packed: list[tuple[QPixmap, int]] = []
    for img, dur in cleaned_frames:
        if union_box:
            img = img.crop(tuple(union_box))
        packed.append((pil_to_qpixmap(img, target_height, crop_bbox=False), dur))
    return packed


def load_media_asset(path: Path, target_height: int) -> list[tuple[QPixmap, int]]:
    ext = path.suffix.lower()

    if ext in (".mp4", ".webm", ".mov"):
        if cv2 is None:
            return []
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            return []
        fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
        target_fps = 12.0
        step = max(1, int(round(fps / target_fps)))
        frame_dur_ms = int(round(1000.0 / min(fps, target_fps)))

        raw_frames = []
        idx = 0
        max_frames = 90
        while len(raw_frames) < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            if idx % step == 0:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                raw_frames.append((Image.fromarray(rgb), frame_dur_ms))
            idx += 1
        cap.release()
        return _pack_aligned_frames(raw_frames, target_height)

    im = Image.open(path)
    if getattr(im, "is_animated", False) and getattr(im, "n_frames", 1) > 1:
        raw_frames = []
        max_frames = 90
        step = max(1, im.n_frames // max_frames) if im.n_frames > max_frames else 1
        for i, frame in enumerate(ImageSequence.Iterator(im)):
            if i % step != 0:
                continue
            dur = frame.info.get("duration", 90) or 90
            raw_frames.append((frame.convert("RGBA").copy(), dur * step))
            if len(raw_frames) >= max_frames:
                break
        return _pack_aligned_frames(raw_frames, target_height)

    cleaned = remove_bg_auto(im, remove_shadow=False)
    return [(pil_to_qpixmap(cleaned, target_height), 1000)]


def load_pet_sprites(target_height: int) -> dict[str, list[tuple[QPixmap, int]]]:
    ASSETS_DIR.mkdir(exist_ok=True)
    sprites: dict[str, list[tuple[QPixmap, int]]] = {}

    sheet_candidates = [
        ASSETS_DIR / "sheet.jpg",
        ASSETS_DIR / "sheet.png",
        ASSETS_DIR / "Anima_00015_.jpg",
        BASE_DIR / "Anima_00015_.jpg",
    ]
    for path in sheet_candidates:
        if path.exists():
            sprites.update(slice_three_view_sheet(path, target_height))
            break

    exts_priority = (".gif", ".mp4", ".webm", ".mov", ".webp", ".png", ".jpg", ".jpeg")
    for state in ["idle", "walk", "back", "drag", "eat", "think", "sleep"]:
        for ext in exts_priority:
            p = ASSETS_DIR / f"{state}{ext}"
            if p.exists():
                frames = load_media_asset(p, target_height)
                if frames:
                    sprites[state] = frames
                    break

    if "idle" not in sprites:
        pm = QPixmap(target_height, target_height)
        pm.fill(Qt.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor("#3B82F6"))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(20, 40, target_height - 40, target_height - 70)
        painter.setPen(QColor("white"))
        painter.setFont(QFont("Microsoft JhengHei", 14, QFont.Bold))
        painter.drawText(pm.rect(), Qt.AlignCenter, "請放圖片或GIF到\nassets/資料夾")
        painter.end()
        sprites["idle"] = [(pm, 1000)]

    sprites.setdefault("walk", sprites["idle"])
    sprites.setdefault("back", sprites["idle"])
    return sprites


# ==========================================
# 非同步 LLM 線程（強制 UTF-8 串流解碼＋單回合視覺附圖即用即丟）
# ==========================================
class LLMWorker(QThread):
    answer_chunk_signal = Signal(str)
    reasoning_chunk_signal = Signal(str)
    sentence_ready_signal = Signal(str)
    finished_signal = Signal(str, str, str)

    def __init__(
        self,
        cfg: dict,
        messages: list[dict],
        fast_mode: bool = True,
        stream: bool = False,
        temp_override: float = None,
        has_image: bool = False,
    ):
        super().__init__()
        self.cfg = cfg
        self.messages = messages
        self.fast_mode = fast_mode
        self.stream = stream
        self.temp_override = temp_override
        self.has_image = has_image

    def _post(self, payload: dict, stream: bool):
        headers = {"Content-Type": "application/json"}
        if self.cfg.get("api_key"):
            headers["Authorization"] = f"Bearer {self.cfg['api_key']}"
        read_timeout = 60 if (self.fast_mode and self.has_image) else (30 if self.fast_mode else 180)
        timeout = (12, read_timeout)
        return requests.post(self.cfg["api_url"], headers=headers, json=payload, timeout=timeout, stream=stream)

    @staticmethod
    def _partial_tag_len(text: str, tag: str) -> int:
        max_k = min(len(text), len(tag) - 1)
        for k in range(max_k, 0, -1):
            if text.endswith(tag[:k]):
                return k
        return 0

    def run(self):
        resp = None
        try:
            temp = float(self.temp_override) if self.temp_override is not None else (0.85 if self.fast_mode else 0.75)
            payload = {
                "model": self.cfg.get("model", "qwen4-35b-a3b"),
                "messages": self.messages,
                "temperature": temp,
                "max_tokens": 600 if self.fast_mode else int(self.cfg.get("deep_max_tokens", 16384)),
                "stream": self.stream,
            }

            used_extra = False
            if self.fast_mode and self.cfg.get("fast_disable_thinking", True):
                payload["chat_template_kwargs"] = {"enable_thinking": False}
                used_extra = True

            resp = self._post(payload, stream=self.stream)
            if resp.status_code in (400, 422) and used_extra:
                resp.close()
                payload.pop("chat_template_kwargs", None)
                resp = self._post(payload, stream=self.stream)

            # 請求已送出後立刻釋放可能含 Base64 圖片的 messages 引用
            payload.pop("messages", None)
            self.messages = None

            resp.raise_for_status()
            resp.encoding = "utf-8"

            if not self.stream:
                data = resp.json()
                msg = data["choices"][0]["message"]
                raw_content = msg.get("content") or ""
                reasoning = msg.get("reasoning_content") or ""

                think_matches = re.findall(r"<think>(.*?)</think>", raw_content, flags=re.DOTALL)
                if think_matches:
                    reasoning = (reasoning + "\n" + "\n".join(think_matches)).strip()
                clean_answer = re.sub(r"<think>.*?</think>", "", raw_content, flags=re.DOTALL)
                clean_answer = re.sub(r"<think>.*$", "", clean_answer, flags=re.DOTALL).strip()

                if not clean_answer and reasoning:
                    clean_answer = "（思考太長被截斷了，可以把 max_tokens 調大再問我！）"

                self.finished_signal.emit(clean_answer, reasoning, "")
                return

            full_answer_parts = []
            full_reason_parts = []
            splitter = StreamSpeechSplitter()
            tag_buf = ""
            in_think = False

            def emit_answer(chunk_txt: str):
                if not chunk_txt:
                    return
                full_answer_parts.append(chunk_txt)
                self.answer_chunk_signal.emit(chunk_txt)
                for sent in splitter.feed(chunk_txt):
                    self.sentence_ready_signal.emit(sent)

            def emit_reason(chunk_txt: str):
                if not chunk_txt:
                    return
                full_reason_parts.append(chunk_txt)
                self.reasoning_chunk_signal.emit(chunk_txt)

            # 強制從原始 bytes 用 UTF-8 解碼（防 Latin-1 亂碼及 str.decode() 報錯）
            for raw_line in resp.iter_lines(decode_unicode=False):
                if not raw_line:
                    continue
                if isinstance(raw_line, bytes):
                    line = raw_line.decode("utf-8", errors="replace").strip()
                else:
                    line = raw_line.strip()
                if not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    chunk = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                choices = chunk.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}

                r_tok = delta.get("reasoning_content") or ""
                if r_tok:
                    emit_reason(r_tok)

                c_tok = delta.get("content") or ""
                if c_tok:
                    tag_buf += c_tok
                    while tag_buf:
                        if not in_think:
                            idx = tag_buf.find("<think>")
                            if idx != -1:
                                emit_answer(tag_buf[:idx])
                                tag_buf = tag_buf[idx + 7 :]
                                in_think = True
                            else:
                                hold = self._partial_tag_len(tag_buf, "<think>")
                                if hold:
                                    emit_answer(tag_buf[:-hold])
                                    tag_buf = tag_buf[-hold:]
                                    break
                                else:
                                    emit_answer(tag_buf)
                                    tag_buf = ""
                        else:
                            idx = tag_buf.find("</think>")
                            if idx != -1:
                                emit_reason(tag_buf[:idx])
                                tag_buf = tag_buf[idx + 8 :]
                                in_think = False
                            else:
                                hold = self._partial_tag_len(tag_buf, "</think>")
                                if hold:
                                    emit_reason(tag_buf[:-hold])
                                    tag_buf = tag_buf[-hold:]
                                    break
                                else:
                                    emit_reason(tag_buf)
                                    tag_buf = ""

            if tag_buf:
                if in_think:
                    emit_reason(tag_buf)
                else:
                    emit_answer(tag_buf)

            for sent in splitter.flush():
                self.sentence_ready_signal.emit(sent)

            full_ans = "".join(full_answer_parts).strip()
            full_rsn = "".join(full_reason_parts).strip()
            if not full_ans and full_rsn:
                full_ans = "（思考太長被截斷了，可以把 max_tokens 調大再問我！）"
                self.answer_chunk_signal.emit(full_ans)

            self.finished_signal.emit(full_ans, full_rsn, "")
        except Exception as e:
            err_msg = str(e)
            if self.has_image:
                err_msg += "（提示：若附截圖報錯，請確認 B 機已載入 mmproj 視覺檔或模型支援圖片輸入）"
            self.finished_signal.emit("", "", err_msg)
        finally:
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass
            self.messages = None


# ==========================================
# 浮動氣泡視窗
# ==========================================
class SpeechBubble(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        self.label = QLabel("")
        self.label.setWordWrap(True)
        self.label.setMaximumWidth(270)
        self.label.setFont(QFont("Microsoft JhengHei", 10))
        self.label.setStyleSheet(
            """
            QLabel {
                background-color: rgba(20, 26, 46, 232);
                color: #F3F7FF;
                border: 2px solid #60A5FA;
                border-radius: 14px;
                padding: 10px 14px;
            }
            """
        )
        layout.addWidget(self.label)

        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

    def show_message(self, text: str, duration_ms: int = 6500):
        self.label.setText(text)
        self.adjustSize()
        self.show()
        if duration_ms > 0:
            self.hide_timer.start(duration_ms)
        else:
            self.hide_timer.stop()

    def mousePressEvent(self, event):
        self.hide()


# ==========================================
# 對話視窗（內建性格秒切 ＋ 按住講話 ＋ 單次附截圖開關）
# ==========================================
class ChatDialog(QDialog):
    def __init__(self, pet_widget):
        super().__init__()
        self.pet = pet_widget
        self.resize(560, 620)
        self.history: list[dict] = []
        self._reason_header_shown = False
        self._answer_header_shown = False
        self._stream_preview = ""
        self._syncing_persona = False
        self._last_had_image = False

        layout = QVBoxLayout(self)

        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("🎭 目前性格："))
        self.persona_combo = QComboBox()
        self.persona_combo.currentIndexChanged.connect(self._on_persona_selected)
        top_row.addWidget(self.persona_combo, stretch=1)
        edit_persona_btn = QPushButton("編輯性格")
        edit_persona_btn.clicked.connect(lambda: self.pet.open_settings(initial_tab=1))
        top_row.addWidget(edit_persona_btn)
        layout.addLayout(top_row)

        self.chat_view = QTextEdit()
        self.chat_view.setReadOnly(True)
        self.chat_view.setFont(QFont("Microsoft JhengHei", 10))
        self.chat_view.setStyleSheet("background-color: #111827; color: #F3F4F6; border-radius: 8px; padding: 8px;")
        layout.addWidget(self.chat_view)

        opts_row = QHBoxLayout()
        self.deep_think_cb = QCheckBox("開啟原生深度思考")
        self.deep_think_cb.setChecked(True)
        self.show_thought_cb = QCheckBox("顯示思考過程")
        self.show_thought_cb.setChecked(False)

        stop_voice_btn = QPushButton("⏹️ 收聲")
        stop_voice_btn.clicked.connect(self.pet.stop_speaking)

        clear_btn = QPushButton("清空記憶")
        clear_btn.clicked.connect(self.clear_history)

        opts_row.addWidget(self.deep_think_cb)
        opts_row.addWidget(self.show_thought_cb)
        opts_row.addStretch()
        opts_row.addWidget(stop_voice_btn)
        opts_row.addWidget(clear_btn)
        layout.addLayout(opts_row)

        input_row = QHBoxLayout()
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("輸入訊息按 Enter，可先撳「👀 附截圖」或按住「🎤 按住講」...")
        self.input_box.returnPressed.connect(lambda: self.send_message())

        self.attach_screen_btn = QPushButton("👀 附截圖")
        self.attach_screen_btn.setCheckable(True)
        self.attach_screen_btn.setToolTip("按下後，下一則訊息會自動擷取螢幕並壓縮送出（送完自動解除）")
        self.attach_screen_btn.setStyleSheet(
            "QPushButton:checked { background-color: #2563EB; color: white; font-weight: bold; border-radius: 4px; padding: 4px 8px; }"
        )

        self.mic_btn = QPushButton("🎤 按住講")
        self.mic_btn.setToolTip("按住不放講話，放手即時轉文字並送出")
        self.mic_btn.pressed.connect(self.pet.start_ptt_recording)
        self.mic_btn.released.connect(self.pet.stop_ptt_recording)

        self.send_btn = QPushButton("發送")
        self.send_btn.clicked.connect(lambda: self.send_message())

        input_row.addWidget(self.input_box)
        input_row.addWidget(self.attach_screen_btn)
        input_row.addWidget(self.mic_btn)
        input_row.addWidget(self.send_btn)
        layout.addLayout(input_row)

        # 關閉所有按鈕的 QDialog 預設 Enter 觸發（防止按 Enter 發送時誤觸「編輯性格」）
        for btn in self.findChildren(QPushButton):
            btn.setAutoDefault(False)
            btn.setDefault(False)

        self.refresh_personality_ui()
        p = self.pet.get_active_personality()
        self.append_line(
            "系統",
            f"API：{self.pet.cfg['api_url']}｜目前性格：{p['name']}｜截圖檔位：{self.pet.cfg.get('vision_preset', '720p')}",
            "#9CA3AF",
        )

    def refresh_personality_ui(self):
        self._syncing_persona = True
        self.persona_combo.clear()
        for p in self.pet.personalities:
            self.persona_combo.addItem(p["name"], p["id"])
        active_id = self.pet.cfg.get("active_personality_id")
        idx = self.persona_combo.findData(active_id)
        if idx >= 0:
            self.persona_combo.setCurrentIndex(idx)
        self._syncing_persona = False

        active_p = self.pet.get_active_personality()
        self.setWindowTitle(f"與 {active_p.get('pet_name', '大肥魚')} 對話")

    def _on_persona_selected(self):
        if self._syncing_persona:
            return
        pid = self.persona_combo.currentData()
        if pid:
            self.pet.switch_personality(pid)

    def append_line(self, speaker: str, text: str, color: str = "#E5E7EB"):
        safe = html.escape(text).replace("\n", "<br>")
        self.chat_view.append(f'<p style="margin:6px 0;"><b style="color:{color};">{html.escape(speaker)}：</b><br>{safe}</p>')

    def _insert_stream_text(self, text: str, color_hex: str):
        cursor = self.chat_view.textCursor()
        cursor.movePosition(QTextCursor.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color_hex))
        cursor.setCharFormat(fmt)
        cursor.insertText(text)
        self.chat_view.setTextCursor(cursor)
        self.chat_view.ensureCursorVisible()

    def clear_history(self):
        self.history.clear()
        self.chat_view.clear()
        self.pet.stop_speaking()
        self.append_line("系統", "對話記憶已清空。", "#9CA3AF")

    def send_message(
        self,
        override_text: str = None,
        fast_mode_override: bool = None,
        attach_screen: bool = False,
        source_label: str = None,
        delay_ms: int = 120,
    ):
        if not self.send_btn.isEnabled():
            return

        manual_attach = self.attach_screen_btn.isChecked()
        want_screen = bool(attach_screen or manual_attach)
        if manual_attach:
            self.attach_screen_btn.setChecked(False)

        if override_text is not None:
            text = override_text.strip()
        else:
            text = self.input_box.text().strip()
            self.input_box.clear()

        if not text and want_screen:
            user_title = self.pet.get_active_personality().get("user_title") or "你"
            default_vp = self.pet.cfg.get("vision_prompt_default") or "請幫我看看這張螢幕截圖。"
            text = default_vp.replace("{user_title}", user_title)

        if not text:
            return

        self.send_btn.setEnabled(False)
        self.pet.stop_speaking()

        is_voice = source_label == "voice"
        if want_screen:
            def _after_grab(b64: str, meta: str, err: str):
                if err or not b64:
                    self.send_btn.setEnabled(True)
                    self.append_line("截圖失敗", err or "無法取得截圖", "#F87171")
                    self.pet.say(f"截圖失敗：{err}", 5000)
                    return
                tag = "你 (語音+截圖)" if is_voice else "你 (截圖)"
                self._start_llm_request(text, tag, fast_mode_override, b64, meta)

            self.pet.capture_screen_and_run(_after_grab, delay_ms=delay_ms)
        else:
            tag = "你 (語音)" if is_voice else "你"
            self._start_llm_request(text, tag, fast_mode_override, "", "")

    def _start_llm_request(
        self,
        text: str,
        speaker_tag: str,
        fast_mode_override: bool | None,
        image_b64: str,
        image_meta: str,
    ):
        has_image = bool(image_b64)
        self._last_had_image = has_image

        display_text = f"[{image_meta}] {text}" if has_image else text
        self.append_line(speaker_tag, display_text, "#60A5FA")

        profile = self.pet.get_active_personality()
        sys_prompt = build_system_prompt(profile)

        # 歷史紀錄只存純文字，絕對不留 Base64 圖片，避免越傾越慢或撐爆上下文
        if has_image:
            self.history.append({"role": "user", "content": f"（此回合曾附上螢幕截圖 {image_meta}）{text}"})
            user_api_msg = {
                "role": "user",
                "content": [
                    {"type": "text", "text": text},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                    },
                ],
            }
            messages = [{"role": "system", "content": sys_prompt}] + self.history[-24:-1] + [user_api_msg]
        else:
            self.history.append({"role": "user", "content": text})
            messages = [{"role": "system", "content": sys_prompt}] + self.history[-24:]

        if fast_mode_override is not None:
            fast_mode = fast_mode_override
        else:
            fast_mode = not self.deep_think_cb.isChecked()
        temp_val = float(profile.get("temperature_chat", 0.85) if fast_mode else profile.get("temperature_deep", 0.75))
        use_stream = bool(self.pet.cfg.get("tts_stream_chat", True))

        self._reason_header_shown = False
        self._answer_header_shown = False
        self._stream_preview = ""

        self.pet.set_state("think")
        self.pet.say("👀 望緊你個螢幕…💨" if has_image else "思考中…（頭頂冒煙）💨", duration_ms=0)

        worker = LLMWorker(
            self.pet.cfg,
            messages,
            fast_mode=fast_mode,
            stream=use_stream,
            temp_override=temp_val,
            has_image=has_image,
        )
        worker.reasoning_chunk_signal.connect(self._on_reason_chunk)
        worker.answer_chunk_signal.connect(self._on_answer_chunk)
        worker.sentence_ready_signal.connect(self._on_sentence_ready)
        worker.finished_signal.connect(self._on_reply)
        worker.finished.connect(lambda: self.pet.cleanup_worker(worker))
        self.pet.register_worker(worker)
        worker.start()

    def _on_reason_chunk(self, chunk: str):
        if not self.show_thought_cb.isChecked():
            return
        if not self._reason_header_shown:
            self._reason_header_shown = True
            self.chat_view.append('<p style="margin:6px 0;"><b style="color:#9CA3AF;">💭 內心小劇場：</b><br></p>')
        self._insert_stream_text(chunk, "#9CA3AF")

    def _on_answer_chunk(self, chunk: str):
        if not self._answer_header_shown:
            self._answer_header_shown = True
            self.pet.set_state("idle")
            speaker = self.pet.get_active_personality().get("pet_name", "大肥魚")
            self.chat_view.append(f'<p style="margin:6px 0;"><b style="color:#34D399;">{html.escape(speaker)}：</b><br></p>')
        self._insert_stream_text(chunk, "#E5E7EB")

        self._stream_preview += chunk
        preview = self._stream_preview.strip()
        if len(preview) > 70:
            preview = "…" + preview[-68:]
        if preview:
            self.pet.say(preview, duration_ms=0)

    def _on_sentence_ready(self, sentence: str):
        self.pet.speak(sentence)

    def _on_reply(self, answer: str, reasoning: str, error: str):
        self.send_btn.setEnabled(True)
        self.pet.set_state("idle")
        if error:
            self.append_line("連線失敗", f"搵唔到模型或請求出錯：{error}", "#F87171")
            tip = "睇唔到你個螢幕（請檢查 B 機有冇開視覺功能）😵" if self._last_had_image else "搵唔到我個腦（API 連線失敗）😵"
            self.pet.say(tip, 6000)
            return

        if not self._answer_header_shown:
            if reasoning and self.show_thought_cb.isChecked():
                self.append_line("💭 內心小劇場", reasoning, "#9CA3AF")
            speaker = self.pet.get_active_personality().get("pet_name", "大肥魚")
            self.append_line(speaker, answer, "#34D399")
            splitter = StreamSpeechSplitter()
            for sent in splitter.feed(answer) + splitter.flush():
                self.pet.speak(sent)

        self.history.append({"role": "assistant", "content": answer})
        preview = answer if len(answer) <= 75 else answer[:75] + "…"
        self.pet.say(preview, 7000)


# ==========================================
# 分頁設定視窗（大腦 ＋ 性格 ＋ 語音輸出 ＋ 語音輸入 ＋ 視覺截圖）
# ==========================================
class SettingsDialog(QDialog):
    def __init__(self, pet_widget, initial_tab: int = 0):
        super().__init__()
        self.pet = pet_widget
        self.cfg = pet_widget.cfg.copy()
        self._profiles = copy.deepcopy(pet_widget.personalities)
        self._current_persona_idx = -1
        self._loading_persona_ui = False
        self._downloader = None

        self.setWindowTitle("大肥魚 API、性格、語音與視覺設定")
        self.resize(620, 630)

        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()

        # --- 分頁 0：LLM 大腦與外觀 ---
        tab_llm = QWidget()
        form_llm = QFormLayout(tab_llm)

        self.url_edit = QLineEdit(self.cfg["api_url"])
        self.url_edit.setPlaceholderText("本機: http://127.0.0.1:8080/v1/chat/completions 或 B 機 IP")
        self.model_edit = QLineEdit(self.cfg["model"])
        self.key_edit = QLineEdit(self.cfg["api_key"])

        self.height_spin = QSpinBox()
        self.height_spin.setRange(90, 400)
        self.height_spin.setValue(int(self.cfg.get("pet_height", 190)))

        self.chatter_spin = QSpinBox()
        self.chatter_spin.setRange(0, 120)
        self.chatter_spin.setSuffix(" 分鐘（0=關閉）")
        self.chatter_spin.setValue(int(self.cfg.get("auto_chatter_minutes", 8)))

        self.sleep_spin = QSpinBox()
        self.sleep_spin.setRange(0, 180)
        self.sleep_spin.setSuffix(" 分鐘（0=永不自動瞓）")
        self.sleep_spin.setValue(int(self.cfg.get("sleep_after_minutes", 15)))

        self.deep_tokens_spin = QSpinBox()
        self.deep_tokens_spin.setRange(512, 65536)
        self.deep_tokens_spin.setSingleStep(1024)
        self.deep_tokens_spin.setValue(int(self.cfg.get("deep_max_tokens", 16384)))

        self.fast_cb = QCheckBox("閒聊與餵食氣泡關閉思考（回應更快）")
        self.fast_cb.setChecked(bool(self.cfg.get("fast_disable_thinking", True)))

        persona_hint = QLabel("💡 角色名稱、人設 Prompt、語氣、口頭禪同隨機話題，統一喺「🎭 性格與人設」分頁管理（支援匯出／匯入）。")
        persona_hint.setWordWrap(True)
        persona_hint.setStyleSheet("color: #6B7280; font-size: 12px; padding-top: 8px;")

        form_llm.addRow("API 網址 (OpenAI相容)：", self.url_edit)
        form_llm.addRow("模型名稱 (Model/Alias)：", self.model_edit)
        form_llm.addRow("API Key (本機隨便填)：", self.key_edit)
        form_llm.addRow("桌寵身高 (像素)：", self.height_spin)
        form_llm.addRow("隨機自言自語間隔：", self.chatter_spin)
        form_llm.addRow("閒置自動瞓覺：", self.sleep_spin)
        form_llm.addRow("深度模式 Max Tokens：", self.deep_tokens_spin)
        form_llm.addRow("", self.fast_cb)
        form_llm.addRow("", persona_hint)
        self.tabs.addTab(tab_llm, "🧠 大腦與外觀")

        # --- 分頁 1：🎭 性格與人設 ---
        tab_persona = QWidget()
        p_outer = QVBoxLayout(tab_persona)

        p_toolbar = QHBoxLayout()
        self.p_select_combo = QComboBox()
        self.p_select_combo.currentIndexChanged.connect(self._on_persona_combo_changed)
        btn_new = QPushButton("➕ 新增")
        btn_dup = QPushButton("📋 複製")
        btn_del = QPushButton("🗑️ 刪除")
        btn_exp = QPushButton("📤 匯出")
        btn_imp = QPushButton("📥 匯入")
        btn_new.clicked.connect(self._add_new_persona)
        btn_dup.clicked.connect(self._duplicate_persona)
        btn_del.clicked.connect(self._delete_persona)
        btn_exp.clicked.connect(self._export_persona)
        btn_imp.clicked.connect(self._import_persona)
        p_toolbar.addWidget(self.p_select_combo, stretch=1)
        p_toolbar.addWidget(btn_new)
        p_toolbar.addWidget(btn_dup)
        p_toolbar.addWidget(btn_del)
        p_toolbar.addWidget(btn_exp)
        p_toolbar.addWidget(btn_imp)
        p_outer.addLayout(p_toolbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        form_host = QWidget()
        form_p = QFormLayout(form_host)

        self.p_name_edit = QLineEdit()
        self.p_pet_name_edit = QLineEdit()
        self.p_user_title_edit = QLineEdit()

        self.p_lang_combo = QComboBox()
        for code, label in LANGUAGE_STYLES:
            self.p_lang_combo.addItem(label, code)

        self.p_len_combo = QComboBox()
        for code, label in CHAT_LENGTHS:
            self.p_len_combo.addItem(label, code)

        self.p_traits_edit = QLineEdit()
        self.p_catch_edit = QLineEdit()

        self.p_lore_edit = QTextEdit()
        self.p_lore_edit.setFixedHeight(70)

        self.p_temp_chat = QDoubleSpinBox()
        self.p_temp_chat.setRange(0.0, 1.5)
        self.p_temp_chat.setSingleStep(0.05)
        self.p_temp_deep = QDoubleSpinBox()
        self.p_temp_deep.setRange(0.0, 1.5)
        self.p_temp_deep.setSingleStep(0.05)
        temp_row = QHBoxLayout()
        temp_row.addWidget(QLabel("閒聊/快速:"))
        temp_row.addWidget(self.p_temp_chat)
        temp_row.addSpacing(12)
        temp_row.addWidget(QLabel("深度思考:"))
        temp_row.addWidget(self.p_temp_deep)
        temp_row.addStretch()

        self.p_wake_bubble_edit = QLineEdit()
        self.p_wake_reply_edit = QLineEdit()
        self.p_feed_edit = QLineEdit()
        self.p_chatter_edit = QTextEdit()
        self.p_chatter_edit.setFixedHeight(56)
        self.p_custom_prompt_edit = QTextEdit()
        self.p_custom_prompt_edit.setFixedHeight(72)
        self.p_custom_prompt_edit.setPlaceholderText("留空＝用上方欄位自動組裝；若填寫內容，將直接覆蓋自動組裝結果")

        self.p_preview_edit = QTextEdit()
        self.p_preview_edit.setReadOnly(True)
        self.p_preview_edit.setFixedHeight(92)
        self.p_preview_edit.setStyleSheet("background-color: #1F2937; color: #D1D5DB; font-size: 11px;")

        form_p.addRow("選單預設名稱：", self.p_name_edit)
        form_p.addRow("角色名字：", self.p_pet_name_edit)
        form_p.addRow("對用戶稱呼：", self.p_user_title_edit)
        form_p.addRow("回覆語言與口吻：", self.p_lang_combo)
        form_p.addRow("閒聊回覆長度：", self.p_len_combo)
        form_p.addRow("性格標籤：", self.p_traits_edit)
        form_p.addRow("口頭禪／梗：", self.p_catch_edit)
        form_p.addRow("背景與行為規則：", self.p_lore_edit)
        form_p.addRow("溫度 (Temp)：", temp_row)
        form_p.addRow("喚醒氣泡文字：", self.p_wake_bubble_edit)
        form_p.addRow("喚醒語音應答：", self.p_wake_reply_edit)
        form_p.addRow("餵白飯提示詞：", self.p_feed_edit)
        form_p.addRow("隨機話題(每行1條)：", self.p_chatter_edit)
        form_p.addRow("進階覆寫 Prompt：", self.p_custom_prompt_edit)
        form_p.addRow("最終 Prompt 預覽：", self.p_preview_edit)

        scroll.setWidget(form_host)
        p_outer.addWidget(scroll)
        self.tabs.addTab(tab_persona, "🎭 性格與人設")

        for w in (self.p_pet_name_edit, self.p_user_title_edit, self.p_traits_edit, self.p_catch_edit):
            w.textChanged.connect(self._update_persona_preview)
        self.p_name_edit.textChanged.connect(self._on_persona_display_name_edited)
        self.p_lang_combo.currentIndexChanged.connect(self._update_persona_preview)
        self.p_len_combo.currentIndexChanged.connect(self._update_persona_preview)
        self.p_lore_edit.textChanged.connect(self._update_persona_preview)
        self.p_custom_prompt_edit.textChanged.connect(self._update_persona_preview)
        self._reload_persona_combo(select_id=self.cfg.get("active_personality_id"))

        # --- 分頁 2：TTS 語音輸出 ---
        tab_tts = QWidget()
        form_tts = QFormLayout(tab_tts)

        self.tts_enable_cb = QCheckBox("啟用語音發聲（可在右鍵選單隨時靜音）")
        self.tts_enable_cb.setChecked(bool(self.cfg.get("tts_enabled", True)))

        self.tts_mode_combo = QComboBox()
        for code, label in TTS_MODES:
            self.tts_mode_combo.addItem(label, code)
        cur_idx = self.tts_mode_combo.findData(self.cfg.get("tts_mode", "genie_local"))
        if cur_idx >= 0:
            self.tts_mode_combo.setCurrentIndex(cur_idx)
        self.tts_mode_combo.currentIndexChanged.connect(lambda: self._refresh_tts_fields(False))

        self.tts_voice_combo = QComboBox()
        self.tts_voice_combo.setEditable(True)

        self.tts_url_edit = QLineEdit(self.cfg.get("tts_api_url", "http://127.0.0.1:8000/tts"))
        self.tts_model_edit = QLineEdit(self.cfg.get("tts_api_model", "tts-1"))
        self.tts_key_edit = QLineEdit(self.cfg.get("tts_api_key", "sk-local"))

        self.tts_threads_spin = QSpinBox()
        self.tts_threads_spin.setRange(1, 16)
        self.tts_threads_spin.setSuffix(" 執行緒（9900 建議 4）")
        self.tts_threads_spin.setValue(int(self.cfg.get("tts_cpu_threads", 4)))

        self.tts_stream_cb = QCheckBox("對話時邊出字邊講嘢（流式同步發聲）")
        self.tts_stream_cb.setChecked(bool(self.cfg.get("tts_stream_chat", True)))

        self.tts_bubble_cb = QCheckBox("餵白飯與隨機氣泡亦自動發聲")
        self.tts_bubble_cb.setChecked(bool(self.cfg.get("tts_bubble_speak", True)))

        test_tts_btn = QPushButton("🔊 試聽目前語音設定")
        test_tts_btn.clicked.connect(self.test_tts)

        form_tts.addRow("", self.tts_enable_cb)
        form_tts.addRow("語音引擎模式：", self.tts_mode_combo)
        form_tts.addRow("聲線 / 角色名：", self.tts_voice_combo)
        form_tts.addRow("TTS API 網址：", self.tts_url_edit)
        form_tts.addRow("API 模型名：", self.tts_model_edit)
        form_tts.addRow("API Key：", self.tts_key_edit)
        form_tts.addRow("本機 CPU 上限：", self.tts_threads_spin)
        form_tts.addRow("", self.tts_stream_cb)
        form_tts.addRow("", self.tts_bubble_cb)
        form_tts.addRow("", test_tts_btn)
        self.tabs.addTab(tab_tts, "🔊 語音輸出")

        # --- 分頁 3：STT 語音輸入 ---
        tab_stt = QWidget()
        form_stt = QFormLayout(tab_stt)

        self.stt_mode_combo = QComboBox()
        for code, label in STT_MODES:
            self.stt_mode_combo.addItem(label, code)
        idx = self.stt_mode_combo.findData(self.cfg.get("stt_mode", "off"))
        if idx >= 0:
            self.stt_mode_combo.setCurrentIndex(idx)

        self.stt_hotkey_combo = QComboBox()
        for code, label, _ in HOTKEY_OPTIONS:
            self.stt_hotkey_combo.addItem(label, code)
        hk_idx = self.stt_hotkey_combo.findData(self.cfg.get("stt_hotkey", "F8"))
        if hk_idx >= 0:
            self.stt_hotkey_combo.setCurrentIndex(hk_idx)

        self.stt_wake_edit = QLineEdit(self.cfg.get("stt_wake_words", "大肥魚,大肥鱼,肥魚,肥鱼,大飛魚"))
        self.stt_wake_edit.setPlaceholderText("多個喚醒詞請用逗號隔開，例：大肥魚,肥魚,小魚")

        self.stt_lang_combo = QComboBox()
        for code, label in STT_LANG_OPTIONS:
            self.stt_lang_combo.addItem(label, code)
        l_idx = self.stt_lang_combo.findData(self.cfg.get("stt_language", "auto"))
        if l_idx >= 0:
            self.stt_lang_combo.setCurrentIndex(l_idx)

        self.stt_threads_spin = QSpinBox()
        self.stt_threads_spin.setRange(1, 16)
        self.stt_threads_spin.setSuffix(" 執行緒（9900 建議 4）")
        self.stt_threads_spin.setValue(int(self.cfg.get("stt_cpu_threads", 4)))

        self.stt_vad_spin = QSpinBox()
        self.stt_vad_spin.setRange(20, 90)
        self.stt_vad_spin.setSuffix(" %（越低越靈敏，雜音多可調高至 65）")
        self.stt_vad_spin.setValue(int(self.cfg.get("stt_vad_threshold", 50)))

        self.stt_deep_cb = QCheckBox("語音提問開啟原生深度思考（不勾選回應最快）")
        self.stt_deep_cb.setChecked(bool(self.cfg.get("stt_deep_think", False)))

        self.stt_popup_cb = QCheckBox("語音提問時自動彈出對話視窗")
        self.stt_popup_cb.setChecked(bool(self.cfg.get("stt_popup_chat", False)))

        self.stt_model_status = QLabel("")
        self.stt_model_status.setWordWrap(True)
        self.stt_dl_btn = QPushButton("⬇️ 一鍵下載 SenseVoice + Silero VAD 模型（約 235MB）")
        self.stt_dl_btn.clicked.connect(self.start_download_stt_models)
        self._update_stt_model_status()

        wake_tip = QLabel("喚醒詞設定獨立於性格預設：切換性格後，一樣可以用你填嘅喚醒詞叫佢。")
        wake_tip.setWordWrap(True)
        wake_tip.setStyleSheet("color: #6B7280; font-size: 11px;")

        form_stt.addRow("語音輸入模式：", self.stt_mode_combo)
        form_stt.addRow("全局按住講快捷鍵：", self.stt_hotkey_combo)
        form_stt.addRow("免手撳自訂喚醒詞：", self.stt_wake_edit)
        form_stt.addRow("識別語言：", self.stt_lang_combo)
        form_stt.addRow("CPU 執行緒上限：", self.stt_threads_spin)
        form_stt.addRow("免手撳人聲門檻：", self.stt_vad_spin)
        form_stt.addRow("", self.stt_deep_cb)
        form_stt.addRow("", self.stt_popup_cb)
        form_stt.addRow("模型狀態：", self.stt_model_status)
        form_stt.addRow("", self.stt_dl_btn)
        form_stt.addRow("", wake_tip)
        self.tabs.addTab(tab_stt, "🎤 語音輸入")

        # --- 分頁 4：👀 視覺與截圖 ---
        tab_vis = QWidget()
        form_vis = QFormLayout(tab_vis)

        self.vis_enable_cb = QCheckBox("啟用輕量視覺功能（快捷鍵與語音自動截圖）")
        self.vis_enable_cb.setChecked(bool(self.cfg.get("vision_enabled", True)))

        self.vis_preset_combo = QComboBox()
        for code, (label, _, _, _) in VISION_PRESETS.items():
            self.vis_preset_combo.addItem(label, code)
        vp_idx = self.vis_preset_combo.findData(self.cfg.get("vision_preset", "720p"))
        if vp_idx >= 0:
            self.vis_preset_combo.setCurrentIndex(vp_idx)

        self.vis_screen_combo = QComboBox()
        for code, label in VISION_SCREEN_MODES:
            self.vis_screen_combo.addItem(label, code)
        vs_idx = self.vis_screen_combo.findData(self.cfg.get("vision_screen_mode", "cursor"))
        if vs_idx >= 0:
            self.vis_screen_combo.setCurrentIndex(vs_idx)

        self.vis_hotkey_combo = QComboBox()
        for code, label, _ in HOTKEY_OPTIONS:
            self.vis_hotkey_combo.addItem(label, code)
        vh_idx = self.vis_hotkey_combo.findData(self.cfg.get("vision_hotkey", "F9"))
        if vh_idx >= 0:
            self.vis_hotkey_combo.setCurrentIndex(vh_idx)

        self.vis_voice_cb = QCheckBox("語音提問包含以下關鍵詞時，自動擷取螢幕並附圖")
        self.vis_voice_cb.setChecked(bool(self.cfg.get("vision_voice_trigger", True)))

        self.vis_kw_edit = QLineEdit(
            self.cfg.get("vision_keywords", "螢幕,屏幕,畫面,画面,睇下,睇螢幕,看一下,看螢幕,報錯,报错,screen,screenshot")
        )
        self.vis_kw_edit.setPlaceholderText("多個關鍵詞用逗號隔開，自動相容繁簡")

        self.vis_hide_cb = QCheckBox("截圖瞬間自動隱藏大肥魚與對話窗（避免影到自己）")
        self.vis_hide_cb.setChecked(bool(self.cfg.get("vision_hide_pet", True)))

        self.vis_popup_cb = QCheckBox("快捷鍵／右鍵一鍵睇螢幕時自動彈出對話視窗")
        self.vis_popup_cb.setChecked(bool(self.cfg.get("vision_popup_chat", False)))

        self.vis_deep_cb = QCheckBox("一鍵睇螢幕開啟原生深度思考（不勾選回應最快）")
        self.vis_deep_cb.setChecked(bool(self.cfg.get("vision_deep_think", False)))

        self.vis_prompt_edit = QTextEdit(
            self.cfg.get(
                "vision_prompt_default",
                "（請看看{user_title}現在的螢幕畫面，用符合你性格的語氣簡短吐槽或評論一下，不超過 35 字）",
            )
        )
        self.vis_prompt_edit.setFixedHeight(64)

        test_vis_btn = QPushButton("🧪 測試截圖解析度與 JPEG 體積（不會發送）")
        test_vis_btn.clicked.connect(self.test_vision_capture)

        vis_tip = QLabel(
            "💡 記憶體保護：截圖只在當回合傳給 B 機分析一次，對話紀錄僅保留文字標記，不會越傾越慢。"
            "\n提示：日常桌面與無邊框遊戲截圖正常；獨佔全螢幕或 HDR 遊戲有機會截到黑屏或過曝。"
        )
        vis_tip.setWordWrap(True)
        vis_tip.setStyleSheet("color: #6B7280; font-size: 11px;")

        form_vis.addRow("", self.vis_enable_cb)
        form_vis.addRow("截圖解析度檔位：", self.vis_preset_combo)
        form_vis.addRow("多螢幕擷取目標：", self.vis_screen_combo)
        form_vis.addRow("一鍵睇螢幕快捷鍵：", self.vis_hotkey_combo)
        form_vis.addRow("", self.vis_voice_cb)
        form_vis.addRow("語音觸發關鍵詞：", self.vis_kw_edit)
        form_vis.addRow("", self.vis_hide_cb)
        form_vis.addRow("", self.vis_popup_cb)
        form_vis.addRow("", self.vis_deep_cb)
        form_vis.addRow("一鍵睇螢幕提示詞：", self.vis_prompt_edit)
        form_vis.addRow("", test_vis_btn)
        form_vis.addRow("", vis_tip)
        self.tabs.addTab(tab_vis, "👀 視覺與截圖")

        if 0 <= initial_tab < self.tabs.count():
            self.tabs.setCurrentIndex(initial_tab)

        layout.addWidget(self.tabs)
        self._refresh_tts_fields(keep_current_voice=True)

        btn_row = QHBoxLayout()
        test_btn = QPushButton("測試 LLM 連線")
        test_btn.clicked.connect(self.test_connection)
        save_btn = QPushButton("儲存並套用")
        save_btn.clicked.connect(self.save_and_close)
        btn_row.addWidget(test_btn)
        btn_row.addStretch()
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

        for btn in self.findChildren(QPushButton):
            btn.setAutoDefault(False)
            btn.setDefault(False)

    # --- 測試截圖 ---
    def test_vision_capture(self):
        preset = self.vis_preset_combo.currentData()
        screen_mode = self.vis_screen_combo.currentData()
        hide_pet = self.vis_hide_cb.isChecked()
        pet_was_vis = self.pet.isVisible()
        self.hide()
        if hide_pet and pet_was_vis:
            self.pet.hide()

        def _do_test():
            try:
                b64, w, h, kb = capture_screen_jpeg_b64(preset=preset, screen_mode=screen_mode)
                b64_kb = len(b64) / 1024.0
                del b64
                if hide_pet and pet_was_vis:
                    self.pet.show()
                self.show()
                QMessageBox.information(
                    self,
                    "截圖測試成功",
                    f"✅ 截圖完成並已即時釋放記憶體！\n\n尺寸：{w}×{h}\nJPEG 體積：{kb:.1f} KB\nBase64 傳輸約：{b64_kb:.1f} KB",
                )
            except Exception as e:
                if hide_pet and pet_was_vis:
                    self.pet.show()
                self.show()
                QMessageBox.warning(self, "截圖測試失敗", f"❌ 截圖失敗：\n{e}")

        QTimer.singleShot(180, _do_test)

    # --- 性格分頁邏輯 ---
    def _reload_persona_combo(self, select_id: str = None):
        self._loading_persona_ui = True
        self.p_select_combo.clear()
        for p in self._profiles:
            self.p_select_combo.addItem(p["name"], p["id"])
        target_idx = 0
        if select_id:
            found = self.p_select_combo.findData(select_id)
            if found >= 0:
                target_idx = found
        self.p_select_combo.setCurrentIndex(target_idx)
        self._current_persona_idx = target_idx
        self._loading_persona_ui = False
        self._load_persona_to_widgets(target_idx)

    def _load_persona_to_widgets(self, idx: int):
        if not (0 <= idx < len(self._profiles)):
            return
        self._loading_persona_ui = True
        p = self._profiles[idx]
        self.p_name_edit.setText(p.get("name", ""))
        self.p_pet_name_edit.setText(p.get("pet_name", ""))
        self.p_user_title_edit.setText(p.get("user_title", ""))
        li = self.p_lang_combo.findData(p.get("language_style", "zh_tw_written"))
        self.p_lang_combo.setCurrentIndex(max(0, li))
        ln = self.p_len_combo.findData(p.get("chat_length", "short"))
        self.p_len_combo.setCurrentIndex(max(0, ln))
        self.p_traits_edit.setText(p.get("traits", ""))
        self.p_catch_edit.setText(p.get("catchphrases", ""))
        self.p_lore_edit.setPlainText(p.get("extra_lore", ""))
        self.p_temp_chat.setValue(float(p.get("temperature_chat", 0.85)))
        self.p_temp_deep.setValue(float(p.get("temperature_deep", 0.75)))
        self.p_wake_bubble_edit.setText(p.get("wake_bubble", ""))
        self.p_wake_reply_edit.setText(p.get("wake_reply", ""))
        self.p_feed_edit.setText(p.get("feed_prompt", ""))
        self.p_chatter_edit.setPlainText("\n".join(p.get("chatter_prompts", [])))
        self.p_custom_prompt_edit.setPlainText(p.get("custom_prompt", ""))
        self._loading_persona_ui = False
        self._update_persona_preview()

    def _flush_widgets_to_profile(self, idx: int):
        if self._loading_persona_ui or not (0 <= idx < len(self._profiles)):
            return
        p = self._profiles[idx]
        p["name"] = self.p_name_edit.text().strip() or p.get("pet_name") or "未命名性格"
        p["pet_name"] = self.p_pet_name_edit.text().strip() or "大肥魚"
        p["user_title"] = self.p_user_title_edit.text().strip() or "你"
        p["language_style"] = self.p_lang_combo.currentData()
        p["chat_length"] = self.p_len_combo.currentData()
        p["traits"] = self.p_traits_edit.text().strip()
        p["catchphrases"] = self.p_catch_edit.text().strip()
        p["extra_lore"] = self.p_lore_edit.toPlainText().strip()
        p["temperature_chat"] = round(self.p_temp_chat.value(), 2)
        p["temperature_deep"] = round(self.p_temp_deep.value(), 2)
        p["wake_bubble"] = self.p_wake_bubble_edit.text().strip()
        p["wake_reply"] = self.p_wake_reply_edit.text().strip()
        p["feed_prompt"] = self.p_feed_edit.text().strip()
        chatter_lines = [ln.strip() for ln in self.p_chatter_edit.toPlainText().splitlines() if ln.strip()]
        p["chatter_prompts"] = chatter_lines
        p["custom_prompt"] = self.p_custom_prompt_edit.toPlainText().strip()

    def _on_persona_display_name_edited(self, text: str):
        if self._loading_persona_ui or not (0 <= self._current_persona_idx < len(self._profiles)):
            return
        self._loading_persona_ui = True
        self.p_select_combo.setItemText(self._current_persona_idx, text.strip() or "未命名性格")
        self._loading_persona_ui = False

    def _update_persona_preview(self):
        if self._loading_persona_ui:
            return
        tmp = {
            "pet_name": self.p_pet_name_edit.text().strip() or "大肥魚",
            "user_title": self.p_user_title_edit.text().strip() or "你",
            "language_style": self.p_lang_combo.currentData(),
            "chat_length": self.p_len_combo.currentData(),
            "traits": self.p_traits_edit.text().strip(),
            "catchphrases": self.p_catch_edit.text().strip(),
            "extra_lore": self.p_lore_edit.toPlainText().strip(),
            "custom_prompt": self.p_custom_prompt_edit.toPlainText().strip(),
        }
        self.p_preview_edit.setPlainText(build_system_prompt(tmp))

    def _on_persona_combo_changed(self, new_idx: int):
        if self._loading_persona_ui or new_idx < 0:
            return
        self._flush_widgets_to_profile(self._current_persona_idx)
        self._current_persona_idx = new_idx
        self._load_persona_to_widgets(new_idx)

    def _make_unique_id(self, base_id: str) -> str:
        existing = {p["id"] for p in self._profiles}
        if base_id not in existing:
            return base_id
        n = 1
        while f"{base_id}_{n}" in existing:
            n += 1
        return f"{base_id}_{n}"

    def _add_new_persona(self):
        self._flush_widgets_to_profile(self._current_persona_idx)
        np = copy.deepcopy(PROFILE_TEMPLATE)
        np["id"] = self._make_unique_id(f"custom_{int(time.time())}")
        np["name"] = "✨ 我的自訂性格"
        self._profiles.append(np)
        self._reload_persona_combo(select_id=np["id"])

    def _duplicate_persona(self):
        self._flush_widgets_to_profile(self._current_persona_idx)
        if not (0 <= self._current_persona_idx < len(self._profiles)):
            return
        cp = copy.deepcopy(self._profiles[self._current_persona_idx])
        cp["id"] = self._make_unique_id(f"{cp['id']}_copy")
        cp["name"] = f"{cp['name']} (副本)"
        self._profiles.append(cp)
        self._reload_persona_combo(select_id=cp["id"])

    def _delete_persona(self):
        if len(self._profiles) <= 1:
            QMessageBox.information(self, "無法刪除", "至少需要保留一套性格預設。")
            return
        idx = self._current_persona_idx
        name = self._profiles[idx]["name"]
        if QMessageBox.question(self, "確認刪除", f"確定要刪除性格「{name}」嗎？") != QMessageBox.Yes:
            return
        self._profiles.pop(idx)
        next_id = self._profiles[min(idx, len(self._profiles) - 1)]["id"]
        self._reload_persona_combo(select_id=next_id)

    def _export_persona(self):
        self._flush_widgets_to_profile(self._current_persona_idx)
        p = self._profiles[self._current_persona_idx]
        default_name = re.sub(r'[\\/:*?"<>|\s]+', "_", p["id"]) + ".json"
        path, _ = QFileDialog.getSaveFileName(self, "匯出性格卡 JSON", str(BASE_DIR / default_name), "JSON Files (*.json)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(p, f, ensure_ascii=False, indent=2)
            QMessageBox.information(self, "匯出成功", f"✅ 已將性格卡匯出至：\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "匯出失敗", str(e))

    def _import_persona(self):
        self._flush_widgets_to_profile(self._current_persona_idx)
        path, _ = QFileDialog.getOpenFileName(self, "匯入性格卡 JSON", str(BASE_DIR), "JSON Files (*.json)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            items = data if isinstance(data, list) else [data]
            last_id = None
            count = 0
            for item in items:
                if not isinstance(item, dict):
                    continue
                np = normalize_profile(item)
                np["id"] = self._make_unique_id(np["id"])
                self._profiles.append(np)
                last_id = np["id"]
                count += 1
            if count == 0:
                raise ValueError("檔案內找不到有效的性格設定。")
            self._reload_persona_combo(select_id=last_id)
            QMessageBox.information(self, "匯入成功", f"✅ 成功匯入 {count} 套性格設定！請記得按「儲存並套用」。")
        except Exception as e:
            QMessageBox.warning(self, "匯入失敗", f"❌ 無法讀取性格檔：{e}")

    # --- STT & TTS 設定 ---
    def _update_stt_model_status(self):
        m, t, v = find_stt_model_files()
        if m and t and v:
            self.stt_model_status.setText("✅ 已就緒（models/stt/）")
            self.stt_model_status.setStyleSheet("color: #10B981; font-weight: bold;")
            self.stt_dl_btn.setText("🔄 模型已存在（重新檢查）")
        else:
            self.stt_model_status.setText("⚠️ 尚未下載模型，請按下方按鈕一鍵下載")
            self.stt_model_status.setStyleSheet("color: #F59E0B;")

    def start_download_stt_models(self):
        if self._downloader and self._downloader.isRunning():
            return
        self.stt_dl_btn.setEnabled(False)
        self.stt_model_status.setStyleSheet("color: #3B82F6;")
        self.stt_model_status.setText("正在連線 GitHub 下載模型…")
        self._downloader = STTModelDownloader(self)
        self._downloader.progress_signal.connect(self.stt_model_status.setText)
        self._downloader.finished_signal.connect(self._on_stt_dl_done)
        self._downloader.start()

    def _on_stt_dl_done(self, ok: bool, msg: str):
        self.stt_dl_btn.setEnabled(True)
        self._update_stt_model_status()
        if ok:
            QMessageBox.information(self, "下載完成", msg)
        else:
            QMessageBox.warning(self, "下載失敗", msg)

    def _get_selected_voice_code(self) -> str:
        text = self.tts_voice_combo.currentText().strip()
        idx = self.tts_voice_combo.currentIndex()
        if idx >= 0 and self.tts_voice_combo.itemText(idx) == text:
            data = self.tts_voice_combo.itemData(idx)
            if data:
                return str(data)
        return text.split("（")[0].strip()

    def _refresh_tts_fields(self, keep_current_voice: bool):
        mode = self.tts_mode_combo.currentData()
        self.tts_voice_combo.clear()
        for code, label in TTS_VOICE_PRESETS.get(mode, []):
            self.tts_voice_combo.addItem(label, code)

        if keep_current_voice:
            saved = self.cfg.get("tts_voice", "")
            idx = self.tts_voice_combo.findData(saved)
            if idx >= 0:
                self.tts_voice_combo.setCurrentIndex(idx)
            elif saved:
                self.tts_voice_combo.setEditText(saved)
        elif self.tts_voice_combo.count() > 0:
            self.tts_voice_combo.setCurrentIndex(0)

        need_url = mode in ("genie_api", "openai_api")
        self.tts_url_edit.setEnabled(need_url)
        self.tts_model_edit.setEnabled(mode == "openai_api")
        self.tts_key_edit.setEnabled(mode == "openai_api")
        self.tts_threads_spin.setEnabled(mode == "genie_local")

        if not keep_current_voice:
            if mode == "genie_api" and "audio/speech" in self.tts_url_edit.text():
                self.tts_url_edit.setText("http://127.0.0.1:8000/tts")
            elif mode == "openai_api" and self.tts_url_edit.text().endswith("/tts"):
                self.tts_url_edit.setText("http://127.0.0.1:8880/v1/audio/speech")

    def _collect_cfg(self) -> dict:
        c = self.cfg.copy()
        c["api_url"] = self.url_edit.text().strip()
        c["model"] = self.model_edit.text().strip()
        c["api_key"] = self.key_edit.text().strip()
        c["pet_height"] = self.height_spin.value()
        c["auto_chatter_minutes"] = self.chatter_spin.value()
        c["sleep_after_minutes"] = self.sleep_spin.value()
        c["deep_max_tokens"] = self.deep_tokens_spin.value()
        c["fast_disable_thinking"] = self.fast_cb.isChecked()
        if 0 <= self._current_persona_idx < len(self._profiles):
            c["active_personality_id"] = self._profiles[self._current_persona_idx]["id"]
        # TTS
        c["tts_enabled"] = self.tts_enable_cb.isChecked()
        c["tts_mode"] = self.tts_mode_combo.currentData()
        c["tts_voice"] = self._get_selected_voice_code()
        c["tts_api_url"] = self.tts_url_edit.text().strip()
        c["tts_api_model"] = self.tts_model_edit.text().strip()
        c["tts_api_key"] = self.tts_key_edit.text().strip()
        c["tts_cpu_threads"] = self.tts_threads_spin.value()
        c["tts_stream_chat"] = self.tts_stream_cb.isChecked()
        c["tts_bubble_speak"] = self.tts_bubble_cb.isChecked()
        # STT
        c["stt_mode"] = self.stt_mode_combo.currentData()
        c["stt_hotkey"] = self.stt_hotkey_combo.currentData()
        c["stt_wake_words"] = self.stt_wake_edit.text().strip()
        c["stt_language"] = self.stt_lang_combo.currentData()
        c["stt_cpu_threads"] = self.stt_threads_spin.value()
        c["stt_vad_threshold"] = self.stt_vad_spin.value()
        c["stt_deep_think"] = self.stt_deep_cb.isChecked()
        c["stt_popup_chat"] = self.stt_popup_cb.isChecked()
        # Vision
        c["vision_enabled"] = self.vis_enable_cb.isChecked()
        c["vision_preset"] = self.vis_preset_combo.currentData()
        c["vision_screen_mode"] = self.vis_screen_combo.currentData()
        c["vision_hotkey"] = self.vis_hotkey_combo.currentData()
        c["vision_voice_trigger"] = self.vis_voice_cb.isChecked()
        c["vision_keywords"] = self.vis_kw_edit.text().strip()
        c["vision_hide_pet"] = self.vis_hide_cb.isChecked()
        c["vision_popup_chat"] = self.vis_popup_cb.isChecked()
        c["vision_deep_think"] = self.vis_deep_cb.isChecked()
        c["vision_prompt_default"] = self.vis_prompt_edit.toPlainText().strip()
        return c

    def test_tts(self):
        tmp_cfg = self._collect_cfg()
        if tmp_cfg["tts_mode"] == "off":
            QMessageBox.information(self, "語音已關閉", "請先揀選一種語音引擎模式再試聽。")
            return
        voice = tmp_cfg["tts_voice"].lower()
        if "mika" in voice or "ja-jp" in voice:
            sample = "ご主人様、こんにちは！白いご飯が食べたいです！"
        elif "zh-hk" in voice:
            sample = "主人你好！我係大肥魚，今日有冇白飯食呀？"
        elif voice.startswith("en-"):
            sample = "Hello master! I am Big Fat Fish. Do we have white rice today?"
        else:
            sample = "主人你好，我是大肥魚，今天有熱騰騰的白飯可以吃嗎？"
        self.pet.stop_speaking()
        self.pet.tts.enqueue(sample, override_cfg=tmp_cfg)

    def test_connection(self):
        try:
            resp = requests.post(
                self.url_edit.text().strip(),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.key_edit.text().strip()}"},
                json={"model": self.model_edit.text().strip(), "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 16},
                timeout=10,
            )
            resp.raise_for_status()
            QMessageBox.information(self, "連線成功", "✅ 成功連上本地 LLM 伺服器！")
        except Exception as e:
            QMessageBox.warning(self, "連線失敗", f"❌ 無法連線：\n{e}\n\n提示：請確認 llama-server / Ollama 已啟動，且 B 機已開 --host 0.0.0.0。")

    def save_and_close(self):
        self._flush_widgets_to_profile(self._current_persona_idx)
        new_cfg = self._collect_cfg()
        if (
            new_cfg.get("stt_mode") in ("ptt", "both")
            and new_cfg.get("vision_enabled")
            and new_cfg.get("stt_hotkey") != "NONE"
            and new_cfg.get("stt_hotkey") == new_cfg.get("vision_hotkey")
        ):
            QMessageBox.warning(
                self,
                "快捷鍵重複",
                f"語音按住講同截圖快捷鍵都設成「{new_cfg['stt_hotkey']}」，請改其中一個以免同時觸發。",
            )
            return
        save_config(new_cfg)
        save_personalities(self._profiles)
        self.pet.apply_new_config(new_cfg, self._profiles)
        self.accept()


# ==========================================
# 主桌寵視窗
# ==========================================
class FatFishPet(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.personalities = load_personalities()
        self._ensure_valid_active_personality()

        self._workers: list[QThread] = []
        self._current_audio_file: str | None = None

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.sprites = load_pet_sprites(int(self.cfg.get("pet_height", 190)))
        self._resize_canvas()

        self.state = "idle"
        self.facing_right = True
        self.walk_speed = 2.0
        self.vy = 0.0
        self.is_falling = False
        self.drag_offset = QPoint()
        self.drag_tilt = 0.0
        self.last_mouse_x = 0
        self.tick_count = 0
        self.idle_seconds = 0
        self.click_through = False

        self.frame_index = 0
        self.frame_elapsed_ms = 0

        self.audio_source = None
        self.audio_io = None
        self.is_ptt_recording = False
        self.ptt_buffer = bytearray()
        self._hotkey_was_down = False
        self._vision_hotkey_was_down = False
        self._vision_capturing = False
        self._awake_until = 0.0

        geo = QApplication.primaryScreen().availableGeometry()
        self.move(geo.right() - self.width() - 60, geo.bottom() - self.height() + 18)

        self.bubble = SpeechBubble()
        self.chat_dialog = None

        self.media_player = None
        self.audio_output = None
        if HAS_MULTIMEDIA:
            self.audio_output = QAudioOutput(self)
            self.audio_output.setVolume(1.0)
            self.media_player = QMediaPlayer(self)
            self.media_player.setAudioOutput(self.audio_output)
            self.media_player.mediaStatusChanged.connect(self._on_media_status)
            self.media_player.errorOccurred.connect(self._on_media_error)

        self._unmute_vad_timer = QTimer(self)
        self._unmute_vad_timer.setSingleShot(True)
        self._unmute_vad_timer.timeout.connect(self._on_unmute_after_tts)

        self.tts = TTSManager(lambda: self.cfg)
        self.tts.play_file_signal.connect(self._play_audio_file)
        self.tts.speaking_state_signal.connect(self._on_tts_speaking_changed)
        self.tts.error_signal.connect(lambda err: self.say(err, 6000))
        self.tts.start()

        self.stt = STTWorker(lambda: self.cfg)
        self.stt.recognized_signal.connect(self._on_stt_recognized)
        self.stt.status_signal.connect(lambda s: self.say(s, 3500))
        self.stt.error_signal.connect(lambda e: self.say(e, 6500))
        self.stt.start()

        self.setup_tray()

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.on_anim_tick)
        self.anim_timer.start(33)

        self.ai_timer = QTimer(self)
        self.ai_timer.timeout.connect(self.on_behavior_tick)
        self.ai_timer.start(1000)

        self.chatter_timer = QTimer(self)
        self.chatter_timer.timeout.connect(self.trigger_random_chatter)
        self.restart_chatter_timer()

        self.hotkey_timer = QTimer(self)
        self.hotkey_timer.timeout.connect(self._poll_global_hotkey)
        self.hotkey_timer.start(40)

        self._sync_mic_lifecycle()
        self._init_companion_mode()

        self.show()
        active_p = self.get_active_personality()
        self.say(f"{active_p['pet_name']}報到！右鍵可以傾計、睇螢幕、餵白飯或者切換性格～🍚", 6000)

    # ------------------------------------------
    # 視覺截圖與快捷切換
    # ------------------------------------------
    def capture_screen_and_run(self, callback, delay_ms: int = 120):
        if self._vision_capturing:
            return
        self._vision_capturing = True
        hide_pet = bool(self.cfg.get("vision_hide_pet", True))
        pet_was_visible = self.isVisible()
        bubble_was_visible = self.bubble.isVisible()
        chat_was_visible = self.chat_dialog is not None and self.chat_dialog.isVisible()

        if hide_pet:
            if bubble_was_visible:
                self.bubble.hide()
            if pet_was_visible:
                self.hide()
            if chat_was_visible:
                self.chat_dialog.hide()

        def _do_grab():
            b64 = ""
            meta = ""
            err = ""
            try:
                b64, w, h, kb = capture_screen_jpeg_b64(
                    preset=self.cfg.get("vision_preset", "720p"),
                    screen_mode=self.cfg.get("vision_screen_mode", "cursor"),
                )
                meta = f"{w}×{h}, {kb:.0f}KB"
            except Exception as e:
                err = str(e)
            finally:
                if hide_pet:
                    if pet_was_visible:
                        self.show()
                        self.raise_()
                    if chat_was_visible:
                        self.chat_dialog.show()
                        self.chat_dialog.raise_()
                self._vision_capturing = False
            callback(b64, meta, err)

        QTimer.singleShot(max(50, delay_ms) if hide_pet else 10, _do_grab)

    def capture_and_ask_vision(self, delay_ms: int = 120, force: bool = False):
        if not force and not self.cfg.get("vision_enabled", True):
            return
        self.idle_seconds = 0
        if self.state == "sleep":
            self.set_state("idle")
        if self.chat_dialog is None:
            self.chat_dialog = ChatDialog(self)
        if self.cfg.get("vision_popup_chat", False):
            self.chat_dialog.show()
            self.chat_dialog.raise_()

        user_title = self.get_active_personality().get("user_title") or "你"
        prompt = (self.cfg.get("vision_prompt_default") or "請看看螢幕畫面並簡短評論。").replace("{user_title}", user_title)
        fast_mode = not bool(self.cfg.get("vision_deep_think", False))
        self.chat_dialog.send_message(
            override_text=prompt,
            fast_mode_override=fast_mode,
            attach_screen=True,
            source_label="vision",
            delay_ms=delay_ms,
        )

    def quick_switch_vision_preset(self, preset: str):
        if preset not in VISION_PRESETS:
            return
        self.cfg["vision_preset"] = preset
        save_config(self.cfg)
        self._sync_tray_checks()
        label = VISION_PRESETS[preset][0]
        self.say(f"截圖檔位已切換：{label}", 3500)

    def toggle_vision_voice_trigger(self, checked: bool = None):
        if checked is None:
            checked = not self.cfg.get("vision_voice_trigger", True)
        self.cfg["vision_voice_trigger"] = checked
        save_config(self.cfg)
        self._sync_tray_checks()
        self.say("語音關鍵詞自動截圖：已開啟 👀" if checked else "語音關鍵詞自動截圖：已關閉", 3000)

    def _build_vision_submenu(self, parent_menu: QMenu) -> tuple[dict[str, QAction], QAction]:
        sub = parent_menu.addMenu("👀 視覺與截圖")
        sub.addAction("👀 立即睇下我個螢幕", lambda: self.capture_and_ask_vision(delay_ms=220, force=True))
        sub.addSeparator()

        grp = QActionGroup(sub)
        grp.setExclusive(True)
        cur_preset = self.cfg.get("vision_preset", "720p")
        preset_actions = {}
        for code, (label, _, _, _) in VISION_PRESETS.items():
            act = QAction(label, sub, checkable=True)
            act.setChecked(code == cur_preset)
            act.triggered.connect(lambda checked, p=code: self.quick_switch_vision_preset(p) if checked else None)
            grp.addAction(act)
            sub.addAction(act)
            preset_actions[code] = act

        sub.addSeparator()
        act_voice_vis = QAction("🗣️ 語音關鍵詞自動附圖", sub, checkable=True)
        act_voice_vis.setChecked(bool(self.cfg.get("vision_voice_trigger", True)))
        act_voice_vis.triggered.connect(self.toggle_vision_voice_trigger)
        sub.addAction(act_voice_vis)

        sub.addAction("⚙️ 視覺設定", lambda: self.open_settings(4))
        return preset_actions, act_voice_vis

    # ------------------------------------------
    # 性格管理與即時切換
    # ------------------------------------------
    def _ensure_valid_active_personality(self):
        if not self.personalities:
            self.personalities = copy.deepcopy(DEFAULT_PERSONALITIES)
        active_id = self.cfg.get("active_personality_id")
        if not any(p["id"] == active_id for p in self.personalities):
            self.cfg["active_personality_id"] = self.personalities[0]["id"]
            save_config(self.cfg)

    def get_active_personality(self) -> dict:
        active_id = self.cfg.get("active_personality_id")
        for p in self.personalities:
            if p["id"] == active_id:
                return p
        return self.personalities[0]

    def switch_personality(self, profile_id: str):
        if not any(p["id"] == profile_id for p in self.personalities):
            return
        self.cfg["active_personality_id"] = profile_id
        save_config(self.cfg)
        p = self.get_active_personality()
        self.tray.setToolTip(p.get("pet_name", "DeepSeek 大肥魚"))
        self._refresh_tray_persona_menu()
        if self.chat_dialog is not None:
            self.chat_dialog.refresh_personality_ui()
        self.say(f"已切換性格：{p['name']}", 4000)

    def _populate_persona_menu(self, sub_menu: QMenu):
        sub_menu.clear()
        grp = QActionGroup(sub_menu)
        grp.setExclusive(True)
        cur_id = self.cfg.get("active_personality_id")
        for p in self.personalities:
            act = QAction(p["name"], sub_menu, checkable=True)
            act.setChecked(p["id"] == cur_id)
            act.triggered.connect(lambda checked, pid=p["id"]: self.switch_personality(pid) if checked else None)
            grp.addAction(act)
            sub_menu.addAction(act)

    def _refresh_tray_persona_menu(self):
        if hasattr(self, "tray_persona_menu"):
            self._populate_persona_menu(self.tray_persona_menu)

    # ------------------------------------------
    # 麥克風收音、全局快捷鍵與免手撳喚醒
    # ------------------------------------------
    def _ensure_mic_open(self) -> bool:
        if not HAS_MULTIMEDIA:
            self.say("PySide6 缺少 QtMultimedia，無法啟用麥克風。", 5000)
            return False
        if self.audio_source is not None:
            return True

        dev = QMediaDevices.defaultAudioInput()
        if dev.isNull():
            self.say("搵唔到麥克風裝置！請檢查 Windows 錄音設定。", 5000)
            return False

        fmt = QAudioFormat()
        fmt.setSampleRate(16000)
        fmt.setChannelCount(1)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        if not dev.isFormatSupported(fmt):
            fmt = dev.preferredFormat()

        self._mic_fmt = fmt
        self._mic_rem = bytearray()
        self._ds_rem = None
        self._pre_roll = bytearray()
        self.audio_source = QAudioSource(dev, fmt, self)
        self.audio_source.setBufferSize(32768)
        self.audio_io = self.audio_source.start()
        if self.audio_io is None:
            self.audio_source = None
            self.say("無法開啟麥克風（可能被其他程式獨佔）。", 5000)
            return False
        self.audio_io.readyRead.connect(self._on_mic_ready_read)
        return True

    def _close_mic(self):
        if self.audio_io is not None:
            try:
                self.audio_io.readyRead.disconnect(self._on_mic_ready_read)
            except Exception:
                pass
            self.audio_io = None
        if self.audio_source is not None:
            self.audio_source.stop()
            self.audio_source.deleteLater()
            self.audio_source = None
        self._mic_rem = bytearray()
        self._ds_rem = None
        self._pre_roll = bytearray()

    def _sync_mic_lifecycle(self):
        mode = self.cfg.get("stt_mode", "off")
        need_always_on = mode in ("ptt", "handsfree", "both")
        if need_always_on:
            self._ensure_mic_open()
        elif not self.is_ptt_recording:
            self._close_mic()

    def _convert_mic_to_16k_int16(self, raw: bytes) -> bytes:
        fmt = getattr(self, "_mic_fmt", None)
        if fmt is None:
            return raw
        sr = fmt.sampleRate()
        ch = max(1, fmt.channelCount())
        sf = fmt.sampleFormat()

        if sf == QAudioFormat.SampleFormat.Int16:
            bps = 2
        elif sf in (QAudioFormat.SampleFormat.Int32, QAudioFormat.SampleFormat.Float):
            bps = 4
        elif sf == QAudioFormat.SampleFormat.UInt8:
            bps = 1
        else:
            return raw

        frame_bytes = bps * ch
        buf = bytes(getattr(self, "_mic_rem", b"")) + raw
        valid = (len(buf) // frame_bytes) * frame_bytes
        self._mic_rem = bytearray(buf[valid:])
        if valid == 0:
            return b""
        chunk = buf[:valid]

        if sr == 16000 and ch == 1 and sf == QAudioFormat.SampleFormat.Int16:
            return chunk

        try:
            import numpy as np
        except ImportError:
            return chunk

        if sf == QAudioFormat.SampleFormat.Int16:
            arr = np.frombuffer(chunk, dtype=np.int16).astype(np.float32) / 32768.0
        elif sf == QAudioFormat.SampleFormat.Int32:
            arr = np.frombuffer(chunk, dtype=np.int32).astype(np.float32) / 2147483648.0
        elif sf == QAudioFormat.SampleFormat.Float:
            arr = np.frombuffer(chunk, dtype=np.float32)
        else:
            arr = (np.frombuffer(chunk, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0

        if ch > 1:
            arr = arr.reshape(-1, ch).mean(axis=1)

        if sr in (48000, 32000):
            factor = sr // 16000
            prev = getattr(self, "_ds_rem", None)
            if prev is not None and prev.size:
                arr = np.concatenate((prev, arr))
            n_keep = (arr.size // factor) * factor
            self._ds_rem = arr[n_keep:].copy() if n_keep < arr.size else None
            if n_keep == 0:
                return b""
            arr = arr[:n_keep].reshape(-1, factor).mean(axis=1)
        elif sr != 16000 and arr.size > 1:
            new_len = max(1, int(round(arr.size * 16000.0 / sr)))
            x_old = np.linspace(0.0, 1.0, arr.size, endpoint=False)
            x_new = np.linspace(0.0, 1.0, new_len, endpoint=False)
            arr = np.interp(x_new, x_old, arr).astype(np.float32)

        return (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()

    def _on_mic_ready_read(self):
        if self.audio_io is None:
            return
        raw = bytes(self.audio_io.readAll())
        if not raw:
            return
        pcm16 = self._convert_mic_to_16k_int16(raw)
        if not pcm16:
            return
        if self.is_ptt_recording:
            if len(self.ptt_buffer) < 16000 * 2 * 25:
                self.ptt_buffer.extend(pcm16)
        else:
            pre = getattr(self, "_pre_roll", None)
            if pre is not None:
                pre.extend(pcm16)
                if len(pre) > 12800:
                    del pre[:-12800]
            if self.cfg.get("stt_mode", "off") in ("handsfree", "both"):
                self.stt.feed_vad_pcm(pcm16)

    def _poll_global_hotkey(self):
        if sys.platform != "win32":
            return

        # 1. 語音按住講（Push-to-Talk）
        mode = self.cfg.get("stt_mode", "off")
        if mode in ("ptt", "both"):
            vk = HOTKEY_VK_MAP.get(self.cfg.get("stt_hotkey", "F8"), 0)
            if vk > 0:
                is_down = bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)
                if is_down and not self._hotkey_was_down:
                    self._hotkey_was_down = True
                    self.start_ptt_recording()
                elif not is_down and self._hotkey_was_down:
                    self._hotkey_was_down = False
                    self.stop_ptt_recording()
        elif self._hotkey_was_down:
            self._hotkey_was_down = False
            self.stop_ptt_recording()

        # 2. 視覺截圖單次觸發（預設 F9）
        if self.cfg.get("vision_enabled", True):
            vvk = HOTKEY_VK_MAP.get(self.cfg.get("vision_hotkey", "F9"), 0)
            if vvk > 0:
                v_down = bool(ctypes.windll.user32.GetAsyncKeyState(vvk) & 0x8000)
                if v_down and not self._vision_hotkey_was_down:
                    self._vision_hotkey_was_down = True
                    self.capture_and_ask_vision(delay_ms=100, force=False)
                elif not v_down and self._vision_hotkey_was_down:
                    self._vision_hotkey_was_down = False
        else:
            self._vision_hotkey_was_down = False

    def start_ptt_recording(self):
        self._ptt_seq = getattr(self, "_ptt_seq", 0) + 1
        if self.is_ptt_recording:
            return
        self.stop_speaking()
        self.idle_seconds = 0
        if self.state == "sleep":
            self.set_state("idle")
        if not self._ensure_mic_open():
            return
        self.ptt_buffer = bytearray(getattr(self, "_pre_roll", b""))
        if hasattr(self, "_pre_roll"):
            self._pre_roll.clear()
        self.is_ptt_recording = True
        self.say("👂 聆聽中…（講完放手發送）", duration_ms=0)
        self.update()

    def stop_ptt_recording(self):
        if not self.is_ptt_recording:
            return
        seq = getattr(self, "_ptt_seq", 0)
        QTimer.singleShot(280, lambda s=seq: self._finish_ptt_recording(s))

    def _finish_ptt_recording(self, seq: int):
        if not self.is_ptt_recording or seq != getattr(self, "_ptt_seq", 0):
            return
        self.is_ptt_recording = False
        pcm = bytes(self.ptt_buffer)
        self.ptt_buffer.clear()
        self._sync_mic_lifecycle()
        self.update()

        if len(pcm) >= 2400:
            self.say("🎤 識別中…", duration_ms=2500)
            self.stt.submit_ptt_pcm(pcm)
        else:
            self.bubble.hide()

    # ------------------------------------------
    # 🍿 系統內錄陪睇模式（低頻睇畫面＋聽電腦聲＋自主沉默）
    # ------------------------------------------
    def _init_companion_mode(self):
        self.loopback_worker = None
        self._companion_busy = False
        self._companion_last_thumb = None
        self._companion_last_trigger = 0.0
        self._is_tts_speaking = False
        self.companion_timer = QTimer(self)
        self.companion_timer.setSingleShot(True)
        self.companion_timer.timeout.connect(lambda: self._trigger_companion_check(force=False))
        self.stt.companion_ready_signal.connect(self._on_companion_audio_ready)
        if self.cfg.get("companion_enabled", False):
            self.start_companion_mode(silent=True)

    def start_companion_mode(self, silent: bool = False):
        self.cfg["companion_enabled"] = True
        save_config(self.cfg)
        if self.loopback_worker is None or not self.loopback_worker.isRunning():
            self.loopback_worker = SystemAudioLoopbackWorker(max_seconds=12)
            self.loopback_worker.loud_event_signal.connect(self._on_companion_loud_event)
            self.loopback_worker.status_signal.connect(lambda s: self.say(s, 4500))
            self.loopback_worker.set_muted(self._is_tts_speaking)
            self.loopback_worker.start()
        self._companion_last_thumb = None
        self._companion_busy = False
        self.companion_timer.start(12000)
        self._sync_tray_checks()
        if not silent:
            self.say("🍿 陪睇模式已開啟！戴耳機我都會同步聽住電腦聲同睇畫面～", 4500)

    def stop_companion_mode(self, save_state: bool = True, silent: bool = False):
        if save_state:
            self.cfg["companion_enabled"] = False
            save_config(self.cfg)
        if hasattr(self, "companion_timer"):
            self.companion_timer.stop()
        if getattr(self, "loopback_worker", None) is not None:
            self.loopback_worker.stop_capture()
            self.loopback_worker.wait(1000)
            self.loopback_worker = None
        self._companion_busy = False
        self._sync_tray_checks()
        if not silent:
            self.say("🍿 陪睇模式已關閉。", 3000)

    def toggle_companion_mode(self, checked: bool = None):
        if checked is None:
            checked = not self.cfg.get("companion_enabled", False)
        if checked:
            self.start_companion_mode()
        else:
            self.stop_companion_mode(save_state=True)

    def set_companion_freq(self, min_sec: int, max_sec: int, label: str):
        self.cfg["companion_min_sec"] = min_sec
        self.cfg["companion_max_sec"] = max_sec
        save_config(self.cfg)
        if self.cfg.get("companion_enabled", False):
            self._schedule_next_companion_tick()
        self._sync_tray_checks()
        self.say(f"陪睇反應頻率：{label}", 3000)

    def toggle_companion_loud(self, checked: bool = None):
        if checked is None:
            checked = not self.cfg.get("companion_loud_trigger", True)
        self.cfg["companion_loud_trigger"] = checked
        save_config(self.cfg)
        self._sync_tray_checks()
        self.say("突然巨響主動反應：已開啟 💥" if checked else "突然巨響主動反應：已關閉", 3000)

    def _schedule_next_companion_tick(self):
        if not self.cfg.get("companion_enabled", False):
            return
        lo = max(15, int(self.cfg.get("companion_min_sec", 45)))
        hi = max(lo + 5, int(self.cfg.get("companion_max_sec", 95)))
        self.companion_timer.start(random.randint(lo, hi) * 1000)

    def _on_companion_loud_event(self, note: str):
        if not self.cfg.get("companion_enabled", False):
            return
        if not self.cfg.get("companion_loud_trigger", True):
            return
        if time.time() - self._companion_last_trigger < 20.0:
            return
        self._trigger_companion_check(force=False, loud_note=note)

    def _compute_thumb_diff(self, b64: str) -> float:
        try:
            raw = base64.b64decode(b64)
            im = Image.open(io.BytesIO(raw)).convert("L").resize((32, 18), Image.Resampling.BILINEAR)
            pixels = list(im.getdata())
            prev = self._companion_last_thumb
            self._companion_last_thumb = pixels
            if prev is None or len(prev) != len(pixels):
                return 99.0
            return sum(abs(a - b) for a, b in zip(pixels, prev)) / len(pixels)
        except Exception:
            return 99.0

    def _trigger_companion_check(self, force: bool = False, loud_note: str = ""):
        if not force and not self.cfg.get("companion_enabled", False):
            return
        busy_chat = self.chat_dialog is not None and not self.chat_dialog.send_btn.isEnabled()
        if (
            self._companion_busy
            or self._vision_capturing
            or self.is_ptt_recording
            or self._is_tts_speaking
            or busy_chat
            or (not force and self.state in ("drag", "think", "sleep"))
        ):
            self._schedule_next_companion_tick()
            return

        self._companion_busy = True
        self._companion_last_trigger = time.time()
        if force:
            self.say("🍿 聽緊兼睇緊你個畫面…", 2500)

        try:
            b64, w, h, kb = capture_screen_jpeg_b64(
                preset="720p",
                screen_mode=self.cfg.get("vision_screen_mode", "cursor"),
            )
            meta = f"{w}×{h}, {kb:.0f}KB"
        except Exception:
            self._companion_busy = False
            self._schedule_next_companion_tick()
            return

        diff = self._compute_thumb_diff(b64)
        pcm = self.loopback_worker.snapshot_pcm(clear=True) if self.loopback_worker is not None else b""

        if not force and diff < 2.2 and len(pcm) < 6400 and not loud_note:
            self._companion_busy = False
            self._schedule_next_companion_tick()
            return

        self.stt.submit_companion_audio(pcm, b64, meta, loud_note, force)

    def _on_companion_audio_ready(self, audio_text: str, event_tags: str, b64: str, meta: str, loud_note: str, force: bool):
        if not force and not self.cfg.get("companion_enabled", False):
            self._companion_busy = False
            return

        profile = self.get_active_personality()
        user_title = profile.get("user_title") or "主人"
        sys_prompt = build_system_prompt(profile)

        audio_parts = []
        if audio_text:
            audio_parts.append(f"電腦剛才播放的語音／對白：「{audio_text}」")
        if event_tags:
            audio_parts.append(f"偵測到聲音特徵：{event_tags}")
        if loud_note:
            audio_parts.append(loud_note)
        audio_block = "\n".join(audio_parts) if audio_parts else "（剛才沒有明顯的電腦語音或特別聲響）"

        skip_rule = (
            "請務必給出一句自然有趣的簡短反應。"
            if force
            else "如果畫面跟聲音都很平淡、只是普通靜態視窗或沒有值得插嘴的地方，請只回覆 [SKIP] 不要硬擠廢話。"
        )
        user_prompt = (
            f"【陪睇模式】你正在陪{user_title}一起看電腦螢幕並同步聽電腦聲音（影片、遊戲或音樂）。\n"
            f"{audio_block}\n"
            f"請結合螢幕畫面與剛才的聲音，用符合你性格的語氣給一句簡短反應或吐槽（不超過 30 字，請無視角落的桌面寵物自己）。\n"
            f"{skip_rule}"
        )

        messages = [
            {"role": "system", "content": sys_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            },
        ]

        worker = LLMWorker(
            self.cfg,
            messages,
            fast_mode=True,
            stream=False,
            temp_override=float(profile.get("temperature_chat", 0.85)),
            has_image=True,
        )
        worker.finished_signal.connect(self._on_companion_reply)
        worker.finished.connect(lambda: self.cleanup_worker(worker))
        self.register_worker(worker)
        worker.start()

    def _on_companion_reply(self, answer: str, _reasoning: str, error: str):
        self._companion_busy = False
        self._schedule_next_companion_tick()
        if error or not answer:
            return
        cleaned = answer.strip()
        if "[SKIP]" in cleaned.upper() or cleaned.upper() == "SKIP":
            return
        self.say(cleaned, 6500)
        if self.cfg.get("tts_bubble_speak", True):
            self.speak(cleaned)

    def _build_companion_submenu(self, parent_menu: QMenu) -> tuple[QAction, dict[tuple[int, int], QAction], QAction]:
        sub = parent_menu.addMenu("🍿 陪睇模式（睇畫面＋聽電腦聲）")

        act_toggle = QAction("🍿 啟用陪睇模式（系統內錄）", sub, checkable=True)
        act_toggle.setChecked(bool(self.cfg.get("companion_enabled", False)))
        act_toggle.triggered.connect(self.toggle_companion_mode)
        sub.addAction(act_toggle)

        sub.addAction("🎬 立即聽＋睇一次反應（測試）", lambda: self._trigger_companion_check(force=True))
        sub.addSeparator()

        grp = QActionGroup(sub)
        grp.setExclusive(True)
        cur_pair = (int(self.cfg.get("companion_min_sec", 45)), int(self.cfg.get("companion_max_sec", 95)))
        freq_actions = {}
        for lo, hi, label in [
            (20, 45, "⚡ 頻繁（20–45 秒）"),
            (45, 95, "🎯 適中（45–95 秒，預設）"),
            (90, 180, "🍵 佛系（90–180 秒）"),
        ]:
            act = QAction(label, sub, checkable=True)
            act.setChecked((lo, hi) == cur_pair)
            act.triggered.connect(
                lambda checked, a=lo, b=hi, lb=label: self.set_companion_freq(a, b, lb) if checked else None
            )
            grp.addAction(act)
            sub.addAction(act)
            freq_actions[(lo, hi)] = act

        sub.addSeparator()
        act_loud = QAction("💥 突然巨響時主動俾反應", sub, checkable=True)
        act_loud.setChecked(bool(self.cfg.get("companion_loud_trigger", True)))
        act_loud.triggered.connect(self.toggle_companion_loud)
        sub.addAction(act_loud)
        return act_toggle, freq_actions, act_loud

    def _on_unmute_after_tts(self):
        self._is_tts_speaking = False
        self.stt.set_muted_for_tts(False)
        if getattr(self, "loopback_worker", None) is not None:
            self.loopback_worker.set_muted(False)

    def _on_tts_speaking_changed(self, is_speaking: bool):
        if is_speaking:
            self._is_tts_speaking = True
            self._unmute_vad_timer.stop()
            self.stt.set_muted_for_tts(True)
            if getattr(self, "loopback_worker", None) is not None:
                self.loopback_worker.set_muted(True)
        else:
            self._unmute_vad_timer.start(950)

    def _should_attach_screen_for_voice(self, text: str) -> bool:
        if not self.cfg.get("vision_enabled", True):
            return False
        if not self.cfg.get("vision_voice_trigger", True):
            return False
        return has_vision_keyword(text, self.cfg.get("vision_keywords", ""))

    def _on_stt_recognized(self, text: str, source: str):
        text = text.strip()
        if not text:
            return

        if source == "ptt":
            self.say(f"🎤 聽到：{text}", 3000)
            self._dispatch_voice_query(text, attach_screen=self._should_attach_screen_for_voice(text))
            return

        now = time.time()
        matched, remainder = match_wake_word(text, self.cfg.get("stt_wake_words", ""))
        if matched:
            self.idle_seconds = 0
            if self.state == "sleep":
                self.set_state("idle")
            if len(normalize_for_wake(remainder)) >= 2:
                self._awake_until = 0.0
                self._dispatch_voice_query(remainder, attach_screen=self._should_attach_screen_for_voice(remainder))
            else:
                p = self.get_active_personality()
                self._awake_until = now + 10.0
                self.say(p.get("wake_bubble") or "喺度！有咩吩咐？👂", 6000)
                self.speak(p.get("wake_reply") or "我在！有什麼吩咐？")
        elif now <= self._awake_until:
            self._awake_until = 0.0
            self._dispatch_voice_query(text, attach_screen=self._should_attach_screen_for_voice(text))

    def _dispatch_voice_query(self, text: str, attach_screen: bool = False):
        self.idle_seconds = 0
        if self.state == "sleep":
            self.set_state("idle")
        if self.chat_dialog is None:
            self.chat_dialog = ChatDialog(self)
        if self.cfg.get("stt_popup_chat", False):
            self.chat_dialog.show()
            self.chat_dialog.raise_()
        fast_mode = not bool(self.cfg.get("stt_deep_think", False))
        self.chat_dialog.send_message(
            override_text=text,
            fast_mode_override=fast_mode,
            attach_screen=attach_screen,
            source_label="voice",
            delay_ms=100,
        )

    def quick_switch_stt_mode(self, mode: str):
        self.cfg["stt_mode"] = mode
        save_config(self.cfg)
        self._sync_mic_lifecycle()
        self._sync_tray_checks()
        label = dict(STT_MODES).get(mode, mode)
        if mode in ("handsfree", "both"):
            wakes = self.cfg.get("stt_wake_words", "大肥魚")
            self.say(f"語音輸入：{label}\n喚醒詞：{wakes}", 5000)
        elif mode == "ptt":
            hk = self.cfg.get("stt_hotkey", "F8")
            self.say(f"語音輸入：{label}（按住 {hk} 講話）", 4500)
        else:
            self.say(f"語音輸入：{label}", 3500)

    # ------------------------------------------
    # TTS 播放控制
    # ------------------------------------------
    def _play_audio_file(self, filepath: str):
        if not self.media_player:
            self.tts.notify_playback_done()
            return
        self._cleanup_audio_file()
        self._current_audio_file = filepath
        self.media_player.setSource(QUrl.fromLocalFile(filepath))
        self.media_player.play()

    def _on_media_status(self, status):
        if HAS_MULTIMEDIA and status in (QMediaPlayer.EndOfMedia, QMediaPlayer.InvalidMedia):
            self._cleanup_audio_file()
            self.tts.notify_playback_done()

    def _on_media_error(self, *_):
        self._cleanup_audio_file()
        self.tts.notify_playback_done()

    def _cleanup_audio_file(self):
        if self.media_player:
            self.media_player.setSource(QUrl())
        if self._current_audio_file:
            try:
                os.remove(self._current_audio_file)
            except OSError:
                pass
            self._current_audio_file = None

    def speak(self, text: str):
        self.tts.enqueue(text)

    def stop_speaking(self):
        if self.media_player:
            self.media_player.stop()
        self._cleanup_audio_file()
        self.tts.stop_and_clear()

    def quick_switch_tts_mode(self, mode: str):
        self.stop_speaking()
        self.cfg["tts_mode"] = mode
        if mode != "off":
            self.cfg["tts_enabled"] = True
            presets = TTS_VOICE_PRESETS.get(mode, [])
            valid_codes = [c for c, _ in presets]
            if presets and self.cfg.get("tts_voice") not in valid_codes:
                self.cfg["tts_voice"] = presets[0][0]
        save_config(self.cfg)
        self._sync_tray_checks()
        label = dict(TTS_MODES).get(mode, mode)
        self.say(f"語音輸出已切換：{label}", 4000)

    def toggle_tts_enabled(self, checked: bool = None):
        if checked is None:
            checked = not self.cfg.get("tts_enabled", True)
        self.cfg["tts_enabled"] = checked
        save_config(self.cfg)
        if not checked:
            self.stop_speaking()
            self.say("語音輸出已靜音 🔇", 3000)
        else:
            self.say("語音輸出已開啟 🔊", 3000)
        self._sync_tray_checks()

    def _sync_tray_checks(self):
        if hasattr(self, "act_tts_enable"):
            self.act_tts_enable.setChecked(bool(self.cfg.get("tts_enabled", True)))
        if hasattr(self, "tray_tts_actions"):
            cur = self.cfg.get("tts_mode", "off")
            for code, act in self.tray_tts_actions.items():
                act.setChecked(code == cur)
        if hasattr(self, "tray_stt_actions"):
            cur_stt = self.cfg.get("stt_mode", "off")
            for code, act in self.tray_stt_actions.items():
                act.setChecked(code == cur_stt)
        if hasattr(self, "tray_vision_preset_actions"):
            cur_vp = self.cfg.get("vision_preset", "720p")
            for code, act in self.tray_vision_preset_actions.items():
                act.setChecked(code == cur_vp)
        if hasattr(self, "act_vision_voice"):
            self.act_vision_voice.setChecked(bool(self.cfg.get("vision_voice_trigger", True)))
        if hasattr(self, "act_companion_toggle"):
            self.act_companion_toggle.setChecked(bool(self.cfg.get("companion_enabled", False)))
        if hasattr(self, "tray_companion_freq_actions"):
            cur_pair = (int(self.cfg.get("companion_min_sec", 45)), int(self.cfg.get("companion_max_sec", 95)))
            for pair, act in self.tray_companion_freq_actions.items():
                act.setChecked(pair == cur_pair)
        if hasattr(self, "act_companion_loud"):
            self.act_companion_loud.setChecked(bool(self.cfg.get("companion_loud_trigger", True)))
        self._refresh_tray_persona_menu()

    # ------------------------------------------
    # 畫面、動畫、托盤與選單
    # ------------------------------------------
    def _get_current_frames(self) -> list[tuple[QPixmap, int]]:
        frames = self.sprites.get(self.state)
        if not frames:
            frames = self.sprites["walk"] if self.state == "walk" else self.sprites["idle"]
        return frames

    def _resize_canvas(self):
        all_pms = [pm for frames in self.sprites.values() for pm, _ in frames]
        max_w = max(pm.width() for pm in all_pms)
        max_h = max(pm.height() for pm in all_pms)
        self.resize(max_w + 56, max_h + 64)

    def register_worker(self, worker: QThread):
        self._workers.append(worker)

    def cleanup_worker(self, worker: QThread):
        if worker in self._workers:
            self._workers.remove(worker)
        worker.deleteLater()

    def apply_new_config(self, new_cfg: dict, new_personalities: list[dict] = None):
        height_changed = new_cfg.get("pet_height") != self.cfg.get("pet_height")
        self.cfg = new_cfg
        if new_personalities is not None:
            self.personalities = new_personalities
            self._ensure_valid_active_personality()
        if height_changed:
            self.sprites = load_pet_sprites(int(self.cfg.get("pet_height", 190)))
            self._resize_canvas()
            self.snap_to_floor()
        self.restart_chatter_timer()
        self._sync_mic_lifecycle()
        self._sync_tray_checks()
        self.tray.setToolTip(self.get_active_personality().get("pet_name", "DeepSeek 大肥魚"))
        if self.chat_dialog is not None:
            self.chat_dialog.refresh_personality_ui()
        self.say("設定與性格已更新！✨", 3500)

    def restart_chatter_timer(self):
        mins = int(self.cfg.get("auto_chatter_minutes", 8))
        if mins > 0:
            self.chatter_timer.start(mins * 60 * 1000)
        else:
            self.chatter_timer.stop()

    def quick_switch_voice_preset(self, mode: str, voice: str, label: str):
        self.stop_speaking()
        self.cfg["tts_mode"] = mode
        self.cfg["tts_voice"] = voice
        self.cfg["tts_enabled"] = True
        save_config(self.cfg)
        self._sync_tray_checks()
        self.say(f"已切換語音：{label}", 3500)

    def _build_tts_submenu(self, parent_menu: QMenu) -> dict[str, QAction]:
        sub = parent_menu.addMenu("🔊 切換語音輸出 (TTS)")
        grp = QActionGroup(sub)
        grp.setExclusive(True)
        actions = {}
        cur_mode = self.cfg.get("tts_mode", "off")
        for code, label in TTS_MODES:
            act = QAction(label, sub, checkable=True)
            act.setChecked(code == cur_mode)
            act.triggered.connect(lambda checked, m=code: self.quick_switch_tts_mode(m) if checked else None)
            grp.addAction(act)
            sub.addAction(act)
            actions[code] = act

        sub.addSeparator()
        quick_voices = [
            ("🎙️ CPU 國語（feibi）", "genie_local", "feibi"),
            ("🎙️ CPU 日文（mika）", "genie_local", "mika"),
            ("🇭🇰 廣東話（Edge 曉佳）", "edge_tts", "zh-HK-HiuGaaiNeural"),
            ("🇭🇰 廣東話（Edge 曉曼）", "edge_tts", "zh-HK-HiuMaanNeural"),
            ("🇯🇵 日文（Edge 七海）", "edge_tts", "ja-JP-NanamiNeural"),
            ("🇺🇸 英文（Edge Ava）", "edge_tts", "en-US-AvaNeural"),
            ("🇬🇧 英文（Edge Sonia）", "edge_tts", "en-GB-SoniaNeural"),
        ]
        for vlabel, vmode, vcode in quick_voices:
            sub.addAction(
                vlabel,
                lambda _=False, m=vmode, v=vcode, lb=vlabel: self.quick_switch_voice_preset(m, v, lb),
            )
        return actions

    def _build_stt_submenu(self, parent_menu: QMenu) -> dict[str, QAction]:
        sub = parent_menu.addMenu("🎤 切換語音輸入 (STT)")
        grp = QActionGroup(sub)
        grp.setExclusive(True)
        actions = {}
        cur_mode = self.cfg.get("stt_mode", "off")
        for code, label in STT_MODES:
            act = QAction(label, sub, checkable=True)
            act.setChecked(code == cur_mode)
            act.triggered.connect(lambda checked, m=code: self.quick_switch_stt_mode(m) if checked else None)
            grp.addAction(act)
            sub.addAction(act)
            actions[code] = act
        return actions

    def setup_tray(self):
        self.tray = QSystemTrayIcon(QIcon(self.sprites["idle"][0][0]), self)
        self.tray.setToolTip(self.get_active_personality().get("pet_name", "DeepSeek 大肥魚"))
        menu = QMenu()

        act_show = QAction("顯示 / 叫出大肥魚", self)
        act_show.triggered.connect(self.toggle_visibility)
        menu.addAction(act_show)

        self.act_ghost = QAction("滑鼠穿透（打機防誤觸）", self, checkable=True)
        self.act_ghost.triggered.connect(self.toggle_click_through)
        menu.addAction(self.act_ghost)

        menu.addSeparator()
        self.tray_persona_menu = menu.addMenu("🎭 切換性格")
        self._populate_persona_menu(self.tray_persona_menu)
        self.tray_vision_preset_actions, self.act_vision_voice = self._build_vision_submenu(menu)
        self.act_companion_toggle, self.tray_companion_freq_actions, self.act_companion_loud = self._build_companion_submenu(menu)

        self.act_tts_enable = QAction("🔊 語音發聲（開/關）", self, checkable=True)
        self.act_tts_enable.setChecked(bool(self.cfg.get("tts_enabled", True)))
        self.act_tts_enable.triggered.connect(self.toggle_tts_enabled)
        menu.addAction(self.act_tts_enable)

        self.tray_tts_actions = self._build_tts_submenu(menu)
        self.tray_stt_actions = self._build_stt_submenu(menu)

        act_stop_tts = QAction("⏹️ 立即收聲（停止播放）", self)
        act_stop_tts.triggered.connect(self.stop_speaking)
        menu.addAction(act_stop_tts)

        menu.addSeparator()
        act_chat = QAction("💬 打開對話視窗", self)
        act_chat.triggered.connect(self.open_chat)
        menu.addAction(act_chat)

        act_feed = QAction("🍚 餵食白飯", self)
        act_feed.triggered.connect(self.feed_rice)
        menu.addAction(act_feed)

        act_cfg = QAction("⚙️ API、性格、語音與視覺設定", self)
        act_cfg.triggered.connect(lambda: self.open_settings(0))
        menu.addAction(act_cfg)

        menu.addSeparator()
        act_quit = QAction("❌ 退出", self)
        act_quit.triggered.connect(self.quit_app)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda r: self.toggle_visibility() if r == QSystemTrayIcon.DoubleClick else None)
        self.tray.show()

    def quit_app(self):
        self.stop_companion_mode(save_state=False, silent=True)
        self._close_mic()
        self.stop_speaking()
        self.tts.shutdown()
        self.stt.shutdown()
        self.tts.wait(1200)
        self.stt.wait(1200)
        QApplication.quit()

    def toggle_visibility(self):
        if self.isVisible():
            self.hide()
            self.bubble.hide()
        else:
            self.show()
            self.raise_()

    def toggle_click_through(self, checked: bool = None):
        if checked is None:
            checked = not self.click_through
        self.click_through = checked
        self.act_ghost.setChecked(checked)
        self.setWindowFlag(Qt.WindowTransparentForInput, checked)
        self.show()
        if checked:
            self.say("已開打機穿透模式！要點返我可以喺右下角系統托盤解除～", 4500)
        else:
            self.say("我返嚟啦！可以摸我啦～", 3000)

    def set_state(self, new_state: str):
        if new_state != self.state:
            self.state = new_state
            self.frame_index = 0
            self.frame_elapsed_ms = 0
        if new_state != "sleep":
            self.idle_seconds = 0
        self.update()

    def say(self, text: str, duration_ms: int = 6000):
        self.bubble.show_message(text, duration_ms)
        self.update_bubble_pos()

    def update_bubble_pos(self):
        if not self.bubble.isVisible():
            return
        geo = QApplication.primaryScreen().availableGeometry()
        bx = self.x() + (self.width() - self.bubble.width()) // 2
        bx = max(geo.left() + 10, min(bx, geo.right() - self.bubble.width() - 10))
        by = self.y() - self.bubble.height() + 12
        if by < geo.top() + 10:
            by = self.y() + self.height() - 10
        self.bubble.move(bx, by)

    def snap_to_floor(self):
        geo = QApplication.primaryScreen().availableGeometry()
        floor_y = geo.bottom() - self.height() + 18
        if self.y() > floor_y:
            self.move(self.x(), floor_y)

    def on_behavior_tick(self):
        if self.state in ("drag", "think", "eat") or self.is_ptt_recording:
            return
        self.idle_seconds += 1

        sleep_sec = int(self.cfg.get("sleep_after_minutes", 15)) * 60
        if sleep_sec > 0 and self.idle_seconds >= sleep_sec and self.state != "sleep":
            self.set_state("sleep")
            self.say("主人唔理我…我先原地待機瞓陣覺…Zzz", 5000)
            return

        if self.state == "sleep":
            return

        r = random.random()
        if self.state == "idle" and r < 0.16:
            self.facing_right = random.choice([True, False])
            self.set_state("walk")
        elif self.state == "walk" and r < 0.22:
            self.set_state("idle")

    def on_anim_tick(self):
        self.tick_count += 1
        geo = QApplication.primaryScreen().availableGeometry()
        floor_y = geo.bottom() - self.height() + 18

        frames = self._get_current_frames()
        if len(frames) > 1:
            self.frame_elapsed_ms += 33
            cur_idx = self.frame_index % len(frames)
            cur_dur = frames[cur_idx][1]
            if self.frame_elapsed_ms >= cur_dur:
                self.frame_elapsed_ms = 0
                self.frame_index = (cur_idx + 1) % len(frames)

        if self.is_falling and self.state != "drag":
            self.vy += 1.8
            ny = int(self.y() + self.vy)
            if ny >= floor_y:
                ny = floor_y
                self.vy = 0.0
                self.is_falling = False
            self.move(self.x(), ny)

        if self.state == "walk" and not self.is_falling and not self.is_ptt_recording:
            step = int(self.walk_speed) if self.facing_right else -int(self.walk_speed)
            nx = self.x() + step
            if nx < geo.left() + 8:
                nx = geo.left() + 8
                self.facing_right = True
            elif nx > geo.right() - self.width() - 8:
                nx = geo.right() - self.width() - 8
                self.facing_right = False
            self.move(nx, self.y())

        if self.state != "drag":
            self.drag_tilt *= 0.82

        self.update_bubble_pos()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        frames = self._get_current_frames()
        is_animated = len(frames) > 1
        pm = frames[self.frame_index % len(frames)][0]

        if self.state == "walk" and self.facing_right:
            pm = pm.transformed(QTransform().scale(-1, 1))

        t = self.tick_count * 0.14
        bounce_y = 0.0
        tilt = self.drag_tilt
        scale_x, scale_y = 1.0, 1.0

        if not is_animated:
            if self.state == "idle":
                scale_y = 1.0 + 0.018 * math.sin(t * 0.7)
                scale_x = 1.0 - 0.012 * math.sin(t * 0.7)
            elif self.state == "walk":
                bounce_y = -abs(math.sin(t * 1.8)) * 7.0
                tilt = math.sin(t * 1.8) * 3.5
            elif self.state == "drag":
                tilt = max(-22.0, min(22.0, self.drag_tilt + math.sin(t * 3.5) * 4.0))
            elif self.state == "eat":
                bounce_y = -abs(math.sin(t * 2.8)) * 6.0
                scale_y = 1.0 + 0.04 * math.sin(t * 2.8)
            elif self.state == "sleep":
                scale_y = 0.94 + 0.02 * math.sin(t * 0.4)
                scale_x = 1.04

        painter.save()
        cx = self.width() / 2
        cy = self.height() / 2 + 8
        painter.translate(cx, cy + bounce_y)
        painter.rotate(tilt)
        painter.scale(scale_x, scale_y)
        painter.drawPixmap(-pm.width() // 2, -pm.height() // 2, pm)
        painter.restore()

        badge = ""
        if self.is_ptt_recording:
            badge = "🎤"
        elif time.time() <= self._awake_until:
            badge = "👂"
        elif self.state == "eat" and not is_animated:
            badge = "🍚"
        elif self.state == "think" and not is_animated:
            badge = "💭" if (self.tick_count // 12) % 2 == 0 else "💨"
        elif self.state == "sleep" and not is_animated:
            badge = "Zzz" if (self.tick_count // 18) % 2 == 0 else "zZz"

        if badge:
            painter.setFont(QFont("Segoe UI Emoji", 18, QFont.Bold))
            painter.setPen(QColor("#60A5FA"))
            float_y = int(26 + math.sin(t * 1.5) * 4)
            painter.drawText(self.width() - 56, float_y, badge)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.idle_seconds = 0
            self.set_state("drag")
            self.is_falling = False
            gpos = event.globalPosition().toPoint()
            self.drag_offset = gpos - self.frameGeometry().topLeft()
            self.last_mouse_x = gpos.x()
        elif event.button() == Qt.RightButton:
            self.show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if self.state == "drag" and (event.buttons() & Qt.LeftButton):
            gpos = event.globalPosition().toPoint()
            dx = gpos.x() - self.last_mouse_x
            self.drag_tilt = max(-20.0, min(20.0, -dx * 1.3))
            self.last_mouse_x = gpos.x()
            self.move(gpos - self.drag_offset)
            self.update_bubble_pos()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.state == "drag":
            self.is_falling = True
            self.vy = 0.0
            QTimer.singleShot(500, lambda: self.set_state("idle") if self.state == "drag" else None)

    def show_context_menu(self, global_pos: QPoint):
        menu = QMenu(self)
        menu.addAction("💬 打開對話視窗", self.open_chat)
        menu.addAction("👀 睇下我個螢幕", lambda: self.capture_and_ask_vision(delay_ms=220, force=True))
        menu.addAction("🍚 餵一碗白飯", self.feed_rice)
        menu.addAction("💭 叫佢講句廢話", self.trigger_random_chatter)
        if self.state == "sleep":
            menu.addAction("☀️ 叫醒", lambda: (self.set_state("idle"), self.say("唔…我醒咗啦！", 3000)))
        else:
            menu.addAction("😴 叫佢去瞓覺", lambda: (self.set_state("sleep"), self.say("晚安…Zzz", 3500)))

        menu.addSeparator()
        sub_p = menu.addMenu("🎭 切換性格")
        self._populate_persona_menu(sub_p)
        menu.addAction("✏️ 自訂／編輯性格", lambda: self.open_settings(1))

        menu.addSeparator()
        self._build_companion_submenu(menu)
        self._build_vision_submenu(menu)
        act_voice = QAction("🔊 語音發聲（開/關）", menu, checkable=True)
        act_voice.setChecked(bool(self.cfg.get("tts_enabled", True)))
        act_voice.triggered.connect(self.toggle_tts_enabled)
        menu.addAction(act_voice)
        self._build_tts_submenu(menu)
        self._build_stt_submenu(menu)
        menu.addAction("⏹️ 立即收聲", self.stop_speaking)

        menu.addSeparator()
        menu.addAction("👻 開啟滑鼠穿透（打機防誤觸）", lambda: self.toggle_click_through(True))
        menu.addAction("⚙️ API、性格、語音與視覺設定", lambda: self.open_settings(0))
        menu.addAction("🙈 暫時收埋（可於托盤叫返）", self.toggle_visibility)
        menu.addSeparator()
        menu.addAction("❌ 退出", self.quit_app)
        menu.exec(global_pos)

    def open_chat(self):
        self.idle_seconds = 0
        if self.state == "sleep":
            self.set_state("idle")
        if self.chat_dialog is None:
            self.chat_dialog = ChatDialog(self)
        self.chat_dialog.show()
        self.chat_dialog.raise_()
        self.chat_dialog.activateWindow()

    def open_settings(self, initial_tab: int = 0):
        dlg = SettingsDialog(self, initial_tab=initial_tab)
        dlg.exec()

    def _on_bubble_llm_reply(self, ans: str, err: str, fallbacks: list[str], duration_ms: int):
        pool = fallbacks or ["今天也要加油喔！"]
        line = ans if (ans and not err) else random.choice(pool)
        self.say(line, duration_ms)
        if self.cfg.get("tts_bubble_speak", True):
            self.speak(line)

    def feed_rice(self):
        profile = self.get_active_personality()
        user_title = profile.get("user_title") or "你"
        feed_prompt = (profile.get("feed_prompt") or PROFILE_TEMPLATE["feed_prompt"]).replace("{user_title}", user_title)

        self.set_state("eat")
        self.say("哇！係白飯！！🍚✨", 3500)
        QTimer.singleShot(5500, lambda: self.set_state("idle") if self.state == "eat" else None)

        messages = [
            {"role": "system", "content": build_system_prompt(profile)},
            {"role": "user", "content": feed_prompt},
        ]
        fallbacks = profile.get("fallback_eat") or PROFILE_TEMPLATE["fallback_eat"]
        worker = LLMWorker(
            self.cfg,
            messages,
            fast_mode=True,
            stream=False,
            temp_override=float(profile.get("temperature_chat", 0.85)),
        )
        worker.finished_signal.connect(lambda ans, _, err: self._on_bubble_llm_reply(ans, err, fallbacks, 5500))
        worker.finished.connect(lambda: self.cleanup_worker(worker))
        self.register_worker(worker)
        worker.start()

    def trigger_random_chatter(self):
        if self.state in ("drag", "think", "sleep") or self.is_ptt_recording:
            return
        profile = self.get_active_personality()
        user_title = profile.get("user_title") or "你"
        prompts = profile.get("chatter_prompts") or PROFILE_TEMPLATE["chatter_prompts"]
        chosen_prompt = random.choice(prompts).replace("{user_title}", user_title)

        messages = [
            {"role": "system", "content": build_system_prompt(profile)},
            {"role": "user", "content": chosen_prompt},
        ]
        fallbacks = profile.get("fallback_chatter") or PROFILE_TEMPLATE["fallback_chatter"]
        worker = LLMWorker(
            self.cfg,
            messages,
            fast_mode=True,
            stream=False,
            temp_override=float(profile.get("temperature_chat", 0.85)),
        )
        worker.finished_signal.connect(lambda ans, _, err: self._on_bubble_llm_reply(ans, err, fallbacks, 6500))
        worker.finished.connect(lambda: self.cleanup_worker(worker))
        self.register_worker(worker)
        worker.start()


def main():
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    cfg = load_config()
    threads = str(int(cfg.get("tts_cpu_threads", 4)))
    os.environ.setdefault("OMP_NUM_THREADS", threads)
    os.environ.setdefault("ORT_NUM_THREADS", threads)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pet = FatFishPet()
    app.aboutToQuit.connect(pet.tts.shutdown)
    app.aboutToQuit.connect(pet.stt.shutdown)
    sys.exit(app.exec())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())