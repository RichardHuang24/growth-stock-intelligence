"use client";

import dynamic from "next/dynamic";
import type { Data, Layout } from "plotly.js";
import type { TechnicalOutput } from "@/lib/types";

// Dynamically import Plotly to avoid SSR issues
const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

interface TechnicalChartProps {
  technical: TechnicalOutput;
}

const DARK_LAYOUT = {
  paper_bgcolor: "#111114",
  plot_bgcolor: "#111114",
  font: { color: "#94A3B8", family: "Inter, sans-serif", size: 11 },
  gridcolor: "#1E1E24",
  linecolor: "#1E1E24",
};

export default function TechnicalChart({ technical }: TechnicalChartProps) {
  const {
    date_labels,
    close_series,
    volume_series,
    ema20_series,
    ema50_series,
    ema200_series,
    bb_upper_series,
    bb_lower_series,
    rsi_series,
    macd_series,
    macd_signal_series,
    key_support_levels,
    key_resistance_levels,
    entry_zone_low,
    entry_zone_high,
    stop_loss_level,
  } = technical;

  // MACD histogram
  const macdHistogram = macd_series.map((v, i) => v - (macd_signal_series[i] ?? 0));

  // Volume SMA (20-bar rolling average on volume_series)
  const volumeSma: number[] = volume_series.map((_, i) => {
    const window = volume_series.slice(Math.max(0, i - 19), i + 1);
    return window.reduce((a, b) => a + b, 0) / window.length;
  });

  // ---- Traces ----

  // Price panel (subplot 1)
  const priceTrace = {
    x: date_labels,
    y: close_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "Price",
    line: { color: "#F1F5F9", width: 1.5 },
    xaxis: "x",
    yaxis: "y",
  };

  const ema20Trace = {
    x: date_labels,
    y: ema20_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "EMA 20",
    line: { color: "#F59E0B", width: 1, dash: "dot" as const },
    xaxis: "x",
    yaxis: "y",
  };

  const ema50Trace = {
    x: date_labels,
    y: ema50_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "EMA 50",
    line: { color: "#3B82F6", width: 1 },
    xaxis: "x",
    yaxis: "y",
  };

  const ema200Trace = {
    x: date_labels,
    y: ema200_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "EMA 200",
    line: { color: "#8B5CF6", width: 1.5 },
    xaxis: "x",
    yaxis: "y",
  };

  const bbUpperTrace = {
    x: date_labels,
    y: bb_upper_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "BB Upper",
    line: { color: "#94A3B8", width: 0.8, dash: "dash" as const },
    xaxis: "x",
    yaxis: "y",
  };

  const bbLowerTrace = {
    x: date_labels,
    y: bb_lower_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "BB Lower",
    line: { color: "#94A3B8", width: 0.8, dash: "dash" as const },
    fill: "tonexty" as const,
    fillcolor: "rgba(148,163,184,0.04)",
    xaxis: "x",
    yaxis: "y",
  };

  // Volume panel (subplot 2)
  const volumeTrace = {
    x: date_labels,
    y: volume_series,
    type: "bar" as const,
    name: "Volume",
    marker: { color: "#3B82F6", opacity: 0.5 },
    xaxis: "x",
    yaxis: "y2",
  };

  const volumeSmaTrace = {
    x: date_labels,
    y: volumeSma,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "Vol SMA20",
    line: { color: "#F59E0B", width: 1 },
    xaxis: "x",
    yaxis: "y2",
  };

  // RSI panel (subplot 3)
  const rsiTrace = {
    x: date_labels,
    y: rsi_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "RSI(14)",
    line: { color: "#8B5CF6", width: 1.5 },
    xaxis: "x",
    yaxis: "y3",
  };

  // RSI reference lines are added as shapes

  // MACD panel (subplot 4)
  const macdLineTrace = {
    x: date_labels,
    y: macd_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "MACD",
    line: { color: "#3B82F6", width: 1.5 },
    xaxis: "x",
    yaxis: "y4",
  };

  const macdSignalTrace = {
    x: date_labels,
    y: macd_signal_series,
    type: "scatter" as const,
    mode: "lines" as const,
    name: "Signal",
    line: { color: "#F59E0B", width: 1, dash: "dot" as const },
    xaxis: "x",
    yaxis: "y4",
  };

  const macdHistTrace = {
    x: date_labels,
    y: macdHistogram,
    type: "bar" as const,
    name: "Histogram",
    marker: {
      color: macdHistogram.map((v) => (v >= 0 ? "#22C55E" : "#EF4444")),
      opacity: 0.7,
    },
    xaxis: "x",
    yaxis: "y4",
  };

  // Shapes: support/resistance, entry zone, stop loss, RSI levels
  const shapes: object[] = [
    // RSI 70 line
    {
      type: "line",
      xref: "paper",
      yref: "y3",
      x0: 0,
      x1: 1,
      y0: 70,
      y1: 70,
      line: { color: "#EF4444", width: 0.8, dash: "dash" },
    },
    // RSI 30 line
    {
      type: "line",
      xref: "paper",
      yref: "y3",
      x0: 0,
      x1: 1,
      y0: 30,
      y1: 30,
      line: { color: "#22C55E", width: 0.8, dash: "dash" },
    },
  ];

  // Support levels
  key_support_levels.forEach((level) => {
    shapes.push({
      type: "line",
      xref: "paper",
      yref: "y",
      x0: 0,
      x1: 1,
      y0: level,
      y1: level,
      line: { color: "#22C55E", width: 0.8, dash: "dot" },
    });
  });

  // Resistance levels
  key_resistance_levels.forEach((level) => {
    shapes.push({
      type: "line",
      xref: "paper",
      yref: "y",
      x0: 0,
      x1: 1,
      y0: level,
      y1: level,
      line: { color: "#EF4444", width: 0.8, dash: "dot" },
    });
  });

  // Entry zone (green shaded band)
  if (entry_zone_low && entry_zone_high) {
    shapes.push({
      type: "rect",
      xref: "paper",
      yref: "y",
      x0: 0,
      x1: 1,
      y0: entry_zone_low,
      y1: entry_zone_high,
      fillcolor: "rgba(34, 197, 94, 0.07)",
      line: { width: 0 },
    });
  }

  // Stop loss (red dashed line)
  if (stop_loss_level) {
    shapes.push({
      type: "line",
      xref: "paper",
      yref: "y",
      x0: 0,
      x1: 1,
      y0: stop_loss_level,
      y1: stop_loss_level,
      line: { color: "#EF4444", width: 1, dash: "dashdot" },
    });
  }

  const data = [
    priceTrace,
    ema20Trace,
    ema50Trace,
    ema200Trace,
    bbUpperTrace,
    bbLowerTrace,
    volumeTrace,
    volumeSmaTrace,
    rsiTrace,
    macdLineTrace,
    macdSignalTrace,
    macdHistTrace,
  ];

  const layout = {
    ...DARK_LAYOUT,
    height: 720,
    margin: { l: 60, r: 20, t: 10, b: 40 },
    showlegend: true,
    legend: {
      orientation: "h" as const,
      y: -0.08,
      x: 0,
      bgcolor: "transparent",
      font: { color: "#94A3B8", size: 10 },
    },
    xaxis: {
      domain: [0, 1],
      gridcolor: "#1E1E24",
      linecolor: "#1E1E24",
      tickfont: { color: "#94A3B8" },
      showgrid: false,
      anchor: "y4",
    },
    yaxis: {
      domain: [0.38, 1],
      gridcolor: "#1E1E24",
      linecolor: "#1E1E24",
      tickfont: { color: "#94A3B8" },
      title: { text: "Price", font: { color: "#94A3B8", size: 10 } },
    },
    yaxis2: {
      domain: [0.26, 0.37],
      gridcolor: "#1E1E24",
      linecolor: "#1E1E24",
      tickfont: { color: "#94A3B8" },
      title: { text: "Vol", font: { color: "#94A3B8", size: 10 } },
    },
    yaxis3: {
      domain: [0.13, 0.24],
      gridcolor: "#1E1E24",
      linecolor: "#1E1E24",
      tickfont: { color: "#94A3B8" },
      title: { text: "RSI", font: { color: "#94A3B8", size: 10 } },
      range: [0, 100],
    },
    yaxis4: {
      domain: [0, 0.11],
      gridcolor: "#1E1E24",
      linecolor: "#1E1E24",
      tickfont: { color: "#94A3B8" },
      title: { text: "MACD", font: { color: "#94A3B8", size: 10 } },
    },
    shapes,
  };

  const config = {
    displayModeBar: true,
    displaylogo: false,
    modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d"] as never[],
    responsive: true,
  };

  return (
    <div className="w-full bg-[#111114] border border-[#1E1E24] rounded-[6px] overflow-hidden">
      <Plot
        data={data as unknown as Data[]}
        layout={layout as unknown as Partial<Layout>}
        config={config}
        style={{ width: "100%", height: "720px" }}
        useResizeHandler
      />
    </div>
  );
}
