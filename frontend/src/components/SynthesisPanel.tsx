"use client";

import type { SynthesisOutput } from "@/lib/types";
import ActionBadge from "./ActionBadge";

interface SynthesisPanelProps {
  synthesis: SynthesisOutput;
}

function Section({ title, content }: { title: string; content: string }) {
  if (!content) return null;
  return (
    <div>
      <h3 className="text-[#94A3B8] text-xs font-semibold uppercase tracking-widest mb-2">
        {title}
      </h3>
      <p className="text-[#F1F5F9] text-sm leading-7">{content}</p>
    </div>
  );
}

function ConditionList({
  title,
  items,
  variant,
}: {
  title: string;
  items: string[];
  variant: "bull" | "bear";
}) {
  if (!items.length) return null;
  const dotColor = variant === "bull" ? "bg-green-400" : "bg-red-400";
  const textColor = variant === "bull" ? "text-green-400" : "text-red-400";

  return (
    <div>
      <h3
        className={`text-xs font-semibold uppercase tracking-widest mb-3 ${textColor}`}
      >
        {title}
      </h3>
      <ul className="space-y-2">
        {items.map((item, i) => (
          <li key={i} className="flex items-start gap-2.5">
            <span
              className={`mt-1.5 w-1.5 h-1.5 rounded-full shrink-0 ${dotColor}`}
            />
            <span className="text-[#F1F5F9] text-sm leading-6">{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function SynthesisPanel({ synthesis }: SynthesisPanelProps) {
  return (
    <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-6 space-y-6">
      {/* Action header */}
      <div className="flex flex-wrap items-start gap-4 justify-between">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <h2 className="text-[#F1F5F9] text-2xl font-bold tracking-tight">
              {synthesis.symbol}
            </h2>
            <ActionBadge action={synthesis.action} size="md" />
          </div>
          <p className="text-[#94A3B8] text-sm">{synthesis.company_name}</p>
        </div>
        <div className="text-right">
          <div className="text-[#94A3B8] text-xs mb-0.5">Conviction</div>
          <div className="text-[#F1F5F9] font-semibold uppercase">
            {synthesis.conviction}
          </div>
        </div>
      </div>

      {/* Price levels */}
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-[#0A0A0B] rounded p-3">
          <div className="text-[#94A3B8] text-xs mb-1">Entry Zone</div>
          <div className="text-[#3B82F6] font-semibold">{synthesis.entry_zone}</div>
        </div>
        <div className="bg-[#0A0A0B] rounded p-3">
          <div className="text-[#94A3B8] text-xs mb-1">Stop Loss</div>
          <div className="text-red-400 font-semibold">{synthesis.stop_loss}</div>
        </div>
        <div className="bg-[#0A0A0B] rounded p-3">
          <div className="text-[#94A3B8] text-xs mb-1">6M Target</div>
          <div className="text-green-400 font-semibold">{synthesis.six_month_target}</div>
        </div>
      </div>

      {/* Thesis summary */}
      <Section title="Thesis" content={synthesis.thesis_summary} />

      {/* Environment */}
      <Section
        title="Macro & Sector Environment"
        content={synthesis.environment_assessment}
      />

      {/* Fundamental */}
      <Section title="Fundamental Read" content={synthesis.fundamental_read} />

      {/* Technical */}
      <Section title="Technical Read" content={synthesis.technical_read} />

      {/* Action rationale */}
      <Section
        title="Why This Action Now"
        content={synthesis.action_rationale}
      />

      {/* Bull / Bear conditions */}
      {(synthesis.bull_conditions.length > 0 ||
        synthesis.bear_conditions.length > 0) && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 pt-2">
          <ConditionList
            title="Bull Conditions"
            items={synthesis.bull_conditions}
            variant="bull"
          />
          <ConditionList
            title="Bear Conditions"
            items={synthesis.bear_conditions}
            variant="bear"
          />
        </div>
      )}

      {/* Key dates */}
      {synthesis.key_dates.length > 0 && (
        <div>
          <h3 className="text-[#94A3B8] text-xs font-semibold uppercase tracking-widest mb-3">
            Key Dates
          </h3>
          <div className="flex flex-wrap gap-2">
            {synthesis.key_dates.map((date, i) => (
              <span
                key={i}
                className="bg-[#0A0A0B] border border-[#1E1E24] text-[#F1F5F9] text-xs px-3 py-1.5 rounded"
              >
                {date}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
