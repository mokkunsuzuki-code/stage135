Stage135 – Rekey & Fuzz-Resilient Secure Transport

MIT License © 2025 Motohiro Suzuki

## Overview
Stage135 is a robustness milestone of the QSP (Quantum-Safe Protocol) project.
This stage validates **secure re-keying**, **high-throughput messaging**, and
**fuzz-resilience** under malformed or malicious inputs.

The implementation focuses on:
- Stable session lifecycle
- Rekey during active communication
- Resistance against corrupted frames and random byte attacks

## Features
- Async client / server architecture
- Epoch-based rekey mechanism
- AES-based AEAD encryption (demo configuration)
- Structured frame validation before decryption
- Fuzz testing for malformed inputs
- Benchmark runner for throughput measurement

## Directory Structure
stage135/
├── api/
│ ├── qsp_client_async.py
│ └── qsp_server_async.py
├── qsp_core/
│ ├── crypto.py
│ ├── crypto_aead.py
│ ├── key_manager.py
│ ├── key_epoch.py
│ ├── key_switch.py
│ ├── fallback.py
│ └── sig_adapter.py
├── transport/
│ └── message_frame.py
├── diagnostics/
│ ├── bench_runner.py
│ ├── fuzz_tester.py
│ └── logging_config.py
├── run_server135.py
├── run_client135.py
├── run_bench135_text.py
├── run_fuzz135.py
├── SPEC_135.md
└── LICENSE

shell
コードをコピーする

## How to Run

### Start Server
```bash
python3 run_server135.py
Run Client (with Rekey)
bash
コードをコピーする
python3 run_client135.py
Benchmark
bash
コードをコピーする
python3 run_bench135_text.py
Fuzz Test
bash
コードをコピーする
python3 run_fuzz135.py
Verified Results (Fact-Based)
Rekey successfully applied during active sessions

Benchmark reached 200k+ messages/sec on local environment

Fuzz tests with malformed frames did not crash the server

All invalid inputs were safely rejected with session isolation

Notes
This stage uses AES-based encryption for demonstration.

PQC and QKD key materials are prepared for later stages.

Focus is robustness and correctness, not cryptographic finality.

License
MIT License