import React from "react";
import VelocityGauge from "./VelocityGauge";

const MOCK = {
  ecru_index: 63.8,
  state: "ACTIVE" as const,
  bull_confidence: 0.75,
  signals: [
    { name: "velocity", score: 70.0, bias: "BULLISH" as const },
    { name: "netflow",  score: 75.0, bias: "BULLISH" as const },
    { name: "whale",    score: 66.7, bias: "BULLISH" as const },
    { name: "dormancy", score: 57.5, bias: "NEUTRAL" as const },
  ],
};

export default function App() {
  return (
    <div style={{ background: "#030712", minHeight: "100vh", color: "#f9fafb", fontFamily: "monospace", padding: "2rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700, color: "#f59e0b", margin: "0 0 0.25rem" }}>EcruLM</h1>
      <p style={{ color: "#6b7280", margin: "0 0 1.5rem", fontSize: "0.875rem" }}>Token Velocity & Holder Behavior Engine</p>
      <VelocityGauge
        index={MOCK.ecru_index}
        state={MOCK.state}
        signals={MOCK.signals}
        confidence={MOCK.bull_confidence}
      />
    </div>
  );
}
