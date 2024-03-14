import React from "react";
import { RadialBarChart, RadialBar, PolarAngleAxis } from "recharts";

type EcruState = "STAGNANT" | "SLOW" | "FLOWING" | "ACTIVE" | "SURGE";

const STATE_COLOR: Record<EcruState, string> = {
  SURGE:    "#f59e0b",
  ACTIVE:   "#fbbf24",
  FLOWING:  "#818cf8",
  SLOW:     "#64748b",
  STAGNANT: "#ef4444",
};

interface Signal {
  name: string;
  score: number;
  bias: "BULLISH" | "BEARISH" | "NEUTRAL";
}

interface Props {
  index: number;
  state: EcruState;
  signals: Signal[];
  confidence: number;
}

const BIAS_COLOR = { BULLISH: "#f59e0b", NEUTRAL: "#818cf8", BEARISH: "#ef4444" };

export default function VelocityGauge({ index, state, signals, confidence }: Props) {
  const color = STATE_COLOR[state];

  return (
    <div style={{ background: "#0f172a", borderRadius: "0.75rem", padding: "1.5rem", border: `1px solid ${color}33`, display: "flex", gap: "2rem", alignItems: "center" }}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
        <div style={{ fontSize: "0.75rem", color: "#94a3b8", marginBottom: "0.5rem", letterSpacing: "0.05em" }}>ECRU INDEX</div>
        <RadialBarChart width={140} height={140} cx={70} cy={70} innerRadius={48} outerRadius={62} barSize={12} data={[{ value: index, fill: color }]} startAngle={90} endAngle={-270}>
          <PolarAngleAxis type="number" domain={[0, 100]} angleAxisId={0} tick={false} />
          <RadialBar background={{ fill: "#1e293b" }} dataKey="value" angleAxisId={0} />
        </RadialBarChart>
        <div style={{ marginTop: "-75px", textAlign: "center" }}>
          <div style={{ fontSize: "1.5rem", fontWeight: 700, color }}>{index.toFixed(1)}</div>
        </div>
        <div style={{ marginTop: "50px", textAlign: "center" }}>
          <div style={{ fontSize: "0.875rem", fontWeight: 600, color }}>{state}</div>
          <div style={{ fontSize: "0.7rem", color: "#475569" }}>confidence {(confidence * 100).toFixed(0)}%</div>
        </div>
      </div>

      <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: "0.625rem" }}>
        {signals.map((s) => (
          <div key={s.name}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.25rem" }}>
              <span style={{ fontSize: "0.75rem", color: "#94a3b8" }}>{s.name}</span>
              <span style={{ fontSize: "0.75rem", color: BIAS_COLOR[s.bias], fontWeight: 600 }}>{s.score.toFixed(1)}</span>
            </div>
            <div style={{ height: 4, background: "#1e293b", borderRadius: 2 }}>
              <div style={{ width: `${s.score}%`, height: "100%", background: BIAS_COLOR[s.bias], borderRadius: 2 }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
