# 🔍 AI Free Image & Video Generator Research Agent

A local-first, autonomous AI research agent designed to perform live internet searches, discover candidate AI tools for **FREE image and video generation**, rigorously verify pricing claims against official source documents, score models/platforms using a transparent 110-point scoring algorithm, and produce ranked CLI & HTML/JSON reports.

---

## 🌟 Key Features

- **Autonomous Live Web Research**: Uses live DuckDuckGo web search to find newly released AI media tools, pricing changes, and documentation.
- **Strict Free Pricing Classification**: Distinguishes between:
  - 🟢 **Completely Free**: Unlimited open-source or local execution with no payment required.
  - 🔵 **Free Tier**: Recurring daily/monthly free generation credits without subscription.
  - 🟡 **Free Trial**: Non-renewable trial credits.
  - 🔴 **Requires Credit Card**: Payment method mandatory for access.
  - ⚠️ **Needs Verification**: Flagged when source data is contradictory.
- **Evidence & Verification System**: Extracts verbatim quotes from official pricing pages, GitHub repos, and Hugging Face model pages, recording the verification timestamp (`Last Verified: YYYY-MM-DD`).
- **Transparent 110-Point Scoring Engine**: Evaluates free cost, model quality, daily limits, credit card requirement, watermarks, speed, resolution, commercial rights, open-source status, API availability, and fresh verification date (normalized to 100).
- **Model vs. Platform Separation**: Distinguishes underlying models (e.g. *Flux.1*, *SDXL*, *CogVideoX*, *HunyuanVideo*) from hosting platforms (e.g. *Leonardo.ai*, *SeaArt*, *AUTOMATIC1111*, *Microsoft Designer*).
- **Natural Language Query Parser**: Parses prompts like *"I want to create cinematic AI videos for free without a credit card and preferably without a watermark"* into structured research criteria.
- **SQLite Database Caching**: Persists verified tools and search cache in `data/media_tools.db` with `--refresh` support.
- **Multi-Format Export**: Generates reports in terminal (Rich CLI), HTML (`reports/report.html`), or JSON (`reports/report.json`).

---

## 🚀 Quick Start

### 1. Installation

Requires Python 3.11+.

```bash
git clone https://github.com/your-repo/ai-media-finder.git
cd ai-media-finder

pip install -r requirements.txt
```

### 2. Usage Examples

#### Interactive Wizard Mode
Launch the wizard to answer tailored questions:

```bash
python ai_media_finder.py
```

#### Natural Language Prompts
Run direct natural language queries:

```bash
python ai_media_finder.py "Find free AI video generators with no credit card required"
```

```bash
python ai_media_finder.py "I have a weak laptop. Find an AI image generator that I can use for free online."
```

#### Command Line Flags

- **Search Image Generators:**
  ```bash
  python ai_media_finder.py --images
  ```

- **Search Video Generators:**
  ```bash
  python ai_media_finder.py --videos
  ```

- **Search Local / Open-Source Tools:**
  ```bash
  python ai_media_finder.py --local
  ```

- **Force Live Re-verification (Refresh Cache):**
  ```bash
  python ai_media_finder.py --both --refresh
  ```

- **Export HTML & JSON Reports:**
  ```bash
  python ai_media_finder.py --both --export reports/report.html
  python ai_media_finder.py --both --export reports/report.json
  ```

---

## 📊 Scoring Breakdown (110 Points Normalized to 100)

| Criterion | Max Score | Description |
| :--- | :---: | :--- |
| **Free Cost** | 0–25 | Completely free (25), Free tier (20), Free trial (10), Requires Card (5) |
| **Quality** | 0–20 | Model capabilities (Flux, SDXL, Hunyuan, Hailuo, Leonardo) |
| **Free Limits** | 0–15 | Unlimited (15), High daily allocation (12), Moderate (8), Restricted (5) |
| **No Credit Card** | 0–10 | No card required (10), Card required (0) |
| **No Watermark** | 0–10 | Watermark free (10), Watermark present (3) |
| **Generation Speed** | 0–5 | Local GPU execution / Fast cloud queue |
| **Resolution** | 0–5 | 1080p / 4K (5), Standard HD (4) |
| **Commercial Rights**| 0–5 | Commercial rights included on free tier (5), Personal only (0) |
| **Open Source / Local**| 0–5 | Open-weights / local execution (5), Cloud platform (0) |
| **API Availability** | 0–5 | API access supported (3–5) |
| **Fresh Verification** | 0–5 | Verified within last 30–90 days |

---

## 🏗️ Architecture Overview

```text
User Input / Natural Language Prompt / CLI Flags
           │
           ▼
    Natural Language Parser (src/natural_language.py)
           │
           ▼
    Research Planner & Search Engine (src/search.py)
           │
           ▼
    Web Crawling & Pricing Extraction (src/extraction.py)
           │
           ▼
    Evidence Verification & Classification (src/verification.py)
           │
           ▼
    SQLite DB Caching (src/database.py)
           │
           ▼
    110-Point Scoring Engine (src/scoring.py)
           │
           ▼
    Ranking & Recommendations Engine (src/ranking.py & src/recommendations.py)
           │
           ▼
    Rich CLI Output / HTML & JSON Exporters (src/exporters.py)
```

---

## 🛡️ Security & Privacy

- Operates 100% locally.
- Does **NOT** require paid OpenAI/LLM API keys to run.
- Performs pure static HTML extraction (no JavaScript execution, no shell execution, no unsafe remote code).

---

## 📄 License

MIT License.
