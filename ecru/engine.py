from .models import TokenSnapshot, EcruAnalysis, EcruState, SignalBias
from .signals import VelocitySignal, NetflowSignal, WhaleSignal, DormancySignal

WEIGHTS: dict[str, float] = {
    "velocity": 0.35,
    "netflow":  0.30,
    "whale":    0.20,
    "dormancy": 0.15,
}


def _state_from_index(idx: float) -> EcruState:
    if idx >= 80: return EcruState.SURGE
    if idx >= 60: return EcruState.ACTIVE
    if idx >= 40: return EcruState.FLOWING
    if idx >= 20: return EcruState.SLOW
    return EcruState.STAGNANT


class EcruEngine:
    def __init__(self) -> None:
        self._signals = {
            "velocity": VelocitySignal(),
            "netflow":  NetflowSignal(),
            "whale":    WhaleSignal(),
            "dormancy": DormancySignal(),
        }

    def analyze(self, snapshot: TokenSnapshot) -> EcruAnalysis:
        results = {name: sig.compute(snapshot) for name, sig in self._signals.items()}

        total_w = sum(WEIGHTS.values())
        ecru_index = sum(r.score * WEIGHTS[n] for n, r in results.items()) / total_w

        signal_list = list(results.values())
        dominant = max(signal_list, key=lambda s: abs(s.score - 50)).name

        bull_count = sum(1 for s in signal_list if s.bias == SignalBias.BULLISH)
        confidence = bull_count / len(signal_list)

        return EcruAnalysis(
            ecru_index=round(ecru_index, 2),
            state=_state_from_index(ecru_index),
            signals=signal_list,
            dominant_signal=dominant,
            bull_confidence=round(confidence, 3),
        )
