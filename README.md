# Einward
Native Windows desktop application for local multi-agent intelligence. **0.3.0 beta — experimental.** No browser, web UI server, or paid inference API. Seven teams, four sequential roles each; local Ollama models, deterministic CSV/JSON analysis, Python static syntax checks, local history, file import and artifact export.

## Windows
Download the complete ZIP from Releases, extract into a writable folder, install/start [Ollama](https://ollama.com/download/windows), and download a local model, e.g. `ollama pull qwen3:1.7b`. Double-click `Einward.exe`. Python installation is not required for the packaged app. The executable is unsigned. Models are not bundled.

## Development
Python 3.11 with Tk: `python desktop.py`. Run `python -m unittest -v`. Build on Windows with `python -m pip install -r build-requirements.txt`, then `python -m PyInstaller --noconfirm --onedir --windowed --name Einward desktop.py`.

## Limitations
Beta quality; agent review is not independent proof. No generated-code execution, custom LLM paging or 35B support yet. No encryption at rest. Workspace, missions and deliveries are local. Do not commit these folders. Hardware and team quality validation are ongoing.

Source is publicly viewable; no open-source license is granted. Copyright reserved pending owner's licensing decision.
