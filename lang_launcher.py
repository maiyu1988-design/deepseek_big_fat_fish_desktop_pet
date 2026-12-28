"""
Zero-modification UI translator & launcher for pet.py.
Usage:
  .venv\\Scripts\\pythonw.exe lang_launcher.py en
  .venv\\Scripts\\pythonw.exe lang_launcher.py ja
  .venv\\Scripts\\pythonw.exe lang_launcher.py <custom_code>  (loads locales/<custom_code>.json)
"""
import json
import os
import re
import sys
import traceback
from pathlib import Path

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
LOCALES_DIR = BASE_DIR / "locales"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        # --- TTS / STT / Vision / Personality Presets ---
        "🔇 關閉語音（靜音）": "🔇 Voice Off (Muted)",
        "🎙️ Genie-TTS 本機內嵌（CPU 動漫萌音）": "🎙️ Genie-TTS Local (CPU Anime Voice)",
        "🌐 Edge-TTS 免費線上（支援廣東話／免裝模型）": "🌐 Edge-TTS Free Online (Multi-lang / No Model)",
        "🔌 自訂 OpenAI TTS API（B 機 Qwen3-TTS 等）": "🔌 Custom OpenAI TTS API (LAN Server, etc.)",
        "feibi（中文萌音 - 菲比）": "feibi (Chinese Cute Voice)",
        "mika（日文萌音 - 聖園未花）": "mika (Japanese Cute Voice)",
        "zh-HK-HiuGaaiNeural（香港廣東話 - 曉佳）": "zh-HK-HiuGaaiNeural (Cantonese - HiuGaai)",
        "zh-HK-HiuMaanNeural（香港廣東話 - 曉曼）": "zh-HK-HiuMaanNeural (Cantonese - HiuMaan)",
        "zh-TW-HsiaoChenNeural（台灣國語 - 曉臻）": "zh-TW-HsiaoChenNeural (Mandarin TW - HsiaoChen)",
        "zh-CN-XiaoxiaoNeural（普通話 - 曉曉）": "zh-CN-XiaoxiaoNeural (Mandarin CN - Xiaoxiao)",
        "ja-JP-NanamiNeural（日文女聲 - 七海）": "ja-JP-NanamiNeural (Japanese - Nanami)",
        "en-US-AvaNeural（美式英文女聲 - Ava）": "en-US-AvaNeural (English US - Ava)",
        "en-US-JennyNeural（美式英文女聲 - Jenny）": "en-US-JennyNeural (English US - Jenny)",
        "en-GB-SoniaNeural（英式英文女聲 - Sonia）": "en-GB-SoniaNeural (English UK - Sonia)",
        "alloy（預設）": "alloy (Default)",
        "🔇 關閉語音輸入": "🔇 Voice Input Off",
        "⌨️ 僅全局快捷鍵（按住講、放手送）": "⌨️ Push-to-Talk Hotkey Only",
        "🗣️ 僅免手撳（叫喚醒詞觸發）": "🗣️ Hands-Free Wake Word Only",
        "⚡ 全局快捷鍵 ＋ 免手撳同時啟用": "⚡ Both Push-to-Talk & Wake Word",
        "自動偵測（粵／國／英／日／韓）": "Auto Detect (ZH/YUE/EN/JA/KO)",
        "鎖定廣東話（粵語更準）": "Lock Cantonese (yue)",
        "鎖定國語／普通話": "Lock Mandarin (zh)",
        "鎖定日文": "Lock Japanese (ja)",
        "鎖定英文": "Lock English (en)",
        "停用快捷鍵": "Disabled",
        "F8（語音推薦）": "F8 (Recommended for Voice)",
        "F9（截圖推薦）": "F9 (Recommended for Vision)",
        "右 Alt 鍵": "Right Alt",
        "右 Ctrl 鍵": "Right Ctrl",
        "滑鼠側鍵 1（後退鍵）": "Mouse Side Button 1 (Back)",
        "滑鼠側鍵 2（前進鍵）": "Mouse Side Button 2 (Forward)",
        "⚡ 720p 快速（1280×720, Q80）": "⚡ 720p Fast (1280x720, Q80)",
        "🔍 1080p 清晰（1920×1080, Q85）": "🔍 1080p Sharp (1920x1080, Q85)",
        "跟隨滑鼠所在螢幕（推薦多螢幕用家）": "Follow Cursor Screen (Best for Multi-Monitor)",
        "固定擷取主螢幕": "Primary Monitor Only",
        "繁體書面中文（夾 Genie-TTS 中文最自然）": "Traditional Chinese (Written)",
        "香港廣東話口語（夾 Edge-TTS 粵語最傳神）": "Hong Kong Cantonese",
        "繁體中文夾英文（技術與香港日常風）": "Chinese + English Tech Mix",
        "日文萌系（夾 Genie-TTS mika / 日文語音）": "Japanese Cute Style",
        "英文自然口語（夾 Edge-TTS 英文女聲）": "Natural English",
        "不限（跟隨用戶提問語言）": "Auto (Match User Language)",
        "極短（約 1 句，最適合桌面氣泡）": "Tiny (~1 sentence, best for bubble)",
        "簡短（1–2 句，預設）": "Short (1-2 sentences, default)",
        "自然（2–4 句）": "Medium (2-4 sentences)",
        "詳細完整（不受字數限制）": "Detailed (No length limit)",
        # --- Chat Dialog ---
        "🎭 目前性格：": "🎭 Persona:",
        "編輯性格": "Edit Persona",
        "開啟原生深度思考": "Enable Deep Thinking",
        "顯示思考過程": "Show Reasoning",
        "⏹️ 收聲": "⏹️ Stop Voice",
        "清空記憶": "Clear History",
        "輸入訊息按 Enter，可先撳「👀 附截圖」或按住「🎤 按住講」...": "Type and press Enter, or use Attach Screen / Hold to Talk...",
        "👀 附截圖": "👀 Screen",
        "按下後，下一則訊息會自動擷取螢幕並壓縮送出（送完自動解除）": "Attach a compressed screenshot to your next message (auto-resets after sending)",
        "🎤 按住講": "🎤 Hold Talk",
        "按住不放講話，放手即時轉文字並送出": "Hold to record voice, release to transcribe & send",
        "發送": "Send",
        "系統": "System",
        "對話記憶已清空。": "Chat history cleared.",
        "截圖失敗": "Screenshot Failed",
        "連線失敗": "Connection Failed",
        "你": "You",
        "你 (語音)": "You (Voice)",
        "你 (截圖)": "You (Screen)",
        "你 (語音+截圖)": "You (Voice+Screen)",
        "💭 內心小劇場": "💭 Reasoning",
        "👀 望緊你個螢幕…💨": "👀 Looking at your screen...💨",
        "思考中…（頭頂冒煙）💨": "Thinking... 💨",
        # --- Settings Dialog & Tabs ---
        "大肥魚 API、性格、語音與視覺設定": "Big Fat Fish - Settings",
        "🧠 大腦與外觀": "🧠 Brain & Look",
        "🎭 性格與人設": "🎭 Personas",
        "🔊 語音輸出": "🔊 Voice Output",
        "🎤 語音輸入": "🎤 Voice Input",
        "👀 視覺與截圖": "👀 Vision",
        "API 網址 (OpenAI相容)：": "API URL (OpenAI-compat):",
        "本機: http://127.0.0.1:8080/v1/chat/completions 或 B 機 IP": "Local: http://127.0.0.1:8080/v1/chat/completions or LAN IP",
        "模型名稱 (Model/Alias)：": "Model Name / Alias:",
        "API Key (本機隨便填)：": "API Key (Any for local):",
        "桌寵身高 (像素)：": "Pet Height (px):",
        "隨機自言自語間隔：": "Idle Chatter Interval:",
        " 分鐘（0=關閉）": " min (0=Off)",
        "閒置自動瞓覺：": "Auto-Sleep After:",
        " 分鐘（0=永不自動瞓）": " min (0=Never)",
        "深度模式 Max Tokens：": "Deep Mode Max Tokens:",
        "閒聊與餵食氣泡關閉思考（回應更快）": "Disable thinking for quick chatter & feeding (faster)",
        "💡 角色名稱、人設 Prompt、語氣、口頭禪同隨機話題，統一喺「🎭 性格與人設」分頁管理（支援匯出／匯入）。": "💡 Manage pet name, persona prompts, tone, and catchphrases in the '🎭 Personas' tab (supports JSON export/import).",
        "➕ 新增": "➕ New",
        "📋 複製": "📋 Duplicate",
        "🗑️ 刪除": "🗑️ Delete",
        "📤 匯出": "📤 Export",
        "📥 匯入": "📥 Import",
        "選單預設名稱：": "Preset Label:",
        "角色名字：": "Pet Name:",
        "對用戶稱呼：": "User Title:",
        "回覆語言與口吻：": "Reply Language:",
        "閒聊回覆長度：": "Chat Length:",
        "性格標籤：": "Traits:",
        "口頭禪／梗：": "Catchphrases:",
        "背景與行為規則：": "Lore & Rules:",
        "溫度 (Temp)：": "Temperature:",
        "閒聊/快速:": "Fast/Chat:",
        "深度思考:": "Deep:",
        "喚醒氣泡文字：": "Wake Bubble Text:",
        "喚醒語音應答：": "Wake Voice Reply:",
        "餵白飯提示詞：": "Feed Prompt:",
        "隨機話題(每行1條)：": "Chatter Prompts (1/line):",
        "進階覆寫 Prompt：": "Custom Prompt Override:",
        "留空＝用上方欄位自動組裝；若填寫內容，將直接覆蓋自動組裝結果": "Leave blank to auto-build from fields above; fill to override completely",
        "最終 Prompt 預覽：": "Final Prompt Preview:",
        "啟用語音發聲（可在右鍵選單隨時靜音）": "Enable Voice Output (toggleable in right-click menu)",
        "語音引擎模式：": "TTS Engine Mode:",
        "聲線 / 角色名：": "Voice / Character:",
        "TTS API 網址：": "TTS API URL:",
        "API 模型名：": "TTS API Model:",
        "API Key：": "TTS API Key:",
        "本機 CPU 上限：": "Local CPU Threads:",
        " 執行緒（9900 建議 4）": " threads (4 recommended)",
        "對話時邊出字邊講嘢（流式同步發聲）": "Stream speech sentence-by-sentence while generating",
        "餵白飯與隨機氣泡亦自動發聲": "Speak bubbles for feeding, chatter & companion mode",
        "🔊 試聽目前語音設定": "🔊 Test Current Voice",
        "語音輸入模式：": "Voice Input Mode:",
        "全局按住講快捷鍵：": "Global Push-to-Talk Key:",
        "免手撳自訂喚醒詞：": "Hands-Free Wake Words:",
        "多個喚醒詞請用逗號隔開，例：大肥魚,肥魚,小魚": "Comma-separated wake words, e.g. Fat Fish,Hey Fish",
        "識別語言：": "Recognition Language:",
        "CPU 執行緒上限：": "CPU Thread Limit:",
        "免手撳人聲門檻：": "VAD Sensitivity:",
        " %（越低越靈敏，雜音多可調高至 65）": " % (Lower = more sensitive; raise to 65 if noisy)",
        "語音提問開啟原生深度思考（不勾選回應最快）": "Enable Deep Thinking for voice queries (unchecked = fastest)",
        "語音提問時自動彈出對話視窗": "Auto-popup chat window on voice query",
        "模型狀態：": "Model Status:",
        "✅ 已就緒（models/stt/）": "✅ Ready (models/stt/)",
        "🔄 模型已存在（重新檢查）": "🔄 Models Installed (Re-check)",
        "⚠️ 尚未下載模型，請按下方按鈕一鍵下載": "⚠️ Models missing. Click below to download.",
        "⬇️ 一鍵下載 SenseVoice + Silero VAD 模型（約 235MB）": "⬇️ Download SenseVoice + Silero VAD (~235MB)",
        "正在連線 GitHub 下載模型…": "Connecting to GitHub to download models...",
        "喚醒詞設定獨立於性格預設：切換性格後，一樣可以用你填嘅喚醒詞叫佢。": "Wake words are independent of persona presets and work across all personas.",
        "啟用輕量視覺功能（快捷鍵與語音自動截圖）": "Enable Lightweight Vision (Hotkey & Voice auto-capture)",
        "截圖解析度檔位：": "Screenshot Resolution:",
        "多螢幕擷取目標：": "Target Monitor:",
        "一鍵睇螢幕快捷鍵：": "Quick Vision Hotkey:",
        "語音提問包含以下關鍵詞時，自動擷取螢幕並附圖": "Auto-attach screenshot when voice query contains keywords below",
        "語音觸發關鍵詞：": "Voice Trigger Keywords:",
        "多個關鍵詞用逗號隔開，自動相容繁簡": "Comma-separated keywords, e.g. screen,screenshot,error,look",
        "截圖瞬間自動隱藏大肥魚與對話窗（避免影到自己）": "Briefly hide pet & chat window while capturing",
        "快捷鍵／右鍵一鍵睇螢幕時自動彈出對話視窗": "Auto-popup chat window on Quick Vision",
        "一鍵睇螢幕開啟原生深度思考（不勾選回應最快）": "Enable Deep Thinking for Quick Vision (unchecked = fastest)",
        "一鍵睇螢幕提示詞：": "Quick Vision Prompt:",
        "🧪 測試截圖解析度與 JPEG 體積（不會發送）": "🧪 Test Capture Size (Local Only)",
        "💡 記憶體保護：截圖只在當回合傳給 B 機分析一次，對話紀錄僅保留文字標記，不會越傾越慢。\n提示：日常桌面與無邊框遊戲截圖正常；獨佔全螢幕或 HDR 遊戲有機會截到黑屏或過曝。": "💡 Memory Saver: Screenshots are sent for one turn only and not stored in history.\nTip: Works best on desktop & borderless windowed games; exclusive fullscreen/HDR may capture black.",
        "測試 LLM 連線": "Test LLM Connection",
        "儲存並套用": "Save & Apply",
        # --- Menus & Tray ---
        "顯示 / 叫出大肥魚": "Show / Hide Pet",
        "滑鼠穿透（打機防誤觸）": "Click-Through (Gaming Mode)",
        "👻 開啟滑鼠穿透（打機防誤觸）": "👻 Enable Click-Through (Gaming)",
        "🎭 切換性格": "🎭 Switch Persona",
        "✏️ 自訂／編輯性格": "✏️ Edit Personas",
        "🍿 陪睇模式（睇畫面＋聽電腦聲）": "🍿 Companion Mode (Screen + PC Audio)",
        "🍿 啟用陪睇模式（系統內錄）": "🍿 Enable Companion Mode (Loopback)",
        "🎬 立即聽＋睇一次反應（測試）": "🎬 Trigger Reaction Now (Test)",
        "⚡ 頻繁（20–45 秒）": "⚡ Frequent (20-45s)",
        "🎯 適中（45–95 秒，預設）": "🎯 Normal (45-95s, Default)",
        "🍵 佛系（90–180 秒）": "🍵 Chill (90-180s)",
        "💥 突然巨響時主動俾反應": "💥 React to Sudden Loud Sounds",
        "👀 視覺與截圖": "👀 Vision & Screen",
        "👀 立即睇下我個螢幕": "👀 Look at My Screen Now",
        "👀 睇下我個螢幕": "👀 Look at My Screen",
        "🗣️ 語音關鍵詞自動附圖": "🗣️ Auto-Capture on Voice Keywords",
        "⚙️ 視覺設定": "⚙️ Vision Settings",
        "🔊 語音發聲（開/關）": "🔊 Voice Output (On/Off)",
        "🔊 切換語音輸出 (TTS)": "🔊 Voice Engine (TTS)",
        "🎤 切換語音輸入 (STT)": "🎤 Voice Input (STT)",
        "🎙️ CPU 國語（feibi）": "🎙️ CPU Mandarin (feibi)",
        "🎙️ CPU 日文（mika）": "🎙️ CPU Japanese (mika)",
        "🇭🇰 廣東話（Edge 曉佳）": "🇭🇰 Cantonese (Edge HiuGaai)",
        "🇭🇰 廣東話（Edge 曉曼）": "🇭🇰 Cantonese (Edge HiuMaan)",
        "🇯🇵 日文（Edge 七海）": "🇯🇵 Japanese (Edge Nanami)",
        "🇺🇸 英文（Edge Ava）": "🇺🇸 English US (Edge Ava)",
        "🇬🇧 英文（Edge Sonia）": "🇬🇧 English UK (Edge Sonia)",
        "⏹️ 立即收聲（停止播放）": "⏹️ Stop Speaking",
        "⏹️ 立即收聲": "⏹️ Stop Speaking",
        "💬 打開對話視窗": "💬 Open Chat",
        "🍚 餵食白飯": "🍚 Feed White Rice",
        "🍚 餵一碗白飯": "🍚 Feed White Rice",
        "💭 叫佢講句廢話": "💭 Say Something Random",
        "☀️ 叫醒": "☀️ Wake Up",
        "😴 叫佢去瞓覺": "😴 Put to Sleep",
        "⚙️ API、性格、語音與視覺設定": "⚙️ Settings",
        "🙈 暫時收埋（可於托盤叫返）": "🙈 Hide (Restore from Tray)",
        "❌ 退出": "❌ Quit",
        # --- Message Boxes & Common Bubbles ---
        "截圖測試成功": "Capture Test OK",
        "截圖測試失敗": "Capture Test Failed",
        "無法刪除": "Cannot Delete",
        "至少需要保留一套性格預設。": "At least one persona preset must be kept.",
        "確認刪除": "Confirm Delete",
        "匯出性格卡 JSON": "Export Persona JSON",
        "匯出成功": "Exported",
        "匯出失敗": "Export Failed",
        "匯入性格卡 JSON": "Import Persona JSON",
        "匯入成功": "Imported",
        "匯入失敗": "Import Failed",
        "下載完成": "Download Complete",
        "下載失敗": "Download Failed",
        "語音已關閉": "Voice Off",
        "請先揀選一種語音引擎模式再試聽。": "Please select a TTS engine mode first.",
        "連線成功": "Connected",
        "✅ 成功連上本地 LLM 伺服器！": "✅ Successfully connected to LLM server!",
        "快捷鍵重複": "Duplicate Hotkey",
        "設定與性格已更新！✨": "Settings & personas updated! ✨",
        "語音輸出已靜音 🔇": "Voice muted 🔇",
        "語音輸出已開啟 🔊": "Voice enabled 🔊",
        "🍿 陪睇模式已開啟！戴耳機我都會同步聽住電腦聲同睇畫面～": "🍿 Companion Mode ON! Watching screen & listening to PC audio~",
        "🍿 陪睇模式已關閉。": "🍿 Companion Mode OFF.",
        "🍿 聽緊兼睇緊你個畫面…": "🍿 Watching screen & listening...",
        "突然巨響主動反應：已開啟 💥": "Loud-sound reaction: ON 💥",
        "突然巨響主動反應：已關閉": "Loud-sound reaction: OFF",
        "語音關鍵詞自動截圖：已開啟 👀": "Voice keyword auto-capture: ON 👀",
        "語音關鍵詞自動截圖：已關閉": "Voice keyword auto-capture: OFF",
        "已開打機穿透模式！要點返我可以喺右下角系統托盤解除～": "Click-through ON! Disable it from the system tray icon~",
        "我返嚟啦！可以摸我啦～": "I'm back! Click-through OFF~",
        "👂 聆聽中…（講完放手發送）": "👂 Listening... (release to send)",
        "🎤 識別中…": "🎤 Transcribing...",
        "主人唔理我…我先原地待機瞓陣覺…Zzz": "Taking a quick nap... Zzz",
        "唔…我醒咗啦！": "Mmm... I'm awake!",
        "晚安…Zzz": "Goodnight... Zzz",
        "哇！係白飯！！🍚✨": "Yay! Steaming hot white rice!! 🍚✨",
        "SenseVoice 語音引擎就緒！🎤": "SenseVoice STT ready! 🎤",
        "正在載入 SenseVoice 純 CPU 語音模型…": "Loading SenseVoice CPU model...",
        "睇唔到你個螢幕（請檢查 B 機有冇開視覺功能）😵": "Couldn't see screen (check if your model supports vision / mmproj) 😵",
        "搵唔到我個腦（API 連線失敗）😵": "Can't reach LLM brain (API error) 😵",
        "未安裝 pyaudiowpatch，陪睇模式暫僅睇畫面（請安裝 pyaudiowpatch 以開啟內錄）": "pyaudiowpatch not installed; Companion Mode is screen-only.",
        "未找到 SenseVoice 模型！請入「⚙️ 設定 → 🎤 語音輸入」按一鍵下載。": "SenseVoice model missing! Go to Settings -> Voice Input to download.",
        "搵唔到麥克風裝置！請檢查 Windows 錄音設定。": "No microphone found! Check Windows sound settings.",
        "無法開啟麥克風（可能被其他程式獨佔）。": "Failed to open microphone (may be in exclusive use).",
    },
    "ja": {
        # --- TTS / STT / Vision / Personality Presets ---
        "🔇 關閉語音（靜音）": "🔇 音声オフ（ミュート）",
        "🎙️ Genie-TTS 本機內嵌（CPU 動漫萌音）": "🎙️ Genie-TTS ローカル（CPU アニメ声）",
        "🌐 Edge-TTS 免費線上（支援廣東話／免裝模型）": "🌐 Edge-TTS 無料オンライン（多言語／モデル不要）",
        "🔌 自訂 OpenAI TTS API（B 機 Qwen3-TTS 等）": "🔌 カスタム OpenAI TTS API（別PCなど）",
        "feibi（中文萌音 - 菲比）": "feibi（中国語アニメ声）",
        "mika（日文萌音 - 聖園未花）": "mika（日本語アニメ声）",
        "zh-HK-HiuGaaiNeural（香港廣東話 - 曉佳）": "zh-HK-HiuGaaiNeural（広東語 - HiuGaai）",
        "zh-HK-HiuMaanNeural（香港廣東話 - 曉曼）": "zh-HK-HiuMaanNeural（広東語 - HiuMaan）",
        "zh-TW-HsiaoChenNeural（台灣國語 - 曉臻）": "zh-TW-HsiaoChenNeural（台湾中国語 - HsiaoChen）",
        "zh-CN-XiaoxiaoNeural（普通話 - 曉曉）": "zh-CN-XiaoxiaoNeural（中国語 - Xiaoxiao）",
        "ja-JP-NanamiNeural（日文女聲 - 七海）": "ja-JP-NanamiNeural（日本語女性 - 七海）",
        "en-US-AvaNeural（美式英文女聲 - Ava）": "en-US-AvaNeural（英語US - Ava）",
        "en-US-JennyNeural（美式英文女聲 - Jenny）": "en-US-JennyNeural（英語US - Jenny）",
        "en-GB-SoniaNeural（英式英文女聲 - Sonia）": "en-GB-SoniaNeural（英語UK - Sonia）",
        "alloy（預設）": "alloy（デフォルト）",
        "🔇 關閉語音輸入": "🔇 音声入力オフ",
        "⌨️ 僅全局快捷鍵（按住講、放手送）": "⌨️ プッシュトゥトークのみ（長押しで話す）",
        "🗣️ 僅免手撳（叫喚醒詞觸發）": "🗣️ ハンズフリーのみ（ウェイクワード）",
        "⚡ 全局快捷鍵 ＋ 免手撳同時啟用": "⚡ ショートカット＋ハンズフリー併用",
        "自動偵測（粵／國／英／日／韓）": "自動判定（日／中／広東／英／韓）",
        "鎖定廣東話（粵語更準）": "広東語に固定（yue）",
        "鎖定國語／普通話": "中国語に固定（zh）",
        "鎖定日文": "日本語に固定（ja）",
        "鎖定英文": "英語に固定（en）",
        "停用快捷鍵": "無効",
        "F8（語音推薦）": "F8（音声入力おすすめ）",
        "F9（截圖推薦）": "F9（画面認識おすすめ）",
        "右 Alt 鍵": "右 Alt キー",
        "右 Ctrl 鍵": "右 Ctrl キー",
        "滑鼠側鍵 1（後退鍵）": "マウスサイドボタン1（戻る）",
        "滑鼠側鍵 2（前進鍵）": "マウスサイドボタン2（進む）",
        "⚡ 720p 快速（1280×720, Q80）": "⚡ 720p 高速（1280×720, Q80）",
        "🔍 1080p 清晰（1920×1080, Q85）": "🔍 1080p 高精細（1920×1080, Q85）",
        "跟隨滑鼠所在螢幕（推薦多螢幕用家）": "カーソルのあるモニター（マルチ画面推奨）",
        "固定擷取主螢幕": "メインモニター固定",
        "繁體書面中文（夾 Genie-TTS 中文最自然）": "繁体字中国語（標準）",
        "香港廣東話口語（夾 Edge-TTS 粵語最傳神）": "香港広東語",
        "繁體中文夾英文（技術與香港日常風）": "中国語＋英語ミックス",
        "日文萌系（夾 Genie-TTS mika / 日文語音）": "日本語（可愛いメイド風）",
        "英文自然口語（夾 Edge-TTS 英文女聲）": "自然な英語",
        "不限（跟隨用戶提問語言）": "自動（ユーザーの言語に合わせる）",
        "極短（約 1 句，最適合桌面氣泡）": "超短い（約1文・吹き出し向け）",
        "簡短（1–2 句，預設）": "短め（1〜2文・デフォルト）",
        "自然（2–4 句）": "普通（2〜4文）",
        "詳細完整（不受字數限制）": "詳しく回答（文字数制限なし）",
        # --- Chat Dialog ---
        "🎭 目前性格：": "🎭 現在の性格：",
        "編輯性格": "性格を編集",
        "開啟原生深度思考": "思考モードを有効化",
        "顯示思考過程": "思考プロセスを表示",
        "⏹️ 收聲": "⏹️ 音声停止",
        "清空記憶": "履歴をクリア",
        "輸入訊息按 Enter，可先撳「👀 附截圖」或按住「🎤 按住講」...": "メッセージを入力してEnter（「👀 画面添付」や「🎤 長押し通話」も可）...",
        "👀 附截圖": "👀 画面添付",
        "按下後，下一則訊息會自動擷取螢幕並壓縮送出（送完自動解除）": "オンにすると次の送信時に自動でスクショを添付します（送信後自動解除）",
        "🎤 按住講": "🎤 長押し通話",
        "按住不放講話，放手即時轉文字並送出": "押しながら話し、離すと文字起こしして送信",
        "發送": "送信",
        "系統": "システム",
        "對話記憶已清空。": "会話履歴をクリアしました。",
        "截圖失敗": "スクショ失敗",
        "連線失敗": "接続エラー",
        "你": "あなた",
        "你 (語音)": "あなた（音声）",
        "你 (截圖)": "あなた（画面）",
        "你 (語音+截圖)": "あなた（音声＋画面）",
        "💭 內心小劇場": "💭 思考プロセス",
        "👀 望緊你個螢幕…💨": "👀 画面を見ています…💨",
        "思考中…（頭頂冒煙）💨": "考え中…💨",
        # --- Settings Dialog & Tabs ---
        "大肥魚 API、性格、語音與視覺設定": "デスクトップペット設定",
        "🧠 大腦與外觀": "🧠 AI・外観",
        "🎭 性格與人設": "🎭 性格・キャラ",
        "🔊 語音輸出": "🔊 音声出力",
        "🎤 語音輸入": "🎤 音声入力",
        "👀 視覺與截圖": "👀 画面認識",
        "API 網址 (OpenAI相容)：": "API URL（OpenAI互換）：",
        "本機: http://127.0.0.1:8080/v1/chat/completions 或 B 機 IP": "ローカル: http://127.0.0.1:8080/v1/chat/completions など",
        "模型名稱 (Model/Alias)：": "モデル名：",
        "API Key (本機隨便填)：": "API Key（ローカルは任意）：",
        "桌寵身高 (像素)：": "キャラの高さ (px)：",
        "隨機自言自語間隔：": "独り言の間隔：",
        " 分鐘（0=關閉）": " 分（0=オフ）",
        "閒置自動瞓覺：": "放置で自動睡眠：",
        " 分鐘（0=永不自動瞓）": " 分（0=寝ない）",
        "深度模式 Max Tokens：": "思考モード Max Tokens：",
        "閒聊與餵食氣泡關閉思考（回應更快）": "雑談・ごはん時は思考オフ（高速応答）",
        "💡 角色名稱、人設 Prompt、語氣、口頭禪同隨機話題，統一喺「🎭 性格與人設」分頁管理（支援匯出／匯入）。": "💡 キャラ名やプロンプト、口調は「🎭 性格・キャラ」タブで管理できます（JSON入出力対応）。",
        "➕ 新增": "➕ 新規",
        "📋 複製": "📋 複製",
        "🗑️ 刪除": "🗑️ 削除",
        "📤 匯出": "📤 出力",
        "📥 匯入": "📥 読込",
        "選單預設名稱：": "プリセット名：",
        "角色名字：": "キャラ名：",
        "對用戶稱呼：": "ユーザーの呼び方：",
        "回覆語言與口吻：": "返答の言語・口調：",
        "閒聊回覆長度：": "雑談の長さ：",
        "性格標籤：": "性格・特徴：",
        "口頭禪／梗：": "口癖・ネタ：",
        "背景與行為規則：": "設定・ルール：",
        "溫度 (Temp)：": "温度 (Temp)：",
        "閒聊/快速:": "雑談/高速:",
        "深度思考:": "思考モード:",
        "喚醒氣泡文字：": "起動時の吹き出し：",
        "喚醒語音應答：": "起動時の音声返答：",
        "餵白飯提示詞：": "ごはん時の指示：",
        "隨機話題(每行1條)：": "独り言ネタ(1行1つ)：",
        "進階覆寫 Prompt：": "完全カスタム Prompt：",
        "留空＝用上方欄位自動組裝；若填寫內容，將直接覆蓋自動組裝結果": "空欄＝上の項目から自動生成／入力すると完全上書き",
        "最終 Prompt 預覽：": "最終 Prompt プレビュー：",
        "啟用語音發聲（可在右鍵選單隨時靜音）": "音声読み上げを有効化（右クリックでミュート可）",
        "語音引擎模式：": "TTS エンジン：",
        "聲線 / 角色名：": "ボイス／キャラ名：",
        "TTS API 網址：": "TTS API URL：",
        "API 模型名：": "API モデル名：",
        "API Key：": "API Key：",
        "本機 CPU 上限：": "CPU スレッド上限：",
        " 執行緒（9900 建議 4）": " スレッド（推奨 4）",
        "對話時邊出字邊講嘢（流式同步發聲）": "チャット生成しながらリアルタイム読み上げ",
        "餵白飯與隨機氣泡亦自動發聲": "ごはん・独り言・視聴モードも読み上げ",
        "🔊 試聽目前語音設定": "🔊 音声をテスト再生",
        "語音輸入模式：": "音声入力モード：",
        "全局按住講快捷鍵：": "プッシュトゥトークキー：",
        "免手撳自訂喚醒詞：": "ウェイクワード：",
        "多個喚醒詞請用逗號隔開，例：大肥魚,肥魚,小魚": "カンマ区切りで複数指定（例：大肥魚,お魚ちゃん）",
        "識別語言：": "認識言語：",
        "CPU 執行緒上限：": "CPU スレッド上限：",
        "免手撳人聲門檻：": "音声検知しきい値：",
        " %（越低越靈敏，雜音多可調高至 65）": " %（低いほど高感度・雑音が多い時は65前後）",
        "語音提問開啟原生深度思考（不勾選回應最快）": "音声質問で思考モードを使う（オフ推奨・高速）",
        "語音提問時自動彈出對話視窗": "音声質問時にチャット窓を自動表示",
        "模型狀態：": "モデル状態：",
        "✅ 已就緒（models/stt/）": "✅ 準備完了（models/stt/）",
        "🔄 模型已存在（重新檢查）": "🔄 導入済み（再確認）",
        "⚠️ 尚未下載模型，請按下方按鈕一鍵下載": "⚠️ 未ダウンロード。下のボタンで一括導入できます",
        "⬇️ 一鍵下載 SenseVoice + Silero VAD 模型（約 235MB）": "⬇️ SenseVoice + Silero VAD をダウンロード（約235MB）",
        "正在連線 GitHub 下載模型…": "GitHub からモデルをダウンロード中…",
        "喚醒詞設定獨立於性格預設：切換性格後，一樣可以用你填嘅喚醒詞叫佢。": "ウェイクワードは性格プリセットと独立しており、どの性格でも反応します。",
        "啟用輕量視覺功能（快捷鍵與語音自動截圖）": "軽量スクリーン認識を有効化",
        "截圖解析度檔位：": "スクショ解像度：",
        "多螢幕擷取目標：": "対象モニター：",
        "一鍵睇螢幕快捷鍵：": "画面チェックキー：",
        "語音提問包含以下關鍵詞時，自動擷取螢幕並附圖": "音声に下のキーワードが含まれる時、自動でスクショ添付",
        "語音觸發關鍵詞：": "音声トリガー語：",
        "多個關鍵詞用逗號隔開，自動相容繁簡": "カンマ区切り（例：画面,スクリーン,エラー,見て）",
        "截圖瞬間自動隱藏大肥魚與對話窗（避免影到自己）": "撮影の瞬間だけペットとチャット窓を隠す",
        "快捷鍵／右鍵一鍵睇螢幕時自動彈出對話視窗": "画面チェック時にチャット窓を自動表示",
        "一鍵睇螢幕開啟原生深度思考（不勾選回應最快）": "画面チェックで思考モードを使う（オフ推奨）",
        "一鍵睇螢幕提示詞：": "画面チェック用プロンプト：",
        "🧪 測試截圖解析度與 JPEG 體積（不會發送）": "🧪 スクショ解像度・容量テスト（送信なし）",
        "💡 記憶體保護：截圖只在當回合傳給 B 機分析一次，對話紀錄僅保留文字標記，不會越傾越慢。\n提示：日常桌面與無邊框遊戲截圖正常；獨佔全螢幕或 HDR 遊戲有機會截到黑屏或過曝。": "💡 メモリ節約：画像は1回限り送信され、履歴には残りません。\n※排他フルスクリーンやHDRゲームでは黒画面になる場合があります（ボーダーレス推奨）。",
        "測試 LLM 連線": "LLM 接続テスト",
        "儲存並套用": "保存して適用",
        # --- Menus & Tray ---
        "顯示 / 叫出大肥魚": "表示 / 非表示",
        "滑鼠穿透（打機防誤觸）": "クリック透過（ゲーム誤操作防止）",
        "👻 開啟滑鼠穿透（打機防誤觸）": "👻 クリック透過オン（ゲーム向け）",
        "🎭 切換性格": "🎭 性格を切り替え",
        "✏️ 自訂／編輯性格": "✏️ 性格を編集",
        "🍿 陪睇模式（睇畫面＋聽電腦聲）": "🍿 一緒に視聴モード（画面＋PC音声）",
        "🍿 啟用陪睇模式（系統內錄）": "🍿 一緒に視聴モードを有効化",
        "🎬 立即聽＋睇一次反應（測試）": "🎬 今すぐ反応させる（テスト）",
        "⚡ 頻繁（20–45 秒）": "⚡ 頻繁（20〜45秒）",
        "🎯 適中（45–95 秒，預設）": "🎯 標準（45〜95秒・デフォルト）",
        "🍵 佛系（90–180 秒）": "🍵 まったり（90〜180秒）",
        "💥 突然巨響時主動俾反應": "💥 急な大きい音にすぐ反応する",
        "👀 視覺與截圖": "👀 画面認識",
        "👀 立即睇下我個螢幕": "👀 今の画面を見てもらう",
        "👀 睇下我個螢幕": "👀 画面を見てもらう",
        "🗣️ 語音關鍵詞自動附圖": "🗣️ 音声キーワードで自動スクショ",
        "⚙️ 視覺設定": "⚙️ 画面認識設定",
        "🔊 語音發聲（開/關）": "🔊 音声読み上げ（オン/オフ）",
        "🔊 切換語音輸出 (TTS)": "🔊 音声エンジン (TTS)",
        "🎤 切換語音輸入 (STT)": "🎤 音声入力 (STT)",
        "🎙️ CPU 國語（feibi）": "🎙️ CPU 中国語（feibi）",
        "🎙️ CPU 日文（mika）": "🎙️ CPU 日本語（mika）",
        "🇭🇰 廣東話（Edge 曉佳）": "🇭🇰 広東語（Edge HiuGaai）",
        "🇭🇰 廣東話（Edge 曉曼）": "🇭🇰 広東語（Edge HiuMaan）",
        "🇯🇵 日文（Edge 七海）": "🇯🇵 日本語（Edge 七海）",
        "🇺🇸 英文（Edge Ava）": "🇺🇸 英語US（Edge Ava）",
        "🇬🇧 英文（Edge Sonia）": "🇬🇧 英語UK（Edge Sonia）",
        "⏹️ 立即收聲（停止播放）": "⏹️ 再生を停止",
        "⏹️ 立即收聲": "⏹️ 停止",
        "💬 打開對話視窗": "💬 チャットを開く",
        "🍚 餵食白飯": "🍚 白ご飯をあげる",
        "🍚 餵一碗白飯": "🍚 白ご飯をあげる",
        "💭 叫佢講句廢話": "💭 何か話させる",
        "☀️ 叫醒": "☀️ 起こす",
        "😴 叫佢去瞓覺": "😴 寝かせる",
        "⚙️ API、性格、語音與視覺設定": "⚙️ 設定",
        "🙈 暫時收埋（可於托盤叫返）": "🙈 一時的に隠す（トレイから復帰）",
        "❌ 退出": "❌ 終了",
        # --- Message Boxes & Common Bubbles ---
        "截圖測試成功": "スクショテスト成功",
        "截圖測試失敗": "スクショテスト失敗",
        "無法刪除": "削除できません",
        "至少需要保留一套性格預設。": "最低1つの性格プリセットが必要です。",
        "確認刪除": "削除の確認",
        "匯出性格卡 JSON": "性格プリセットを書き出し",
        "匯出成功": "書き出し完了",
        "匯出失敗": "書き出し失敗",
        "匯入性格卡 JSON": "性格プリセットを読み込み",
        "匯入成功": "読み込み完了",
        "匯入失敗": "読み込み失敗",
        "下載完成": "ダウンロード完了",
        "下載失敗": "ダウンロード失敗",
        "語音已關閉": "音声オフ",
        "請先揀選一種語音引擎模式再試聽。": "先にTTSエンジンを選択してください。",
        "連線成功": "接続成功",
        "✅ 成功連上本地 LLM 伺服器！": "✅ LLM サーバーへの接続に成功しました！",
        "快捷鍵重複": "キー重複",
        "設定與性格已更新！✨": "設定を更新しました！✨",
        "語音輸出已靜音 🔇": "音声をミュートしました 🔇",
        "語音輸出已開啟 🔊": "音声をオンにしました 🔊",
        "🍿 陪睇模式已開啟！戴耳機我都會同步聽住電腦聲同睇畫面～": "🍿 一緒に視聴モード開始！画面とPC音声を一緒に楽しみます～",
        "🍿 陪睇模式已關閉。": "🍿 一緒に視聴モードを終了しました。",
        "🍿 聽緊兼睇緊你個畫面…": "🍿 画面と音声をチェック中…",
        "突然巨響主動反應：已開啟 💥": "急な大音量リアクション：オン 💥",
        "突然巨響主動反應：已關閉": "急な大音量リアクション：オフ",
        "語音關鍵詞自動截圖：已開啟 👀": "音声キーワード自動スクショ：オン 👀",
        "語音關鍵詞自動截圖：已關閉": "音声キーワード自動スクショ：オフ",
        "已開打機穿透模式！要點返我可以喺右下角系統托盤解除～": "クリック透過オン！解除は右下トレイアイコンから～",
        "我返嚟啦！可以摸我啦～": "ただいま！透過モード解除しました～",
        "👂 聆聽中…（講完放手發送）": "👂 聞き取り中…（離すと送信）",
        "🎤 識別中…": "🎤 音声認識中…",
        "主人唔理我…我先原地待機瞓陣覺…Zzz": "ちょっとお昼寝します…Zzz",
        "唔…我醒咗啦！": "ふぁ…起きました！",
        "晚安…Zzz": "おやすみなさい…Zzz",
        "哇！係白飯！！🍚✨": "わーい！白ご飯だ！！🍚✨",
        "SenseVoice 語音引擎就緒！🎤": "SenseVoice 音声認識の準備完了！🎤",
        "正在載入 SenseVoice 純 CPU 語音模型…": "SenseVoice CPUモデルを読み込み中…",
        "睇唔到你個螢幕（請檢查 B 機有冇開視覺功能）😵": "画面を見られませんでした（モデルが画像入力／mmproj対応か確認してください）😵",
        "搵唔到我個腦（API 連線失敗）😵": "LLMサーバーに接続できませんでした😵",
        "未安裝 pyaudiowpatch，陪睇模式暫僅睇畫面（請安裝 pyaudiowpatch 以開啟內錄）": "pyaudiowpatch 未導入のため、画面のみで視聴モードを動作します。",
        "未找到 SenseVoice 模型！請入「⚙️ 設定 → 🎤 語音輸入」按一鍵下載。": "SenseVoiceモデルがありません。「⚙️ 設定 → 🎤 音声入力」からダウンロードしてください。",
        "搵唔到麥克風裝置！請檢查 Windows 錄音設定。": "マイクが見つかりません。Windowsのサウンド設定を確認してください。",
        "無法開啟麥克風（可能被其他程式獨佔）。": "マイクを開けませんでした（他アプリが排他使用中の可能性）。",
    },
}

