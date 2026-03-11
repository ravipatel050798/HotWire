# ⚡ HotWire — Universal AI Interface for macOS

<div align="center">

**Type a prompt in any app. Get AI magic. No switching windows.**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![macOS](https://img.shields.io/badge/macOS-12.0+-grey.svg)](https://www.apple.com/macos/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![OpenRouter](https://img.shields.io/badge/Powered%20by-OpenRouter-orange.svg)](https://openrouter.ai)

</div>

---

HotWire is a macOS background daemon that lets you invoke **7+ AI models** (GPT-4o, Claude, Gemini, Llama, Mistral, DeepSeek, Qwen) from **any application** — your browser, code editor, notes app, terminal, email client — anywhere you can type.

One API key. One command. Every app on your Mac becomes AI-powered.

## 🎬 How It Works

```
1. Type "hey gemini, explain this code" in ANY app
2. Press Enter
3. HotWire captures it, sends to AI, replaces your text with the response
```

That's it. No browser tabs. No copy-paste. No app switching.

## ✨ Features

### 🔧 Core Engine
| Feature | Description |
|---------|-------------|
| ⌨️ **Works Everywhere** | Any app that accepts text input |
| 🤖 **7+ AI Models** | GPT-4o, Claude, Gemini, Llama, Mistral, DeepSeek, Qwen |
| 🌐 **OpenRouter** | Single API key for all models |
| 🎯 **App-Aware** | Auto-detects active app and formats responses accordingly |
| ⚡ **Shortcuts** | `/fix`, `/sum`, `/code`, `/email`, `/screen`, `/search` |
| 🛡️ **3-Tier Safety** | Auto-execute, confirm, or double-confirm based on risk |
| 🧠 **10-Exchange Memory** | Remembers conversation context per app |
| 📋 **Clipboard History** | Ring buffer of last 20 clipboard items |
| 🔗 **Workflow Chains** | Multi-step automations from config |
| 💰 **Cost Tracker** | Token usage and cost estimates |
| 🔒 **Prompt Sanitization** | Auto-redacts API keys and passwords |
| 🐙 **Git Integration** | Summarize changes, auto-commit messages |

### 🚀 Game-Changer Features
| Feature | Description |
|---------|-------------|
| 📸 **Screenshot AI** | Capture screen → AI analyzes what's visible |
| 🎙️ **Voice Mode** | Say "Hey HotWire" → speak to AI hands-free |
| 🌐 **Auto-Translate** | 13 languages with Gujarati/Hindi/English priority |
| 📂 **File Analyzer** | Drop a PDF, image, or code file → AI reviews it |
| 🧠 **Learning Mode** | AI learns your writing style and matches your tone |
| 🔔 **Rich Notifications** | Unique macOS sounds per event type |

### 💣 Nuclear Features
| Feature | Description |
|---------|-------------|
| ⚔️ **AI Battle Mode** | Race 3 models simultaneously, pick the best answer |
| 🧲 **Clipboard Intel** | Copy an error → auto-fix. Copy a URL → auto-summary |
| 🐛 **Auto-Debug** | Paste any error → auto-detect language → auto-fix |
| 🌐 **Live Web Research** | Auto-searches the web for current info (DuckDuckGo) |

> **Battle Mode Intelligence:** When you say `hey ai, ...` (generic), all 3 models race. When you say `hey claude, ...` (specific), only that model responds. Smart routing.

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/ravipatel050798/HotWire.git
cd HotWire
pip3 install -r requirements.txt
```

### 2. Get Your API Key

1. Go to [openrouter.ai/keys](https://openrouter.ai/keys)
2. Create a free account and generate an API key
3. Run HotWire once to create the config:

```bash
python3 main.py   # Creates ~/.hotwire/config.yaml
```

4. Add your key:
```yaml
# ~/.hotwire/config.yaml
openrouter:
  api_key: "sk-or-v1-your-key-here"
```

### 3. Grant macOS Permissions

**System Settings → Privacy & Security:**
- ✅ **Accessibility** — to read/write text in other apps
- ✅ **Input Monitoring** — for global hotkey detection
- ✅ **Microphone** — for Voice Mode *(optional)*
- ✅ **Screen Recording** — for Screenshot AI *(optional)*

### 4. Start HotWire

```bash
python3 main.py
```

Or install the global command:
```bash
python3 install_shortcut.py
hotwire  # Now works from anywhere
```

## 📖 Usage

### AI Triggers (type in any app)

| Trigger | Model | Battle Mode? |
|---------|-------|-------------|
| `hey gpt, ...` | GPT-4o | ❌ Single |
| `hey claude, ...` | Claude Sonnet | ❌ Single |
| `hey gemini, ...` | Gemini Flash | ❌ Single |
| `hey llama, ...` | Llama 3.1 70B | ❌ Single |
| `hey mistral, ...` | Mistral Large | ❌ Single |
| `hey deepseek, ...` | DeepSeek Chat | ❌ Single |
| `hey qwen, ...` | Qwen 72B | ❌ Single |
| `hey ai, ...` | **All 3 race!** | ⚔️ **Battle** |
| `hey hotwire, ...` | Default (wakes from sleep) | Siri-like |

### Siri-Like Wake

Even when HotWire is sleeping, these always work:
```
hey hotwire, explain quantum computing    → auto-wakes + processes
hello hotwire, fix this code              → auto-wakes + processes
hey wire, help me                         → auto-wakes + processes  
hi hotwire                                → just wakes up
```

### 📸 Screenshot AI
```
hey ai, what's on my screen?
hey gemini, what's this error?
/screen explain what you see
```

### 📂 File Analysis
```
hey ai, analyze ~/Downloads/report.pdf
hey claude, review ~/code/main.py
hey gemini, summarize ~/Desktop/notes.txt
```

### 🌐 Live Web Research
```
hey ai, latest news on artificial intelligence
hey ai, current price of Bitcoin
/search python asyncio best practices
hey claude, look up the latest React version
```

### 🐛 Auto-Debug

Just paste any error — HotWire auto-detects it:
```
Traceback (most recent call last):
  File "main.py", line 42
ValueError: invalid literal for int()
```
→ Instant fix, no "hey ai" needed.

### 🎙️ Voice Mode

```yaml
# ~/.hotwire/config.yaml
voice_enabled: true
voice_tts_enabled: true
voice_tts_voice: "Samantha"
```
Say: **"Hey HotWire, explain decorators"**

### 🌐 Auto-Translate

```yaml
auto_translate: true
preferred_language: "gujarati"  # or hindi, spanish, french, etc.
```
All AI responses auto-translated. Supports 13 languages with Gujarati/Hindi/English priority.

### ⚡ Custom Shortcuts

| Shortcut | Action |
|----------|--------|
| `/fix ...` | Fix grammar/spelling |
| `/sum ...` | 3-bullet summary |
| `/code ...` | Generate code |
| `/email ...` | Professional email |
| `/translate ...` | Translate text |
| `/explain ...` | Simple explanation |
| `/screen ...` | Screenshot AI |
| `/search ...` | Web research |

### 📂 File & System Operations
```
hey ai, move all PDFs from Downloads to Documents
hey ai, organize my Downloads folder by file type
hey ai, open Calculator
hey ai, battery status
```

### 🐙 Git Integration
```
hey ai, summarize my git changes
hey ai, write a commit message
hey ai, show git status
```

### 🎮 Controls

| Command | What it does |
|---------|-------------|
| `hotwire` | Start HotWire |
| `stop hotwire` | Pause (type in any app) |
| `start hotwire` | Resume |
| `hey hotwire` | Wake from sleep (Siri-like) |
| `Ctrl+C` | Stop completely |

## ⚙️ Configuration

All features are configured in `~/.hotwire/config.yaml`:

```yaml
# Core
openrouter:
  api_key: "sk-or-v1-..."

# Features (all on by default)
battle_mode: true           # ⚔️ Race 3 models on generic queries
auto_debug: true            # 🐛 Auto-detect and fix errors
clipboard_intel: true       # 🧲 Background clipboard analysis
web_research: true          # 🌐 Auto-search for current info
learning_mode: true         # 🧠 Learn your writing style
notification_sounds: true   # 🔔 Distinct sounds per event

# Optional features
voice_enabled: false        # 🎙️ Voice mode (needs mic permission)
auto_translate: false       # 🌐 Auto-translate responses
preferred_language: "english"
screenshot_model: "google/gemini-2.0-flash-001"
```

## 🔔 Notification Sounds

| Event | Sound | When |
|-------|-------|------|
| 🧠 Thinking | Glass | AI is processing |
| ✅ Success | Hero | Response ready |
| ❌ Error | Basso | Something failed |
| 🎙️ Wake | Ping | Voice wake word |
| 📸 Screenshot | Tink | Screen captured |
| 🌐 Translate | Morse | Translating |
| 📂 File | Purr | File analyzed |

## 🛡️ Safety System

| Level | Actions | Confirmation |
|-------|---------|-------------|
| 🟢 Safe | Search, list, file info, open app | Auto-execute |
| 🟡 Caution | Move, copy, rename, organize | Confirm dialog |
| 🔴 Dangerous | Delete, shell commands | Double-confirm |

## 🧠 Architecture

```
hotwire_daemon.py          ← Main daemon (keystroke listener + AI pipeline)
├── ai_router.py           ← Routes prompts to OpenRouter models
├── ai_battle.py           ← Multi-model concurrent racing
├── auto_debug.py          ← Error detection & auto-fix
├── clipboard_intel.py     ← Background clipboard analysis
├── web_research.py        ← Live DuckDuckGo web search
├── screenshot_ai.py       ← Screen capture + vision AI
├── voice_engine.py        ← Wake word + speech-to-text
├── translator.py          ← 13-language detection + translation
├── file_analyzer.py       ← PDF/image/code/text analysis
├── style_learner.py       ← Writing style adaptation
├── rich_notify.py         ← macOS sounds + notifications
├── config.py              ← YAML config management
├── vector_memory.py       ← Semantic memory (local vector DB)
├── conversation_memory.py ← Per-app conversation context
├── intent_classifier.py   ← Prompt → intent classification
├── app_detector.py        ← Detect active application
├── response_formatter.py  ← Format AI responses per app
├── sanitizer.py           ← Redact sensitive data
├── cost_tracker.py        ← Token usage tracking
├── git_helper.py          ← Git operations
└── task_engine/           ← Local task execution
```

## 📦 Requirements

- **macOS 12.0+** (Monterey or later)
- **Python 3.9+**
- **OpenRouter API key** ([free tier available](https://openrouter.ai))

### Python Dependencies
```
openai          # OpenRouter API client
httpx           # Async HTTP
pyperclip       # Clipboard access
pyyaml          # Config parsing
pydantic        # Config validation
pyobjc-core     # macOS integration
pyobjc-framework-Cocoa
pyobjc-framework-Quartz
SpeechRecognition  # Voice mode (optional)
pyaudio            # Voice mode (optional)
pdfplumber         # PDF analysis (optional)
```

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

MIT License — built by **Ravi Patel**.

---

<div align="center">

**⚡ HotWire — Because switching to a browser to talk to AI is so 2023.**

</div>
