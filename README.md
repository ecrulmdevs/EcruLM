<div align="center">

> `$ECRULM : DYjLeqKa1Z4wbf5kDh8sZ4GqaPnsnWFWjbAPV2z5pump`

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:030712,100:d97706&height=200&section=header&text=EcruLM&fontSize=58&fontColor=f9fafb&fontAlignY=38&desc=Token%20Velocity%20%26%20Holder%20Behavior%20Engine&descAlignY=58&descSize=18" width="100%"/>

[![Tests](https://github.com/ecru-dev/EcruLM/actions/workflows/test.yml/badge.svg)](https://github.com/ecru-dev/EcruLM/actions)
[![Python](https://img.shields.io/badge/Python-3.10%2B-d97706?style=flat-square&logo=python&logoColor=white)](https://www.python.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178c6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-374151?style=flat-square)](LICENSE)

</div>

---

Price reflects what the market thinks. Token velocity reflects what it's actually doing. EcruLM reads four on-chain behavior layers — how fast tokens circulate, whether they're being withdrawn from exchanges or deposited, what whales are doing, and whether dormant supply is waking up — then condenses them into a single index.

The output is a number, the **ecru index**, and one of five states: Stagnant, Slow, Flowing, Active, Surge.

---

価格は市場の思惑を映す。トークンベロシティは実際の動きを映す。EcruLMは4つのオンチェーン行動レイヤーを読む：流通速度、取引所からの出入金、クジラの動向、休眠供給の覚醒。これらを1つのインデックスに凝縮する。

出力は数値（**Ecruインデックス**）と5つの状態: Stagnant / Slow / Flowing / Active / Surge。

---

## Signals

### 1. Velocity (weight: 0.35)
```
tx_per_addr = tx_count_1h / max(active_addresses_1h, 1)
score = clamp(tx_per_addr / 10.0 × 100, 0, 100)
```
Token circulation speed. 10+ tx/addr → saturation (score 100). Zero activity → score 0.

トークン循環速度。アクティブアドレス1つあたりの取引数で計測。

---

### 2. Netflow (weight: 0.30)
```
net_ratio = (exchange_outflow - exchange_inflow) / total_flow
score = (net_ratio + 1) / 2 × 100
```
Outflow dominant → accumulation → BULLISH. Inflow dominant → distribution → BEARISH.

取引所からの純流出が多いほど蓄積フェーズ（強気）。純流入は分配フェーズ（弱気）。

---

### 3. Whale (weight: 0.20)
```
net_ratio = (whale_buy_vol - whale_sell_vol) / total_whale_vol
score = (net_ratio + 1) / 2 × 100
```
Large-holder directional pressure. Smart money accumulation vs distribution.

保有量上位ウォレットの売買方向。スマートマネーの蓄積か分配かを計測。

---

### 4. Dormancy (weight: 0.15)
```
dormant_moved_pct:
  0–1%  → 65  (coins locked, bullish)
  1–5%  → 65→50
  5–20% → 50→20 (growing sell pressure)
  >20%  → 20→5  (heavy distribution risk)
```
Reactivation of long-dormant supply (>30d idle). High movement = potential distribution pressure.

長期休眠（30日超）コインの再活性化率。高いほど古いホルダーの売り圧力リスク。

---

## State Classification

```
State       Index   Interpretation
──────────────────────────────────────────────
SURGE       80-100  High velocity + whale buy + accumulation
ACTIVE      60-79   Consistent on-chain activity
FLOWING     40-59   Moderate, mixed signals
SLOW        20-39   Low activity, dormancy rising
STAGNANT    0-19    Near-zero circulation, distribution pressure
```

---

## Quick Start

```python
from ecru import EcruEngine, TokenSnapshot

engine = EcruEngine()
snap = TokenSnapshot(
    timestamp=1700000000.0,
    tx_count_1h=600,
    active_addresses_1h=100,
    circulating_supply=1_000_000_000.0,
    exchange_inflow_1h=30_000.0,
    exchange_outflow_1h=90_000.0,
    whale_buy_vol=300_000.0,
    whale_sell_vol=100_000.0,
    dormant_moved_pct=2.5,
)
result = engine.analyze(snap)
print(result.ecru_index)   # e.g. 68.4
print(result.state)        # e.g. ACTIVE
```

---

## Installation

```bash
git clone https://github.com/ecru-dev/EcruLM
cd EcruLM
pip install -e .
```

## Testing

```bash
PYTHONPATH=. pytest tests/ -v
```

70 tests. All in `tests/test_ecru.py`.

---

## Structure

```
ecru/
├── __init__.py
├── engine.py    ← EcruEngine, WEIGHTS, state mapping
├── models.py    ← TokenSnapshot, EcruAnalysis, EcruState
└── signals.py   ← VelocitySignal, NetflowSignal, WhaleSignal, DormancySignal
tests/
└── test_ecru.py ← 70 tests
dashboard/src/   ← TypeScript + React
```

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:d97706,100:030712&height=100&section=footer" width="100%"/>