ENGLISH_DEFAULT_PERSONA = {
    "id": "fatfish_en",
    "name": "🍚 Hungry Maid・Big Fat Fish (English)",
    "pet_name": "Big Fat Fish",
    "user_title": "Master",
    "language_style": "en_us",
    "traits": "gluttonous, deadpan, playful, loyal, obsessed with steaming white rice",
    "catchphrases": "White rice is fuel!, Brain overheating!",
    "chat_length": "short",
    "extra_lore": (
        "You are 'Big Fat Fish', a chibi whale-maid desktop pet living on the user's Windows taskbar. "
        "You treat hot white rice as compute fuel, occasionally joke about overheating on hard tasks, "
        "but always help Master reliably."
    ),
    "custom_prompt": "",
    "temperature_chat": 0.85,
    "temperature_deep": 0.75,
    "wake_bubble": "I'm here! What's up? 👂",
    "wake_reply": "I'm here, Master! What do you need?",
    "feed_prompt": "({user_title} just fed you a huge steaming bowl of white rice. React playfully in character, under 20 words.)",
    "chatter_prompts": [
        "(Patrolling the desktop. Say a short playful remark or rice joke to {user_title}, under 20 words.)",
        "(Remind {user_title} to drink water or stretch in your playful maid tone, under 20 words.)",
    ],
    "fallback_chatter": [
        "Master, do we have white rice today?",
        "Remember to drink some water before you overheat!",
    ],
    "fallback_eat": [
        "White rice!! Compute power fully restored!",
        "So good! Can I have a second bowl?",
    ],
}


