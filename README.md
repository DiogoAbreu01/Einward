# Einward Desktop

Native Windows application for local multi-agent intelligence. **0.4.1 beta — experimental, not commercial-certified.** Seven teams, four sequential roles and an optional bounded repair. No browser UI, no paid inference API. Local Ollama models; deterministic CSV/JSON/Python evidence, explicit literal acceptance checks, local history, artifact export and interrupted-session recovery.

## Windows quick start
Download the complete ZIP from Releases, extract into a writable folder, install/start [Ollama](https://ollama.com/download/windows), and double-click `Einward.exe`. Use Gerenciar modelos to download a model from the catalog. Downloads require internet and disk space; inference uses local models. Python is bundled, models are not. The executable is unsigned.

## Memory
Conservative RAM admission and model recommendation, context profiles, resident-model reuse, GGUF header and file-size preflight. The GGUF planner does not load models, extend RAM, alter page files or guarantee performance. Experimental 35B offloading is not validated. Do not bypass guards.

## Development
Python 3.11 with Tk: `python desktop.py`. Tests: `python -m unittest -v`. Synthetic live benchmark (requires installed Qwen 2B and generates test files): `python validate_v04.py`. Build: `python -m pip install -r build-requirements.txt`, then `python -m PyInstaller --noconfirm --onedir --windowed --name Einward desktop.py`.

## Limitations
Literal checks and syntax checks are not semantic correctness. Model review can hallucinate. Computed evidence is available separately from model text. Generated code is never executed. Local files are not encrypted. Model download and hardware compatibility need wider testing. No commercial warranty, support SLA or model redistribution. Source is publicly viewable; no open-source license is granted; copyright reserved pending owner's licensing decision.
