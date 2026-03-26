"use client";

import Link from "next/link";
import type { WatchlistCard as WatchlistCardType } from "@/lib/types";
import ActionBadge from "./ActionBadge";

interface WatchlistCardProps {
  card: WatchlistCardType;
}

function ConvictionDots({ conviction }: { conviction: string }) {
  const dots = conviction === "high" ? 3 : conviction === "medium" ? 2 : 1;
  return (
    <div className="flex items-center gap-1">
      {[1, 2, 3].map((i) => (
        <div
          key={i}
          className={`w-1.5 h-1.5 rounded-full ${
            i <= dots ? "bg-[#3B82F6]" : "bg-[#1E1E24]"
          }`}
        />
      ))}
      <span className="text-[#94A3B8] text-xs ml-1">{conviction}</span>
    </div>
  );
}

function TrendPill({ trend }: { trend: string }) {
  const color =
    trend.includes("uptrend") || trend.includes("above")
      ? "text-green-400"
      : trend.includes("downtrend") || trend.includes("below")
      ? "text-red-400"
      : "text-yellow-400";
  return (
    <span className={`text-xs font-medium ${color}`}>
      {trend.replace(/_/g, " ").toUpperCase()}
    </span>
  );
}

export default function WatchlistCard({ card }: WatchlistCardProps) {
  const rsiColor =
    card.rsi == null
      ? "text-[#94A3B8]"
      : card.rsi > 70
      ? "text-red-400"
      : card.rsi < 30
      ? "text-green-400"
      : "text-[#94A3B8]";

  return (
    <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-5 flex flex-col gap-4 hover:border-[#3B82F6]/40 transition-colors">
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-[#F1F5F9] text-2xl font-bold tracking-tight">
            {card.symbol}
          </div>
          <div className="text-[#94A3B8] text-sm mt-0.5">{card.company_name}</div>
        </div>
        <ActionBadge action={card.action} size="sm" />
      </div>

      {/* Conviction */}
      <ConvictionDots conviction={card.conviction} />

      {/* Price levels */}
      <div className="grid grid-cols-3 gap-2 text-center">
        <div className="bg-[#0A0A0B] rounded p-2">
          <div className="text-[#94A3B8] text-xs mb-0.5">Entry</div>
          <div className="text-[#F1F5F9] text-xs font-medium">{card.entry_zone}</div>
        </div>
        <div className="bg-[#0A0A0B] rounded p-2">
          <div className="text-[#94A3B8] text-xs mb-0.5">Stop</div>
          <div className="text-red-400 text-xs font-medium">{card.stop_loss}</div>
        </div>
        <div className="bg-[#0A0A0B] rounded p-2">
          <div className="text-[#94A3B8] text-xs mb-0.5">Target</div>
          <div className="text-green-400 text-xs font-medium">{card.six_month_target}</div>
        </div>
      </div>

      {/* Technical snapshot */}
      <div className="flex items-center justify-between">
        <TrendPill trend={card.primary_trend} />
        {card.rsi != null && (
          <span className={`text-xs font-medium ${rsiColor}`}>
            RSI {card.rsi.toFixed(0)}
          </span>
        )}
        {card.current_price != null && (
          <span className="text-[#94A3B8] text-xs">
            ${card.current_price.toFixed(2)}
          </span>
        )}
      </div>

      {/* Thesis one-liner */}
      {card.thesis_summary && (
        <p className="text-[#94A3B8] text-xs leading-relaxed line-clamp-2">
          {card.thesis_summary}
        </p>
      )}

      {/* SA rating */}
      {card.sa_rating && (
        <div className="text-xs text-[#94A3B8]">
          SA Rating:{" "}
          <span className="text-[#F1F5F9] font-medium uppercase">{card.sa_rating}</span>
        </div>
      )}

      {/* CTA */}
      <Link
        href={`/stock/${card.symbol}`}
        className="mt-auto text-center text-[#3B82F6] text-sm font-medium border border-[#3B82F6]/30 rounded py-2 hover:bg-[#3B82F6]/10 transition-colors"
      >
        View Full Analysis →
      </Link>
    </div>
  );
}