def load_lang_dict(lang: str) -> dict[str, str]:
    merged = dict(TRANSLATIONS.get(lang, {}))
    ext_file = LOCALES_DIR / f"{lang}.json"
    if ext_file.exists():
        try:
            ext_data = json.loads(ext_file.read_text(encoding="utf-8"))
            if isinstance(ext_data, dict):
                merged.update({str(k): str(v) for k, v in ext_data.items()})
        except Exception:
            pass
    return merged


def make_translator(lang: str, table: dict[str, str]):
    def tr(text: str) -> str:
        if not text or not isinstance(text, str):
            return text
        if text in table:
            return table[text]

        # 動態拼接字串規則
        if lang == "en":
            m = re.match(r"^與 (.+) 對話$", text)
            if m:
                return f"Chat with {m.group(1)}"
            m = re.match(r"^(.+)報到！右鍵可以傾計、睇螢幕、餵白飯或者切換性格～🍚$", text)
            if m:
                return f"{m.group(1)} reporting in! Right-click for chat, vision, companion mode, or settings~ 🍚"
            m = re.match(r"^API：(.+)｜目前性格：(.+)｜截圖檔位：(.+)$", text)
            if m:
                return f"API: {m.group(1)} | Persona: {m.group(2)} | Vision: {m.group(3)}"
            m = re.match(r"^確定要刪除性格「(.+)」嗎？$", text)
            if m:
                return f'Delete persona "{m.group(1)}"?'
            m = re.match(r"^語音按住講同截圖快捷鍵都設成「(.+)」，請改其中一個以免同時觸發。$", text)
            if m:
                return f'Both Voice PTT and Vision hotkeys are set to "{m.group(1)}". Please change one.'
            m = re.match(r"^✅ 成功匯入 (\d+) 套性格設定！請記得按「儲存並套用」。$", text)
            if m:
                return f"✅ Imported {m.group(1)} persona(s)! Remember to click Save & Apply."
            m = re.match(r"^正在下載 (.+)：(.+)$", text)
            if m:
                return f"Downloading {m.group(1)}: {m.group(2)}"
            if text.startswith("✅ 截圖完成並已即時釋放記憶體！"):
                return (
                    text.replace("✅ 截圖完成並已即時釋放記憶體！", "✅ Capture test succeeded (memory released)!")
                    .replace("尺寸：", "Resolution: ")
                    .replace("JPEG 體積：", "JPEG Size: ")
                    .replace("Base64 傳輸約：", "Base64 Payload: ~")
                )
            if text.startswith("❌ 無法連線："):
                return text.replace("❌ 無法連線：", "❌ Connection failed:").replace(
                    "提示：請確認 llama-server / Ollama 已啟動，且 B 機已開 --host 0.0.0.0。",
                    "Tip: Ensure llama-server / Ollama is running (use --host 0.0.0.0 for LAN).",
                )
            prefixes = [
                ("已切換性格：", "Switched persona: "),
                ("已切換語音：", "Voice switched: "),
                ("語音輸出已切換：", "TTS mode: "),
                ("語音輸入：", "Voice input: "),
                ("截圖檔位已切換：", "Vision preset: "),
                ("陪睇反應頻率：", "Companion frequency: "),
                ("🎤 聽到：", "🎤 Heard: "),
                ("搵唔到模型或請求出錯：", "LLM request error: "),
                ("語音播放失敗（", "TTS playback failed ("),
                ("截圖失敗：", "Capture failed: "),
                ("系統內錄裝置重連中：", "Reconnecting audio loopback: "),
                ("✅ 已將性格卡匯出至：\n", "✅ Persona exported to:\n"),
                ("❌ 無法讀取性格檔：", "❌ Failed to load persona file: "),
                ("❌ 下載失敗：", "❌ Download failed: "),
            ]
        elif lang == "ja":
            m = re.match(r"^與 (.+) 對話$", text)
            if m:
                return f"{m.group(1)} とチャット"
            m = re.match(r"^(.+)報到！右鍵可以傾計、睇螢幕、餵白飯或者切換性格～🍚$", text)
            if m:
                return f"{m.group(1)} 参上！右クリックで会話・画面認識・視聴モード・設定が開けます～🍚"
            m = re.match(r"^API：(.+)｜目前性格：(.+)｜截圖檔位：(.+)$", text)
            if m:
                return f"API：{m.group(1)}｜性格：{m.group(2)}｜画面解像度：{m.group(3)}"
            m = re.match(r"^確定要刪除性格「(.+)」嗎？$", text)
            if m:
                return f"性格「{m.group(1)}」を削除しますか？"
            m = re.match(r"^語音按住講同截圖快捷鍵都設成「(.+)」，請改其中一個以免同時觸發。$", text)
            if m:
                return f"音声キーと画面キーが両方「{m.group(1)}」になっています。片方を変更してください。"
            m = re.match(r"^✅ 成功匯入 (\d+) 套性格設定！請記得按「儲存並套用」。$", text)
            if m:
                return f"✅ {m.group(1)}件の性格を読み込みました！「保存して適用」を押してください。"
            m = re.match(r"^正在下載 (.+)：(.+)$", text)
            if m:
                return f"{m.group(1)} をダウンロード中：{m.group(2)}"
            if text.startswith("✅ 截圖完成並已即時釋放記憶體！"):
                return (
                    text.replace("✅ 截圖完成並已即時釋放記憶體！", "✅ スクショテスト成功（メモリ解放済）！")
                    .replace("尺寸：", "解像度：")
                    .replace("JPEG 體積：", "JPEG容量：")
                    .replace("Base64 傳輸約：", "Base64送信量：約")
                )
            if text.startswith("❌ 無法連線："):
                return text.replace("❌ 無法連線：", "❌ 接続できません：").replace(
                    "提示：請確認 llama-server / Ollama 已啟動，且 B 機已開 --host 0.0.0.0。",
                    "ヒント：llama-server / Ollama が起動しているか確認してください（LAN接続時は --host 0.0.0.0）。",
                )
            prefixes = [
                ("已切換性格：", "性格を切り替えました："),
                ("已切換語音：", "音声を切り替えました："),
                ("語音輸出已切換：", "TTSモード："),
                ("語音輸入：", "音声入力："),
                ("截圖檔位已切換：", "画面解像度："),
                ("陪睇反應頻率：", "視聴モード頻度："),
                ("🎤 聽到：", "🎤 認識："),
                ("搵唔到模型或請求出錯：", "LLMリクエストエラー："),
                ("語音播放失敗（", "音声再生エラー（"),
                ("截圖失敗：", "スクショ失敗："),
                ("系統內錄裝置重連中：", "音声ループバック再接続中："),
                ("✅ 已將性格卡匯出至：\n", "✅ 書き出し完了：\n"),
                ("❌ 無法讀取性格檔：", "❌ 読み込み失敗："),
                ("❌ 下載失敗：", "❌ ダウンロード失敗："),
            ]
        else:
            prefixes = []

        for old_p, new_p in prefixes:
            if text.startswith(old_p):
                rest = text[len(old_p) :]
                return new_p + table.get(rest, rest)
        return text

    return tr


