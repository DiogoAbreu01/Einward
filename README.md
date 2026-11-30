# Einward 0.10.0 beta
Native Windows local multi-agent application. Seven teams. No browser UI or paid inference API.
## Install
Use EinwardSetup.exe (unsigned, per-user installer), or extract the complete portable ZIP and open Einward.exe. Install/start Ollama separately, or explicitly choose a trusted compatible llama-server.exe and GGUF file using the experimental backend selector. Download a local model in the app. Python is bundled; no models are distributed. Packaged versions store data in %LOCALAPPDATA%\Einward\data. Previous portable beta data is not automatically migrated.
## Local tools
Attach source files, open Ferramentas autorizadas and enter a JSON array of operations or ask the local AI to suggest one. Suggestions are validated and shown for explicit authorization before execution. Each mission with a tool plan requires confirmation of the actual attached filenames and operations. The source index is zero-based. Only the selected attached files are used; a model cannot authorize or invoke arbitrary system commands.
- csv_select: source, columns (array of column names)
- csv_filter: source, column, comparison (eq/ne/gt/ge/lt/le), value (string)
- csv_group_sum: source, group, column
- json_keys: source (JSON object)
- text_lines: source (text)
Each object also includes op. Outputs are saved with hashes in mission artifacts. Operations have bounded sizes and basic CSV formula neutralization. This is an explicit tool allowlist, not a general-purpose OS sandbox.
## Role routing
With Ollama, select optional installed local models for each of the four roles. The application switches sequentially, requests unloading of the previous mission model, waits for Ollama to report it unloaded, and rechecks the RAM budget before loading the next one. Do not share the same Ollama instance with concurrent workloads when using this mode. The previous selected model can be unloaded even if another client used it. No cloud models. GGUF remains single-model per mission.
## Team memory
Use Memória to create, inspect, delete and select up to three local notes for the next mission. Notes are scoped to the selected team; the model does not automatically save or retrieve them. The next mission receives bounded excerpts only. The SQLite database and mission snapshots are local and unencrypted. Deleting a note does not delete snapshots in older missions.
## Verification
Developer now also supports opt-in Docker tests for general Python functions with JSON inputs and expected outputs. Requires Docker Desktop Linux engine, and the pinned official image (see docker_verifier.py; pull the exact digest separately). The container uses no network or host volumes, non-root user, read-only root, memory/CPU/PID limits and time/output limits. Explicit execution confirmation required. No container escape guarantee. Currently only enabled with Ollama in the GUI. Docker Desktop licensing must be evaluated by each commercial user.
Developer supports optional JSON arithmetic test cases for one simple Python function, using a restricted AST interpreter (not exec/eval). Human review remains required; model output may hallucinate. Research numerical checks are heuristic and cannot validate scientific methodology.
## Memory
GGUF header preflight and experimental bounded mmap benchmarks. The native app integrates an opt-in experimental llama.cpp backend with memory-mapped weights, an authenticated ephemeral loopback inference endpoint, cancellation and sampled RAM monitoring. External runtime and model are not bundled. A complete four-stage Qwen 4B mission passed on one PC. The GGUF directory analyzer identifies routed expert tensors and estimates their byte spans without loading weights. The expert_cache.py experiment reads real MoE tensor spans with a synthetic fixed-seed workload and a bounded host LRU byte-block cache; this is not expert routing, GPU offloading or an inference engine. A separate guarded 35B trial requested the runtime native MoE cache (256 MiB), mmap and GPU offload, but timed out without output; no cache activation or inference was verified. No 35B runtime validation, custom expert paging, or OS pagefile changes. The RAM guard is sampled, not a hard allocation limit. Only select a trusted runtime. Automatic tool proposals still require Ollama; manual tool plans work with GGUF.
## Development
Python 3.11 + Tk. Run python -m unittest -v and python desktop.py. Build with build_release.ps1 and pinned build requirements. validate_v06.py runs seven small synthetic missions with the installed Qwen 2B model; results are not a certification of commercial quality.
## Limitations
Beta only. No unrestricted host code execution, code signing, payments, SLA or third-party hardware certification. Local files stored without encryption. Source publicly viewable; copyright reserved, no open-source license granted pending owner's decision.
