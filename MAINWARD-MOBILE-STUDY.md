# Mainward — local mobile inference study

**Date:** 2026-12-20 · **Status:** experimental development, pre-release

Mainward is a separate commercial application derived from lessons learned in the Einward local AI research. This note documents engineering decisions and validation only. No Mainward source code, binary, model weights, credentials, user conversation or commercial license is published here.

## Problem

A beta tester reported a roughly ten-minute wait for a routine request. This is a user observation, not a controlled benchmark. Earlier desktop validation showed that deterministic greetings and calculations could complete without inference, while generative requests had significant first-token delays. The target is a responsive offline assistant on modest hardware, including Android devices with limited memory.

## Experiments

- Automatic first-run model acquisition on an unmetered connection, with a manual alternative, a pinned digest and length verification.
- Select between a quantized smaller Qwen 1.7B candidate and a 4B candidate using available RAM at startup. Adjust context and inference threads; reduce threads when power saving or moderate thermal pressure is reported. These policies are experimental, not a demonstrated hardware certification.
- Route simple explicit arithmetic to an exact rational arithmetic implementation; retain bounded generation, streaming and file validation. Record elapsed time and first generated token separately, recognizing that the first generated token may be internal reasoning rather than visible answer text.
- Add an Android SQLite job journal with WAL and busy timeout. Store an identifier and request before handling the turn; clear the journal after the conversation is persisted. An interrupted request can be restored for deliberate retry. This is **not** an exactly-once guarantee for arbitrary tool effects: side-effect-specific idempotency keys, transaction boundaries and reconciliation remain necessary. The journal is private app storage, not encrypted.
- Keep the existing compressed local conversation and personal-memory mechanisms, without sending user content to diagnostics.

## Initial evidence

Flutter static analysis completed without issues and the nine-case Flutter test suite passed (arithmetic, routing boundaries, memory, documents, search parsing and UI smoke). These are unit/widget tests, not a broad language-model accuracy benchmark. A prior Android debug build completed; the updated candidate requires its own build and physical-device validation. One physical Android device with approximately 8 GB total RAM was detected; 4 GB and 6 GB hardware validation remains pending.

## Next validation

Measure cold and warm time to first visible text, completion time, correctness on a held-out Portuguese task set, memory high-water mark, thermal behavior and recovery after process interruption. Compare model candidates on the same requests. Validate the automatic download on network changes, insufficient disk space and interruption. Evaluate side-effect reconciliation before automatic task replay. Fixed-size MoE buffers and expert streaming remain research directions; Mainward's current dense-model path does not implement them.

## Portfolio scope

Applied mobile systems engineering, local LLM inference, deterministic tools, resource-aware model selection, persistent task recovery and reproducible validation. No commercial readiness, precision percentage or cross-device performance claim is made until measured.

## Follow-up validation (same day)

The updated Android ARM64 debug APK built successfully, and 14 Windows regression tests passed in an isolated environment. USB installation was blocked by the physical device's user restriction, so Android inference and recovery remain unverified on hardware.

A desktop Ollama probe used three identical short Portuguese requests per model (capital, unit conversion, constrained output). Both models returned all three expected answers. Observed total response times in seconds:

| Model | First request including load | Second request | Third request |
|---|---:|---:|---:|
| Qwen3 1.7B | 6.91 | 0.31 | 0.20 |
| Qwen3.5 4B | 37.23 | 0.52 | 0.45 |

The first request was substantially faster for the smaller model in this single local experiment. These six observations do not establish general accuracy, performance on phones or readiness for sale. The measured results are specific to this PC, model state, prompt and runtime.
