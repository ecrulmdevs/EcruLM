# Contributing to EcruLM

## Setup

```bash
git clone https://github.com/ecru-dev/EcruLM
cd EcruLM
PYTHONPATH=. pytest tests/ -v
```

## Adding Signals

All signals live in `ecru/signals.py`. Each signal class must implement `compute(snap: TokenSnapshot) -> SignalResult` and follow the bias convention: `>= 60` → BULLISH, `<= 40` → BEARISH.

## Commit Style

```
feat(signals): add new signal
fix(engine): fix weight normalization
test: add edge case for zero whale volume
docs: update README
```

Include `Co-Authored-By` in all commits.
