from .models import TokenSnapshot, SignalResult, SignalBias


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _bias(score: float) -> SignalBias:
    if score >= 60:
        return SignalBias.BULLISH
    if score <= 40:
        return SignalBias.BEARISH
    return SignalBias.NEUTRAL


def _strength(score: float) -> float:
    return round(abs(score - 50) / 50, 3)


class VelocitySignal:
    """
    Measures token circulation speed via tx-per-active-address.

    tx_per_addr = tx_count_1h / max(active_addresses_1h, 1)
    score = clamp(tx_per_addr / 10.0 * 100, 0, 100)

    Saturation at 10 tx/addr → score 100 (high circulation).
    Zero activity → score 0 (stagnant).
    """

    def compute(self, snap: TokenSnapshot) -> SignalResult:
        if snap.tx_count_1h <= 0:
            return SignalResult("velocity", 0.0, SignalBias.BEARISH, 1.0,
                                {"tx_per_addr": 0.0})

        tx_per_addr = snap.tx_count_1h / max(snap.active_addresses_1h, 1)
        score = _clamp(tx_per_addr / 10.0 * 100.0, 0.0, 100.0)

        return SignalResult(
            name="velocity",
            score=round(score, 2),
            bias=_bias(score),
            strength=_strength(score),
            meta={"tx_per_addr": round(tx_per_addr, 3)},
        )


class NetflowSignal:
    """
    Exchange accumulation vs distribution signal.

    net_ratio = (outflow - inflow) / (outflow + inflow)
    score = (net_ratio + 1.0) / 2.0 * 100

    Outflow > inflow → accumulation → score > 50 → BULLISH.
    Inflow > outflow → distribution → score < 50 → BEARISH.
    """

    def compute(self, snap: TokenSnapshot) -> SignalResult:
        total = snap.exchange_outflow_1h + snap.exchange_inflow_1h
        if total <= 0:
            return SignalResult("netflow", 50.0, SignalBias.NEUTRAL, 0.0,
                                {"net_ratio": 0.0})

        net_ratio = (snap.exchange_outflow_1h - snap.exchange_inflow_1h) / total
        score = _clamp((net_ratio + 1.0) / 2.0 * 100.0, 0.0, 100.0)

        return SignalResult(
            name="netflow",
            score=round(score, 2),
            bias=_bias(score),
            strength=_strength(score),
            meta={"net_ratio": round(net_ratio, 4)},
        )


class WhaleSignal:
    """
    Large-holder directional pressure.

    net_ratio = (buy_vol - sell_vol) / (buy_vol + sell_vol)
    score = (net_ratio + 1.0) / 2.0 * 100

    Whale buying > selling → smart money accumulation → BULLISH.
    Whale selling → distribution signal → BEARISH.
    """

    def compute(self, snap: TokenSnapshot) -> SignalResult:
        total = snap.whale_buy_vol + snap.whale_sell_vol
        if total <= 0:
            return SignalResult("whale", 50.0, SignalBias.NEUTRAL, 0.0,
                                {"net_ratio": 0.0})

        net_ratio = (snap.whale_buy_vol - snap.whale_sell_vol) / total
        score = _clamp((net_ratio + 1.0) / 2.0 * 100.0, 0.0, 100.0)

        return SignalResult(
            name="whale",
            score=round(score, 2),
            bias=_bias(score),
            strength=_strength(score),
            meta={"net_ratio": round(net_ratio, 4)},
        )


class DormancySignal:
    """
    Tracks reactivation of long-dormant coins (>30d idle).

    Low movement → coins locked → slightly bullish.
    High movement → old holders distributing → bearish pressure.

    Score by dormant_moved_pct:
      0–1%  → 65   (coins locked)
      1–5%  → 65→50 (moderate redistribution)
      5–20% → 50→20 (growing sell pressure)
      >20%  → 20→5  (heavy distribution risk)
    """

    def compute(self, snap: TokenSnapshot) -> SignalResult:
        d = snap.dormant_moved_pct

        if d <= 1.0:
            score = 65.0
        elif d <= 5.0:
            score = 65.0 - (d - 1.0) / 4.0 * 15.0
        elif d <= 20.0:
            score = 50.0 - (d - 5.0) / 15.0 * 30.0
        else:
            score = max(5.0, 20.0 - (d - 20.0) / 30.0 * 15.0)

        score = _clamp(score, 0.0, 100.0)

        return SignalResult(
            name="dormancy",
            score=round(score, 2),
            bias=_bias(score),
            strength=_strength(score),
            meta={"dormant_moved_pct": d},
        )
