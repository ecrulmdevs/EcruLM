from dataclasses import dataclass, field
from enum import Enum


class EcruState(str, Enum):
    STAGNANT = "STAGNANT"
    SLOW     = "SLOW"
    FLOWING  = "FLOWING"
    ACTIVE   = "ACTIVE"
    SURGE    = "SURGE"


class SignalBias(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


@dataclass
class TokenSnapshot:
    timestamp: float
    tx_count_1h: int             # on-chain transfers in last hour
    active_addresses_1h: int     # unique addresses active last hour
    circulating_supply: float    # total circulating supply (tokens)
    exchange_inflow_1h: float    # USD value flowing into exchanges
    exchange_outflow_1h: float   # USD value leaving exchanges
    whale_buy_vol: float         # USD volume from wallets holding >1% supply (buys)
    whale_sell_vol: float        # USD volume from wallets holding >1% supply (sells)
    dormant_moved_pct: float     # % of coins dormant >30d that moved this hour


@dataclass
class SignalResult:
    name: str
    score: float                 # 0-100, higher = more bullish/active
    bias: SignalBias
    strength: float              # 0-1
    meta: dict = field(default_factory=dict)


@dataclass
class EcruAnalysis:
    ecru_index: float
    state: EcruState
    signals: list[SignalResult]
    dominant_signal: str
    bull_confidence: float       # 0-1, fraction of signals with BULLISH bias
