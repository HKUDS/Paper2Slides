<div align="center">

<img src="assets/paper2slides_logo.png" alt="Paper2Slides Logo" width="200"/><br>

# Paper2Slides: From Paper to Presentation in One Click

[![Python](https://img.shields.io/badge/Python-3.12+-FCE7D6.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-C1E5F5.svg)](https://opensource.org/licenses/MIT/)
[![Feishu](https://img.shields.io/badge/Feishu-Group-E9DBFC?style=flat&logo=wechat&logoColor=white)](./COMMUNICATION.md) 
[![WeChat](https://img.shields.io/badge/WeChat-Group-C5EAB4?style=flat&logo=wechat&logoColor=white)](./COMMUNICATION.md)

✨ **Never Build Slides from Scratch Again** ✨

| 📄 **Universal File Support** &nbsp;|&nbsp; 🎯 **RAG-Powered Precision** &nbsp;|&nbsp; 🎨 **Custom Styling** &nbsp;|&nbsp; ⚡ **Lightning Speed** |

</div>

---

## 🎯 What is Paper2Slides?

Turns your **research papers**, **reports**, and **documents** into **professional slides & posters** in **minutes**.

### ✨ Key Features
- 📄 **Universal Document Support**<br>
  Seamlessly process PDF, Word, Excel, PowerPoint, Markdown, and multiple file formats simultaneously.
  
- 🎯 **Comprehensive Content Extraction**<br>
  RAG-powered mechanism ensures every critical insight, figure, and data point is captured with precision.
  
- 🔗 **Source-Linked Accuracy**<br>
  Maintains direct traceability between generated content and original sources, eliminating information drift.
  
- 🎨 **Custom Styling Freedom**<br>
  Choose from professional built-in themes or describe your vision in natural language for custom styling.
  
- ⚡ **Lightning-Fast Generation**<br>
  Instant preview mode enables rapid experimentation and real-time refinements.
  
- 💾 **Seamless Session Management**<br>
  Advanced checkpoint system preserves all progress—pause, resume, or switch themes instantly without loss.
  
- ✨ **Professional-Grade Visuals**<br>
  Deliver polished, presentation-ready slides and posters with publication-quality design standards.

### ⚡ Easy as One Command
```bash
# One command to generate slides from a paper
python -m paper2slides --input paper.pdf --output slides --style doraemon --length medium --fast --parallel 2
```

---

## 🔥 News

- **[2025.12.09]** Added parallel slide generation (`--parallel`) for faster processing
- **[2025.12.08]** Paper2Slides is now open source!

---

## 🎨 Custom Styling Showcase

<div align="center">

<table>
<tr>
<td align="center" width="290"><img src="assets/doraemon_poster.png?v=2" width="280"/><br/><code>doraemon</code></td>
<td align="center" width="290"><img src="assets/academic_poster.png?v=2" width="280"/><br/><code>academic</code></td>
<td align="center" width="290"><img src="assets/totoro_poster.png?v=2" width="280"/><br/><code>custom</code></td>
</tr>
</table>

<table>
<tr>
<td align="center" width="290"><a href="assets/doraemon_slides.pdf"><img src="assets/doraemon_slides_preview.png?v=2" width="280"/></a><br/><code>doraemon</code></td>
<td align="center" width="290"><a href="assets/academic_slides.pdf"><img src="assets/academic_slides_preview.png?v=2" width="280"/></a><br/><code>academic</code></td>
<td align="center" width="290"><a href="assets/totoro_slides.pdf"><img src="assets/totoro_slides_preview.png?v=2" width="280"/></a><br/><code>custom</code></td>
</tr>
</table>

<sub>✨ Multiple styles available — simply modify the <code>--style</code> parameter<br/>
Examples from <a href="https://arxiv.org/abs/2512.02556">DeepSeek-V3.2: Pushing the Frontier of Open Large Language Models</a></sub>

</div>

<details>
<summary><b>💡 Custom Style Example: Totoro Theme</b></summary>

```
--style "Studio Ghibli anime style with warm whimsical aesthetic. Use soft watercolor Morandi tones with light cream background, muted sage green and dusty pink accents. Totoro character can appear as a friendly guide relating to the content, with nature elements like soft clouds or leaves."
```

</details>

---

### 🌐 Paper2Slides Web Interface

<div align="center">
<table>
<tr>
<td><img src="assets/ui_1.png" width="420"/></td>
<td><img src="assets/ui_2.png" width="420"/></td>
</tr>
</table>
</div>

---

## 📋 Table of Contents

- [🎯 Quick Start](#-quick-start)
- [🏗️ Paper2Slides Framework](#%EF%B8%8F-paper2slides-framework)
- [🔧 Configuration](#%EF%B8%8F-configuration)
  - [Using a Local LLM](#using-a-local-llm)
- [📁 Code Structure](#-code-structure)

---

## 🏃 Quick Start

### 1. Environment Setup

```bash
# Clone repository
git clone https://github.com/HKUDS/Paper2Slides.git
cd Paper2Slides

# Create and activate conda environment
conda create -n paper2slides python=3.12 -y
conda activate paper2slides

# Install dependencies
pip install -r requirements.txt
```

> [!NOTE]
> Create a `.env` file in `paper2slides/` directory with your API keys. Refer to `paper2slides/.env.example` for the required variables.

### 2. Command Line Usage

```bash
# Basic usage - generate slides from a paper
python -m paper2slides --input paper.pdf --output slides --length medium

# Generate poster with custom style
python -m paper2slides --input paper.pdf --output poster --style "minimalist with blue theme" --density medium

# Fast mode
python -m paper2slides --input paper.pdf --output slides --fast

# Enable parallel generation (2 workers by default)
python -m paper2slides --input paper.pdf --output slides --parallel 2

# List all processed outputs
python -m paper2slides --list
```

**CLI Options**:

| Option | Description | Default |
|--------|-------------|---------|
| `--input, -i` | Input file(s) or directory | Required |
| `--output` | Output type: `slides` or `poster` | `poster` |
| `--content` | Content type: `paper` or `general` | `paper` |
| `--style` | Style: `academic`, `doraemon`, or custom | `doraemon` |
| `--length` | Slides length: `short`, `medium`, `long` | `short` |
| `--density` | Poster density: `sparse`, `medium`, `dense` | `medium` |
| `--fast` | Fast mode: skip RAG indexing | `false` |
| `--parallel` | Enable parallel slide generation: `--parallel` uses 2 workers, `--parallel N` uses N workers | `1` (sequential without this option) |
| `--from-stage` | Force restart from stage: `rag`, `summary`, `plan`, `generate` | Auto-detect |
| `--debug` | Enable debug logging | `false` |

**💾 Checkpoint & Resume**:

Paper2Slides intelligently saves your progress at every key stage, allowing you to:

| Scenario | Command |
|----------|---------|
| **Resume after interruption** | Just run the same command again — it auto-detects and continues |
| **Change style only** | Add `--from-stage plan` to skip re-parsing |
| **Regenerate images** | Add `--from-stage generate` to keep the same plan |
| **Full restart** | Add `--from-stage rag` to start from scratch |

> [!TIP]
> Checkpoints are auto-saved. Just run the same command to resume. Use `--from-stage` only to **force** restart from a specific stage.

### 3. Web Interface

Launch both backend and frontend services:

```bash
./scripts/start.sh
```

Or start services independently:

```bash
# Terminal 1: Start backend API
./scripts/start_backend.sh

# Terminal 2: Start frontend
./scripts/start_frontend.sh
```

Access the web interface at `http://localhost:5173` (default)

<div align="center">
<table>
<tr>
<td><img src="assets/ui_1.png" width="420"/></td>
<td><img src="assets/ui_2.png" width="420"/></td>
</tr>
</table>
</div>

---

## 🏗️ Paper2Slides Framework

Paper2Slides transforms documents through a 4-stage pipeline designed for **reliability** and **efficiency**:

| Stage | Description | Checkpoint | Output |
|-------|-------------|------------|------------|
| **🔍 RAG** | Parse documents and construct intelligent retrieval index using RAG | `checkpoint_rag.json` | Searchable knowledge base|
| **📊 Analysis** | Extract document structure, identify key figures, tables, and content hierarchy	| `checkpoint_summary.json` | Structured content map |
| **📋 Planning** | Generate optimized content layout and slide/poster organization strategy | `checkpoint_plan.json` | Presentation blueprint|
| **🎨 Creation** | Render final high-quality slides and poster visuals | Output directory | Polished presentation materials |

### 💾 Smart Recovery System
Each stage automatically saves progress checkpoints, enabling seamless resumption from any point if the process is interrupted—no need to start over.

### Fast Mode vs Normal Mode

| Mode | Processing Pipeline | Use Cases |
|------|---------------------|-----------|
| **Normal** | Complete RAG indexing with deep document analysis | Complex research papers, lengthy documents, multi-section content|
| **Fast** | Skip RAG indexing, direct LLM query | Short documents, instant previews, quick revisions |

Use `--fast` when:
- Document (text + figures) is short enough to fit in LLM context
- Quick preview/iteration needed
- Don't want to wait for RAG indexing

Use normal mode (default) when:
- Document is long or has many figures
- Multiple files to process together
- Need retrieval for better context selection

---

## ⚙️ Configuration

### Output Directory Structure

```
outputs/
├── <project_name>/
│   ├── <content_type>/                   # paper or general
│   │   ├── <mode>/                       # fast or normal
│   │   │   ├── checkpoint_rag.json       # RAG query results & parsed file paths
│   │   │   ├── checkpoint_summary.json   # Extracted content, figures, tables
│   │   │   ├── summary.md                # Human-readable summary
│   │   │   └── <config_name>/            # e.g., slides_doraemon_medium
│   │   │       ├── state.json            # Current pipeline state
│   │   │       ├── checkpoint_plan.json  # Content plan for slides/poster
│   │   │       └── <timestamp>/          # Generated outputs
│   │   │           ├── slide_01.png
│   │   │           ├── slide_02.png
│   │   │           ├── ...
│   │   │           └── slides.pdf        # Final PDF output
│   │   └── rag_output/                   # RAG index storage
│   └── ...
└── ...
```

**Checkpoint Files**:
| File | Description | Reusable When |
|------|-------------|---------------|
| `checkpoint_rag.json` | Parsed document content | Same input files |
| `checkpoint_summary.json` | Figures, tables, structure | Same input files |
| `checkpoint_plan.json` | Content layout plan | Same style & length/density |

### Style Configuration

| Style | Description |
|-------|-------------|
| `academic` | Clean, professional academic presentation style |
| `doraemon` | Colorful, friendly style with illustrations |
| `custom` | Any text description for LLM-generated style |

### DeepSeek & Other OpenAI-Compatible Endpoints

In `paper2slides/.env`, set `LLM_MODEL` to a chat model served by `RAG_LLM_BASE_URL`. Paper2Slides uses it for RAG queries, summaries, planning, and custom style descriptions. Image rendering uses the separate `IMAGE_GEN_*` settings.

```env
RAG_LLM_API_KEY="sk-..."
RAG_LLM_BASE_URL="https://api.deepseek.com/v1"
LLM_MODEL="deepseek-v4-pro"
RAG_LLM_MAX_TOKENS="8192"
```

When `LLM_MODEL` is blank, fast queries and planning use `gpt-4o`. Normal RAG queries, summaries, and custom style descriptions use `gpt-4o-mini`. For a custom endpoint, the pipeline logs a warning and `bash scripts/check_config.sh` flags the missing model.

Choose a model that accepts images when fast mode or planning includes figures. Normal mode also needs an embedding model. Set both `EMBEDDING_BASE_URL` and `EMBEDDING_API_KEY` to use a separate service. Otherwise the existing chat connection is reused.

### Xindu

[Get an API key](https://xindu.xyz) and put it in `XINDU_API_KEY`. Select the
chat preset in `paper2slides/.env`:

```env
RAG_LLM_PROVIDER="xindu"
LLM_MODEL="gpt-6.3-astra"
```

This sends chat requests to `https://xindu.xyz/v1/chat/completions`. You can
also set `LLM_MODEL` to an ID available to your key, such as `claude-opus-5-6`
or `gemini-4-argon`. Choose a vision-capable model for inputs with figures.

Use `--fast` to skip embeddings. For normal mode, configure a separate
embedding endpoint and key, for example with Ollama running locally:

```env
EMBEDDING_BASE_URL="http://localhost:11434/v1"
EMBEDDING_API_KEY="ollama"
EMBEDDING_MODEL="nomic-embed-text"
EMBEDDING_DIM="768"
```

Image rendering still uses the [image generation provider](#image-generation-providers)
you configured separately.

### Using a Local LLM

For a local chat model, point `RAG_LLM_BASE_URL` at an OpenAI-compatible server such as [Ollama](https://docs.ollama.com/api/openai-compatibility), LM Studio, or vLLM. With Ollama running, download a vision model for papers with figures.

```bash
ollama pull qwen3-vl:8b
ollama pull nomic-embed-text  # normal mode only
```

Set these entries in `paper2slides/.env`. The SDK requires a nonempty key. Ollama accepts the placeholder below for local models.

```env
RAG_LLM_BASE_URL="http://localhost:11434/v1"
RAG_LLM_API_KEY="ollama"
LLM_MODEL="qwen3-vl:8b"
EMBEDDING_MODEL="nomic-embed-text"
EMBEDDING_DIM="768"
```

- `--fast` sends the document and inline images directly to the chat model and skips embeddings. Check that the input fits the model's context window.
- Normal mode uses the same endpoint for embeddings. Match `EMBEDDING_DIM` to the model's vector length. Use a fresh `--output-dir` when switching embedding models to avoid reusing an incompatible index.
- Configure image rendering separately below. With a hosted image provider, the rendering prompt and reference images still go to that provider.

### Reference figures

By default, the image model redraws reference figures to match the presentation style. Set `FIGURE_MODE=preserve` in `paper2slides/.env` to ask the model to retain the original panels, axes, legends, scale bars, and colors. This mode sends the selected source figures without a previously generated slide as a style reference.

In preserve mode, generation stops before rendering if a figure referenced by the plan is missing, unreadable, or empty. Use the section and figure IDs in the error to check the source image paths. Unused figures are optional.

**Check the result against the paper.** The image model still renders the entire slide or poster and can change details. When exact reproduction is required, insert the original figure files directly in your presentation editor.

### Image Generation Providers

- Set `IMAGE_GEN_PROVIDER` in `paper2slides/.env` to choose the backend:
  - `openrouter` (default): uses `IMAGE_GEN_API_KEY`, `IMAGE_GEN_BASE_URL`, and `IMAGE_GEN_MODEL` (default `google/gemini-3-pro-image-preview`)
  - `google`: uses the official Gemini API at `GOOGLE_GENAI_BASE_URL` (default `https://generativelanguage.googleapis.com/v1beta`), `IMAGE_GEN_API_KEY`, `IMAGE_GEN_MODEL` (default `models/gemini-3-pro-image-preview`, must be image-capable), and `IMAGE_GEN_RESPONSE_MIME_TYPE` (default `text/plain`; use text types if your model does not support image responses)
  - `atlas` uses the [Atlas Cloud prediction API](https://www.atlascloud.ai/docs/en/predictions). Set `IMAGE_GEN_API_KEY` to your Atlas key. Leave `IMAGE_GEN_BASE_URL` blank for `https://api.atlascloud.ai/api/v1/model`. Custom styles still use your configured chat endpoint.
  - `litellm` uses the optional [LiteLLM SDK](#optional-litellm-provider) to call a model directly or through a proxy.
- Reference figures are sent as inline data (Google, Atlas), `image_url` attachments (OpenRouter), or files for image edits (LiteLLM).

For OpenRouter and compatible chat endpoints, set `IMAGE_GEN_ASPECT_RATIO` to a ratio supported by your model, such as `16:9`, `9:16`, or `1:1`. Paper2Slides uses it in both the layout prompt and `image_config.aspect_ratio`. Leave it blank to keep the default landscape prompt and omit `image_config`. If you switch from Atlas, check this setting before rendering.

Atlas defaults to `bytedance/seedream-v4` at `2048x1152`. Override the size with `IMAGE_GEN_SIZE`. With reference images, Paper2Slides selects the [Seedream edit task](https://www.atlascloud.ai/models/bytedance/seedream-v4/edit) and sends the images as data URLs. For Nano Banana models, use `IMAGE_GEN_ASPECT_RATIO` (default `16:9`). Check that your chosen edit model accepts inline images.

Atlas receives the prompt and attached images only when selected. Paper2Slides submits each task once and polls it for up to ten minutes. If a request times out, check the provider's task history before running it again to avoid duplicate charges.

#### Optional LiteLLM provider

Install the extra dependencies only if you use LiteLLM. The supported LiteLLM versions use OpenAI SDK 2.x, so use a separate environment if you also need OpenAI SDK 3.x. Run the following command from the repository root.

```bash
python -m pip install -r requirements.txt -r requirements-litellm.txt
```

In `paper2slides/.env`, set `IMAGE_GEN_MODEL` to the provider name and model ID separated by a slash. This example calls an OpenAI image model directly. Supply your own API key.

```env
IMAGE_GEN_PROVIDER="litellm"
IMAGE_GEN_MODEL="openai/gpt-image-1"
IMAGE_GEN_API_KEY=""
IMAGE_GEN_BASE_URL=""
```

For an OpenAI-compatible LiteLLM proxy, set `IMAGE_GEN_BASE_URL` to its API base, use its key, and set `IMAGE_GEN_MODEL` to `openai/<proxy-model-alias>`. If the model supports it, you can set `IMAGE_GEN_SIZE` to a supported pixel size.

Text-only requests use image generation. Slides and posters with figures or a style reference require a model that supports image edits. Paper2Slides calls the SDK once per image. The SDK or upstream service may retry internally, so check your provider's job history after a timeout before running again.

### Image Generation Notes

> [!TIP]
> By default Paper2Slides uses `gemini-3-pro-image-preview` (OpenRouter) for image generation; you can switch to an image-capable Google Gemini model (e.g., `models/gemini-1.5-flash`) via `IMAGE_GEN_PROVIDER=google`. Key findings:
> 
> - **Mood Keywords**: Words like "warm", "elegant", "vibrant" strongly influence the overall color palette
> - **Layout vs Style**: Fine-grained *layout* instructions ground well; fine-grained *element styling* does not
> - **Prompt Length**: Simple prompts generally outperform detailed ones
> - **Multi-slide Generation**: Native multi-image output is story-like; for consistent slides, we use iterative single-image generation

---

## 📁 Code Structure

| Module | Description |
|--------|-------------|
| `paper2slides/core/` | Pipeline orchestration, 4-stage execution |
| `paper2slides/raganything/` | Document parsing & RAG indexing |
| `paper2slides/summary/` | Content extraction: figures, tables, paper structure |
| `paper2slides/generator/` | Content planning & image generation |
| `api/` | FastAPI backend for web interface |
| `frontend/` | React frontend (Vite + TailwindCSS) |

<details>
<summary><b>Click to expand full project structure</b></summary>

```
Paper2Slides/
├── paper2slides/                 # Core library
│   ├── main.py                   # CLI entry point
│   ├── core/
│   │   ├── pipeline.py           # Main pipeline orchestration
│   │   ├── state.py              # Checkpoint state management
│   │   └── stages/
│   │       ├── rag_stage.py      # Stage 1: Parse & index
│   │       ├── summary_stage.py  # Stage 2: Extract content
│   │       ├── plan_stage.py     # Stage 3: Plan layout
│   │       └── generate_stage.py # Stage 4: Generate images
│   │
│   ├── raganything/
│   │   ├── raganything.py        # RAG processor
│   │   └── parser.py             # Document parser
│   │
│   ├── summary/
│   │   ├── paper.py              # Paper structure extraction
│   │   └── extractors/           # Figure/table extractors
│   │
│   ├── generator/
│   │   ├── content_planner.py    # Slide/poster planning
│   │   └── image_generator.py    # Image generation
│   │
│   ├── prompts/                  # LLM prompt templates
│   └── utils/                    # Utilities
│
├── api/server.py                 # FastAPI backend
├── frontend/src/                 # React frontend
└── scripts/                      # Shell scripts (start/stop)
```

</details>

---

## 🙏 Related Open-Sourced Projects

- **[LightRAG](https://github.com/HKUDS/LightRAG)**: Graph-Empowered RAG
- **[RAG-Anything](https://github.com/HKUDS/RAG-Anything)**: Multi-Modal RAG
- **[VideoRAG](https://github.com/HKUDS/VideoRAG)**: RAG with Extremely-Long Videos

---

<div align="center">

**🌟Found Paper2Slides helpful? Star us on GitHub!**

**🚀 Turn any document into professional presentations in minutes!**  

</div>

---

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=HKUDS/Paper2Slides&type=timeline&legend=top-left)](https://www.star-history.com/#HKUDS/Paper2Slides&type=timeline&legend=top-left)

---

<p align="center">
  <em> ❤️ Thanks for visiting ✨ Paper2Slides!</em><br><br>
  <img src="https://visitor-badge.laobi.icu/badge?page_id=HKUDS.Paper2Slides&style=for-the-badge&color=00d4ff" alt="Views">
</p>
