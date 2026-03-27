"use client";

import { useEffect, useRef, useId } from "react";

// Symbol mapping: our ticker → TradingView symbol format
const TV_SYMBOL_MAP: Record<string, string> = {
  SPY: "AMEX:SPY",
  QQQ: "NASDAQ:QQQ",
  NDX: "NASDAQ:NDX",
  "^NDX": "NASDAQ:NDX",
  "^GSPC": "SP:SPX",
  VIX: "CBOE:VIX",
  NVDA: "NASDAQ:NVDA",
  AAPL: "NASDAQ:AAPL",
  MSFT: "NASDAQ:MSFT",
  GOOGL: "NASDAQ:GOOGL",
  META: "NASDAQ:META",
  AMZN: "NASDAQ:AMZN",
  TSLA: "NASDAQ:TSLA",
  AMD: "NASDAQ:AMD",
  MU: "NASDAQ:MU",
  AVGO: "NASDAQ:AVGO",
  INTC: "NASDAQ:INTC",
  TSM: "NYSE:TSM",
  NBIS: "NASDAQ:NBIS",
};

function toTVSymbol(ticker: string): string {
  return TV_SYMBOL_MAP[ticker.toUpperCase()] ?? `NASDAQ:${ticker.toUpperCase()}`;
}

interface TradingViewWidgetProps {
  symbol: string;
  interval?: "1" | "5" | "15" | "30" | "60" | "D" | "W" | "M";
  height?: number;
  showToolbar?: boolean;
  studies?: string[];
}

export default function TradingViewWidget({
  symbol,
  interval = "D",
  height = 500,
  showToolbar = true,
  studies = ["RSI@tv-basicstudies", "MACD@tv-basicstudies", "BB@tv-basicstudies"],
}: TradingViewWidgetProps) {
  const containerId = `tv_${useId().replace(/:/g, "")}`;
  const containerRef = useRef<HTMLDivElement>(null);
  const widgetRef = useRef<unknown>(null);

  const tvSymbol = toTVSymbol(symbol);

  useEffect(() => {
    if (!containerRef.current) return;

    // Remove any previous widget
    if (containerRef.current) {
      containerRef.current.innerHTML = `<div id="${containerId}" style="height:${height}px;"></div>`;
    }

    const initWidget = () => {
      if (typeof window === "undefined" || !(window as unknown as Record<string, unknown>).TradingView) return;

      const TV = (window as unknown as Record<string, { widget: new (opts: unknown) => unknown }>).TradingView;
      widgetRef.current = new TV.widget({
        autosize: true,
        symbol: tvSymbol,
        interval,
        timezone: "America/New_York",
        theme: "dark",
        style: "1",              // Candlestick
        locale: "en",
        toolbar_bg: "#0A0A0B",
        enable_publishing: false,
        withdateranges: true,
        range: "3M",
        hide_side_toolbar: false,
        allow_symbol_change: true,
        save_image: false,
        container_id: containerId,
        studies: showToolbar ? studies : [],
        overrides: {
          "paneProperties.background": "#111114",
          "paneProperties.backgroundType": "solid",
          "paneProperties.vertGridProperties.color": "#1E1E24",
          "paneProperties.horzGridProperties.color": "#1E1E24",
          "symbolWatermarkProperties.transparency": 90,
          "scalesProperties.textColor": "#94A3B8",
          "mainSeriesProperties.candleStyle.upColor": "#22C55E",
          "mainSeriesProperties.candleStyle.downColor": "#EF4444",
          "mainSeriesProperties.candleStyle.drawWick": true,
          "mainSeriesProperties.candleStyle.drawBorder": true,
          "mainSeriesProperties.candleStyle.borderUpColor": "#22C55E",
          "mainSeriesProperties.candleStyle.borderDownColor": "#EF4444",
          "mainSeriesProperties.candleStyle.wickUpColor": "#22C55E",
          "mainSeriesProperties.candleStyle.wickDownColor": "#EF4444",
        },
      });
    };

    // Load the TradingView script if not already loaded
    if ((window as unknown as Record<string, unknown>).TradingView) {
      initWidget();
    } else {
      const script = document.createElement("script");
      script.src = "https://s3.tradingview.com/tv.js";
      script.async = true;
      script.onload = initWidget;
      document.head.appendChild(script);
    }

    return () => {
      // Cleanup: clear inner html to remove widget
      if (containerRef.current) {
        containerRef.current.innerHTML = "";
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tvSymbol, interval, height]);

  return (
    <div
      ref={containerRef}
      className="w-full rounded-[6px] overflow-hidden bg-[#111114]"
      style={{ height }}
    >
      <div id={containerId} style={{ height }} />
    </div>
  );
}
