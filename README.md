# Einward 0.5.0 beta
Native Windows local multi-agent application. Seven teams. No browser UI or paid inference API.
## Install
Use EinwardSetup.exe (unsigned, per-user installer), or extract the complete portable ZIP and open Einward.exe. Install/start Ollama separately. Download a local model in the app. Python is bundled; no models are distributed. New packaged versions store user data in %LOCALAPPDATA%\Einward\data, separate from binaries. Previous beta data is not automatically migrated. Back up old data before moving it.
## Verification
Developer supports optional JSON arithmetic test cases for one simple Python function, using a restricted AST interpreter (not exec/eval, not a general sandbox). It rejects imports, arbitrary calls, loops, attributes, decorators and unsupported expressions. Checks do not certify general semantic quality. Human review remains required.
## Memory
GGUF preflight and bounded mmap benchmark. On one Ryzen 5 5500 / RX 580 / 16 GB desktop, Qwen 1.7B finished two single-prompt CLI trials (0 and 99 requested GPU layers). The latter is not independent proof of GPU placement. No 35B runtime validation or custom paging yet. No OS pagefile changes.
## Development
Python 3.11 + Tk. Run python -m unittest -v and python desktop.py. Use build-requirements.txt for PyInstaller. See build_release.ps1 for packaging. benchmark_mmap.py requires an existing compatible llama.cpp executable and GGUF, uses a RAM guard and does not install them.
## Limitations and rights
Beta only. No model distribution, general arbitrary-code execution, code signing, payment, SLA or third-party hardware certification. Model output may hallucinate. Files stored locally without encryption. Publicly viewable source; copyright reserved, no open-source license granted pending owner's decision.