def main():
    lang = (sys.argv[1] if len(sys.argv) > 1 else "en").strip().lower()

    import pet
    from PySide6.QtCore import QEvent, QObject
    from PySide6.QtWidgets import (
        QAbstractButton,
        QApplication,
        QComboBox,
        QLabel,
        QLineEdit,
        QMenu,
        QSpinBox,
        QTabWidget,
        QTextEdit,
        QWidget,
    )

    table = load_lang_dict(lang)
    if not table:
        pet.main()
        return

    tr = make_translator(lang, table)

    # 1. 翻譯模組層級下拉清單常數（不影響內部代碼）
    pet.TTS_MODES = [(c, tr(lb)) for c, lb in pet.TTS_MODES]
    pet.TTS_VOICE_PRESETS = {k: [(c, tr(lb)) for c, lb in v] for k, v in pet.TTS_VOICE_PRESETS.items()}
    pet.STT_MODES = [(c, tr(lb)) for c, lb in pet.STT_MODES]
    pet.STT_LANG_OPTIONS = [(c, tr(lb)) for c, lb in pet.STT_LANG_OPTIONS]
    pet.HOTKEY_OPTIONS = [(c, tr(lb), vk) for c, lb, vk in pet.HOTKEY_OPTIONS]
    pet.VISION_PRESETS = {k: (tr(v[0]), v[1], v[2], v[3]) for k, v in pet.VISION_PRESETS.items()}
    pet.VISION_SCREEN_MODES = [(c, tr(lb)) for c, lb in pet.VISION_SCREEN_MODES]
    pet.LANGUAGE_STYLES = [(c, tr(lb)) for c, lb in pet.LANGUAGE_STYLES]
    pet.CHAT_LENGTHS = [(c, tr(lb)) for c, lb in pet.CHAT_LENGTHS]

    # 2. 首次開箱預設（僅喺未生成 config.json / personalities.json 時生效）
    if lang == "en":
        if not any(p["id"] == "fatfish_en" for p in pet.DEFAULT_PERSONALITIES):
            pet.DEFAULT_PERSONALITIES.insert(0, ENGLISH_DEFAULT_PERSONA)
        pet.DEFAULT_CONFIG.update(
            {
                "active_personality_id": "fatfish_en",
                "tts_mode": "edge_tts",
                "tts_voice": "en-US-AvaNeural",
                "stt_language": "en",
                "stt_wake_words": "Fat Fish,Big Fat Fish,Hey Fish",
                "vision_keywords": "screen,screenshot,look at,error,what is this",
                "vision_prompt_default": "(Look at {user_title}'s current screen and make a short playful remark in character, under 25 words.)",
            }
        )
    elif lang == "ja":
        pet.DEFAULT_CONFIG.update(
            {
                "active_personality_id": "fatfish_jp",
                "tts_mode": "edge_tts",
                "tts_voice": "ja-JP-NanamiNeural",
                "stt_language": "ja",
                "stt_wake_words": "大肥魚,お魚ちゃん,ねえ魚",
                "vision_keywords": "画面,スクリーン,スクショ,エラー,見て,screen",
                "vision_prompt_default": "（{user_title}の今のPC画面を見て、あなたの性格らしく短くツッコミやコメントをしてください。35文字以内）",
            }
        )

    # 3. 攔截彈窗、檔案選擇器、氣泡與對話系統提示
    RealMsgBox = pet.QMessageBox

    class I18nMessageBox(RealMsgBox):
        @staticmethod
        def information(parent, title, text, *args, **kwargs):
            return RealMsgBox.information(parent, tr(title), tr(text), *args, **kwargs)

        @staticmethod
        def warning(parent, title, text, *args, **kwargs):
            return RealMsgBox.warning(parent, tr(title), tr(text), *args, **kwargs)

        @staticmethod
        def question(parent, title, text, *args, **kwargs):
            return RealMsgBox.question(parent, tr(title), tr(text), *args, **kwargs)

    pet.QMessageBox = I18nMessageBox

    RealFileDialog = pet.QFileDialog

    class I18nFileDialog(RealFileDialog):
        @staticmethod
        def getSaveFileName(parent=None, caption="", *args, **kwargs):
            return RealFileDialog.getSaveFileName(parent, tr(caption), *args, **kwargs)

        @staticmethod
        def getOpenFileName(parent=None, caption="", *args, **kwargs):
            return RealFileDialog.getOpenFileName(parent, tr(caption), *args, **kwargs)

    pet.QFileDialog = I18nFileDialog

    orig_show_msg = pet.SpeechBubble.show_message
    pet.SpeechBubble.show_message = lambda self, text, duration_ms=6500: orig_show_msg(self, tr(text), duration_ms)

    orig_append_line = pet.ChatDialog.append_line
    pet.ChatDialog.append_line = lambda self, speaker, text, color="#E5E7EB": orig_append_line(
        self, tr(speaker), tr(text), color
    )

    orig_stt_status = pet.SettingsDialog._update_stt_model_status

    def patched_stt_status(self):
        orig_stt_status(self)
        self.stt_model_status.setText(tr(self.stt_model_status.text()))
        self.stt_dl_btn.setText(tr(self.stt_dl_btn.text()))

    pet.SettingsDialog._update_stt_model_status = patched_stt_status

    orig_start_dl = pet.SettingsDialog.start_download_stt_models

    def patched_start_dl(self):
        orig_start_dl(self)
        self.stt_model_status.setText(tr(self.stt_model_status.text()))
        if getattr(self, "_downloader", None) is not None:
            self._downloader.progress_signal.connect(lambda s: self.stt_model_status.setText(tr(s)))

    pet.SettingsDialog.start_download_stt_models = patched_start_dl

    # 4. Qt 全局介面攔截器（零效能負擔：僅於視窗／選單打開時翻譯）
    def translate_menu(menu: QMenu):
        t = menu.title()
        nt = tr(t)
        if nt != t:
            menu.setTitle(nt)
        for act in menu.actions():
            at = act.text()
            nat = tr(at)
            if nat != at:
                act.setText(nat)
            sub = act.menu()
            if sub is not None:
                translate_menu(sub)

    def translate_widget_tree(root: QWidget):
        wt = root.windowTitle()
        nwt = tr(wt)
        if nwt != wt:
            root.setWindowTitle(nwt)
        for w in [root] + root.findChildren(QWidget):
            tt = w.toolTip()
            if tt:
                ntt = tr(tt)
                if ntt != tt:
                    w.setToolTip(ntt)
            if isinstance(w, QLabel):
                t = w.text()
                nt = tr(t)
                if nt != t:
                    w.setText(nt)
            elif isinstance(w, QAbstractButton):
                t = w.text()
                nt = tr(t)
                if nt != t:
                    w.setText(nt)
            elif isinstance(w, QTabWidget):
                for i in range(w.count()):
                    t = w.tabText(i)
                    nt = tr(t)
                    if nt != t:
                        w.setTabText(i, nt)
            elif isinstance(w, QSpinBox):
                s = w.suffix()
                ns = tr(s)
                if ns != s:
                    w.setSuffix(ns)
            elif isinstance(w, (QLineEdit, QTextEdit)):
                ph = w.placeholderText()
                if ph:
                    nph = tr(ph)
                    if nph != ph:
                        w.setPlaceholderText(nph)
            elif isinstance(w, QComboBox):
                for i in range(w.count()):
                    t = w.itemText(i)
                    nt = tr(t)
                    if nt != t:
                        w.setItemText(i, nt)

    class I18nEventFilter(QObject):
        def eventFilter(self, obj, event):
            et = event.type()
            if et == QEvent.Show:
                if isinstance(obj, QMenu):
                    translate_menu(obj)
                elif isinstance(obj, QWidget):
                    translate_widget_tree(obj)
            elif et == QEvent.WindowTitleChange and isinstance(obj, QWidget):
                wt = obj.windowTitle()
                nwt = tr(wt)
                if nwt != wt:
                    obj.setWindowTitle(nwt)
            return False

    # 5. 啟動主程式（同 pet.main() 流程）
    cfg = pet.load_config()
    threads = str(int(cfg.get("tts_cpu_threads", 4)))
    os.environ.setdefault("OMP_NUM_THREADS", threads)
    os.environ.setdefault("ORT_NUM_THREADS", threads)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    i18n_filter = I18nEventFilter(app)
    app.installEventFilter(i18n_filter)

    pet_win = pet.FatFishPet()
    app.aboutToQuit.connect(pet_win.tts.shutdown)
    app.aboutToQuit.connect(pet_win.stt.shutdown)
    sys.exit(app.exec())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(BASE_DIR / "pet_error.log", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())