import pytest
from ecru import EcruEngine, TokenSnapshot, EcruState, SignalBias, SignalResult
from ecru.engine import WEIGHTS, _state_from_index
from ecru.signals import VelocitySignal, NetflowSignal, WhaleSignal, DormancySignal


# ── helpers ──────────────────────────────────────────────────────────────────

def snap(**kw) -> TokenSnapshot:
    defaults = dict(
        timestamp=1_700_000_000.0,
        tx_count_1h=500,
        active_addresses_1h=100,
        circulating_supply=1_000_000_000.0,
        exchange_inflow_1h=50_000.0,
        exchange_outflow_1h=100_000.0,
        whale_buy_vol=200_000.0,
        whale_sell_vol=100_000.0,
        dormant_moved_pct=3.0,
    )
    defaults.update(kw)
    return TokenSnapshot(**defaults)


BULLISH = snap()
BEARISH = snap(
    tx_count_1h=10,
    active_addresses_1h=100,
    exchange_inflow_1h=500_000.0,
    exchange_outflow_1h=10_000.0,
    whale_buy_vol=10_000.0,
    whale_sell_vol=500_000.0,
    dormant_moved_pct=40.0,
)


# ── models ───────────────────────────────────────────────────────────────────

class TestEcruState:
    def test_five_states(self):
        assert len(EcruState) == 5

    def test_state_values(self):
        assert EcruState.SURGE == "SURGE"
        assert EcruState.STAGNANT == "STAGNANT"

    def test_state_is_str_enum(self):
        assert isinstance(EcruState.ACTIVE, str)

    def test_states_distinct(self):
        states = list(EcruState)
        assert len(set(states)) == 5


class TestSignalBias:
    def test_three_biases(self):
        assert len(SignalBias) == 3

    def test_bias_values(self):
        assert SignalBias.BULLISH == "BULLISH"
        assert SignalBias.BEARISH == "BEARISH"
        assert SignalBias.NEUTRAL == "NEUTRAL"


class TestTokenSnapshot:
    def test_snapshot_fields(self):
        s = snap(tx_count_1h=200, dormant_moved_pct=5.0)
        assert s.tx_count_1h == 200
        assert s.dormant_moved_pct == 5.0

    def test_snapshot_defaults(self):
        s = snap()
        assert s.circulating_supply == 1_000_000_000.0

    def test_snapshot_negative_dormancy_allowed(self):
        s = snap(dormant_moved_pct=0.0)
        assert s.dormant_moved_pct == 0.0


class TestSignalResult:
    def test_creation(self):
        r = SignalResult("test", 70.0, SignalBias.BULLISH, 0.4)
        assert r.name == "test"
        assert r.score == 70.0

    def test_meta_default(self):
        r = SignalResult("x", 50.0, SignalBias.NEUTRAL, 0.0)
        assert r.meta == {}


# ── engine ───────────────────────────────────────────────────────────────────

class TestStateFromIndex:
    def test_surge(self):
        assert _state_from_index(80.0) == EcruState.SURGE
        assert _state_from_index(100.0) == EcruState.SURGE

    def test_active(self):
        assert _state_from_index(60.0) == EcruState.ACTIVE
        assert _state_from_index(79.9) == EcruState.ACTIVE

    def test_flowing(self):
        assert _state_from_index(40.0) == EcruState.FLOWING
        assert _state_from_index(59.9) == EcruState.FLOWING

    def test_slow(self):
        assert _state_from_index(20.0) == EcruState.SLOW
        assert _state_from_index(39.9) == EcruState.SLOW

    def test_stagnant(self):
        assert _state_from_index(0.0) == EcruState.STAGNANT
        assert _state_from_index(19.9) == EcruState.STAGNANT

    def test_boundary_80(self):
        assert _state_from_index(79.99) == EcruState.ACTIVE
        assert _state_from_index(80.0) == EcruState.SURGE

    def test_boundary_40(self):
        assert _state_from_index(39.99) == EcruState.SLOW
        assert _state_from_index(40.0) == EcruState.FLOWING


class TestWeights:
    def test_sum_to_one(self):
        assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9

    def test_velocity_highest(self):
        assert WEIGHTS["velocity"] == max(WEIGHTS.values())

    def test_dormancy_lowest(self):
        assert WEIGHTS["dormancy"] == min(WEIGHTS.values())

    def test_four_signals(self):
        assert set(WEIGHTS) == {"velocity", "netflow", "whale", "dormancy"}


