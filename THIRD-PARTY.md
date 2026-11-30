 # Third-party inventory (preliminary)

Python 3.11.9 (PSF license); Tcl/Tk runtime (per-runtime license notices); PyInstaller 6.16.0 build tool (GPL with bootloader exception); Ollama is a separately installed dependency, not bundled. Models are downloaded separately by the user. Locally installed Qwen3 1.7B, Qwen3.5 2B Q4/Q8 and Qwen3.5 4B Q4 each had an Apache 2.0 license layer in the Ollama manifest when inspected. This is not a complete legal audit or a license grant for the product. llama.cpp benchmark uses a separately installed engine, not distributed with Einward. Review exact upstream licenses and all bundled runtime components before commercial sale.

Activation uses cryptography 50.0.2 with cffi 2.1.1 and pycparser 3.12 in the pinned build environment. License files from these distributions are copied to third-party-notices; review bundled OpenSSL/Rust dependencies and notices before paid distribution. This inventory remains preliminary.
