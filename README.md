# Einward
Local multi-agent intelligence for Windows. **0.2.0 beta — experimental, not production-certified.**

Seven teams: Developer, Research, Business, Creator, Auditor, Data and Universal. Each mission uses planning, specialist, review and delivery stages through local Ollama. Includes deterministic CSV/JSON analysis, Python syntax checks and Markdown/artifact exports. Model output is not guaranteed correct; review before relying on it.

## Windows
Install and start [Ollama](https://ollama.com/download/windows), then download a compatible local model (for example `ollama pull qwen3:1.7b`). Extract the complete release ZIP to a writable folder and run `Einward.exe`. Open http://127.0.0.1:8765. Internet is needed for model downloads; inference is local. Models are not bundled. The executable is unsigned.

## Development
Python 3.11: `python einward.py`. Run `python -m unittest -v`. Build on Windows using `python -m pip install -r build-requirements.txt` followed by `python -m PyInstaller --noconfirm --onedir --name Einward --add-data "index.html;." einward.py`.

## Limitations
Sequential agents, no unrestricted tool execution, no encryption at rest, and no custom virtual-memory/35B support yet. Hardware and quality validation are ongoing. Data stays in local workspace, missions and deliveries folders; do not commit those folders.

Source is publicly viewable; no open-source license has been granted. Copyright reserved pending the owner's licensing decision.