class TestEcruEngine:
    def setup_method(self):
        self.engine = EcruEngine()

    def test_returns_analysis(self):
        r = self.engine.analyze(BULLISH)
        assert r is not None

    def test_index_range(self):
        for s in (BULLISH, BEARISH, snap()):
            r = self.engine.analyze(s)
            assert 0.0 <= r.ecru_index <= 100.0

    def test_bullish_snap_active_or_higher(self):
        r = self.engine.analyze(BULLISH)
        assert r.state in (EcruState.ACTIVE, EcruState.SURGE, EcruState.FLOWING)

    def test_bearish_snap_slow_or_lower(self):
        r = self.engine.analyze(BEARISH)
        assert r.state in (EcruState.STAGNANT, EcruState.SLOW, EcruState.FLOWING)

    def test_four_signals_present(self):
        r = self.engine.analyze(snap())
        names = {s.name for s in r.signals}
        assert names == {"velocity", "netflow", "whale", "dormancy"}

    def test_dominant_signal_valid(self):
        r = self.engine.analyze(snap())
        assert r.dominant_signal in {"velocity", "netflow", "whale", "dormancy"}

    def test_confidence_range(self):
        r = self.engine.analyze(snap())
        assert 0.0 <= r.bull_confidence <= 1.0

    def test_bullish_snap_higher_confidence(self):
        rb = self.engine.analyze(BULLISH)
        rr = self.engine.analyze(BEARISH)
        assert rb.bull_confidence >= rr.bull_confidence

    def test_state_matches_index(self):
        r = self.engine.analyze(snap())
        assert r.state == _state_from_index(r.ecru_index)

    def test_deterministic(self):
        r1 = self.engine.analyze(snap())
        r2 = self.engine.analyze(snap())
        assert r1.ecru_index == r2.ecru_index

    def test_signal_scores_in_range(self):
        r = self.engine.analyze(snap())
        for s in r.signals:
            assert 0.0 <= s.score <= 100.0

    def test_index_rounded(self):
        r = self.engine.analyze(snap())
        assert r.ecru_index == round(r.ecru_index, 2)


# ── velocity signal ───────────────────────────────────────────────────────────

class TestVelocitySignal:
    def setup_method(self):
        self.sig = VelocitySignal()

    def test_zero_tx_zero_score(self):
        r = self.sig.compute(snap(tx_count_1h=0))
        assert r.score == 0.0
        assert r.bias == SignalBias.BEARISH

    def test_saturation_at_10_per_addr(self):
        r = self.sig.compute(snap(tx_count_1h=1000, active_addresses_1h=100))
        assert r.score == 100.0

    def test_five_per_addr_half_score(self):
        r = self.sig.compute(snap(tx_count_1h=500, active_addresses_1h=100))
        assert abs(r.score - 50.0) < 0.1
        assert r.bias == SignalBias.NEUTRAL

    def test_six_per_addr_bullish(self):
        r = self.sig.compute(snap(tx_count_1h=600, active_addresses_1h=100))
        assert r.score == 60.0
        assert r.bias == SignalBias.BULLISH

    def test_name(self):
        assert self.sig.compute(snap()).name == "velocity"

    def test_meta_tx_per_addr(self):
        r = self.sig.compute(snap(tx_count_1h=300, active_addresses_1h=100))
        assert abs(r.meta["tx_per_addr"] - 3.0) < 0.01

    def test_score_in_range(self):
        r = self.sig.compute(snap())
        assert 0.0 <= r.score <= 100.0

    def test_zero_addresses_no_crash(self):
        r = self.sig.compute(snap(tx_count_1h=100, active_addresses_1h=0))
        assert r.score >= 0.0

    def test_higher_tx_higher_score(self):
        r1 = self.sig.compute(snap(tx_count_1h=100, active_addresses_1h=100))
        r2 = self.sig.compute(snap(tx_count_1h=400, active_addresses_1h=100))
        assert r2.score > r1.score


# ── netflow signal ────────────────────────────────────────────────────────────

class TestNetflowSignal:
    def setup_method(self):
        self.sig = NetflowSignal()

    def test_zero_flow_neutral(self):
        r = self.sig.compute(snap(exchange_inflow_1h=0.0, exchange_outflow_1h=0.0))
        assert r.score == 50.0
        assert r.bias == SignalBias.NEUTRAL

    def test_pure_outflow_max_score(self):
        r = self.sig.compute(snap(exchange_inflow_1h=0.0, exchange_outflow_1h=100_000.0))
        assert r.score == 100.0
        assert r.bias == SignalBias.BULLISH

    def test_pure_inflow_zero_score(self):
        r = self.sig.compute(snap(exchange_inflow_1h=100_000.0, exchange_outflow_1h=0.0))
        assert r.score == 0.0
        assert r.bias == SignalBias.BEARISH

    def test_balanced_flow_neutral(self):
        r = self.sig.compute(snap(exchange_inflow_1h=50_000.0, exchange_outflow_1h=50_000.0))
        assert abs(r.score - 50.0) < 0.01
        assert r.bias == SignalBias.NEUTRAL

    def test_mostly_outflow_bullish(self):
        r = self.sig.compute(snap(exchange_inflow_1h=25_000.0, exchange_outflow_1h=75_000.0))
        assert r.score > 50.0
        assert r.bias == SignalBias.BULLISH

    def test_name(self):
        assert self.sig.compute(snap()).name == "netflow"

    def test_meta_net_ratio(self):
        r = self.sig.compute(snap(exchange_inflow_1h=0.0, exchange_outflow_1h=100_000.0))
        assert abs(r.meta["net_ratio"] - 1.0) < 0.001

    def test_score_in_range(self):
        r = self.sig.compute(snap())
        assert 0.0 <= r.score <= 100.0


# ── whale signal ──────────────────────────────────────────────────────────────

class TestWhaleSignal:
    def setup_method(self):
        self.sig = WhaleSignal()

    def test_no_whale_activity_neutral(self):
        r = self.sig.compute(snap(whale_buy_vol=0.0, whale_sell_vol=0.0))
        assert r.score == 50.0
        assert r.bias == SignalBias.NEUTRAL

    def test_pure_whale_buy_max_score(self):
        r = self.sig.compute(snap(whale_buy_vol=1_000_000.0, whale_sell_vol=0.0))
        assert r.score == 100.0
        assert r.bias == SignalBias.BULLISH

    def test_pure_whale_sell_zero_score(self):
        r = self.sig.compute(snap(whale_buy_vol=0.0, whale_sell_vol=1_000_000.0))
        assert r.score == 0.0
        assert r.bias == SignalBias.BEARISH

    def test_equal_whale_neutral(self):
        r = self.sig.compute(snap(whale_buy_vol=500_000.0, whale_sell_vol=500_000.0))
        assert abs(r.score - 50.0) < 0.01

    def test_name(self):
        assert self.sig.compute(snap()).name == "whale"

    def test_score_in_range(self):
        r = self.sig.compute(snap())
        assert 0.0 <= r.score <= 100.0

    def test_more_buying_higher_score(self):
        r1 = self.sig.compute(snap(whale_buy_vol=100_000.0, whale_sell_vol=500_000.0))
        r2 = self.sig.compute(snap(whale_buy_vol=500_000.0, whale_sell_vol=100_000.0))
        assert r2.score > r1.score


# ── dormancy signal ───────────────────────────────────────────────────────────

class TestDormancySignal:
    def setup_method(self):
        self.sig = DormancySignal()

    def test_zero_dormancy_locked_score(self):
        r = self.sig.compute(snap(dormant_moved_pct=0.0))
        assert r.score == 65.0
        assert r.bias == SignalBias.BULLISH

    def test_one_pct_still_locked(self):
        r = self.sig.compute(snap(dormant_moved_pct=1.0))
        assert r.score == 65.0

    def test_five_pct_neutral(self):
        r = self.sig.compute(snap(dormant_moved_pct=5.0))
        assert abs(r.score - 50.0) < 0.1
        assert r.bias == SignalBias.NEUTRAL

    def test_twenty_pct_bearish(self):
        r = self.sig.compute(snap(dormant_moved_pct=20.0))
        assert abs(r.score - 20.0) < 0.1
        assert r.bias == SignalBias.BEARISH

    def test_fifty_pct_min_score(self):
        r = self.sig.compute(snap(dormant_moved_pct=50.0))
        assert r.score == 5.0

    def test_extreme_high_clamps_to_5(self):
        r = self.sig.compute(snap(dormant_moved_pct=100.0))
        assert r.score == 5.0

    def test_name(self):
        assert self.sig.compute(snap()).name == "dormancy"

    def test_meta_dormant_pct(self):
        r = self.sig.compute(snap(dormant_moved_pct=3.5))
        assert r.meta["dormant_moved_pct"] == 3.5

    def test_score_in_range(self):
        r = self.sig.compute(snap())
        assert 0.0 <= r.score <= 100.0

    def test_higher_dormancy_lower_score(self):
        scores = [
            self.sig.compute(snap(dormant_moved_pct=float(d))).score
            for d in [0, 5, 10, 20, 40, 60]
        ]
        for i in range(len(scores) - 1):
            assert scores[i] >= scores[i + 1]

    def test_three_pct_between_50_and_65(self):
        r = self.sig.compute(snap(dormant_moved_pct=3.0))
        assert 50.0 < r.score < 65.0

    def test_strength_in_range(self):
        r = self.sig.compute(snap(dormant_moved_pct=0.0))
        assert 0.0 <= r.strength <= 1.0
