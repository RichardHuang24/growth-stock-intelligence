"use client";

import type { SynthesisOutput } from "@/lib/types";

type Action = SynthesisOutput["action"];

interface ActionBadgeProps {
  action: Action;
  size?: "sm" | "md" | "lg";
}

const ACTION_CONFIG: Record<
  Action,
  { label: string; bg: string; text: string; border: string }
> = {
  INITIATE: {
    label: "INITIATE",
    bg: "bg-blue-600/20",
    text: "text-blue-400",
    border: "border-blue-500/40",
  },
  ADD: {
    label: "ADD",
    bg: "bg-green-600/20",
    text: "text-green-400",
    border: "border-green-500/40",
  },
  HOLD: {
    label: "HOLD",
    bg: "bg-yellow-600/20",
    text: "text-yellow-400",
    border: "border-yellow-500/40",
  },
  WAIT: {
    label: "WAIT",
    bg: "bg-gray-600/20",
    text: "text-gray-400",
    border: "border-gray-500/40",
  },
  REDUCE: {
    label: "REDUCE",
    bg: "bg-orange-600/20",
    text: "text-orange-400",
    border: "border-orange-500/40",
  },
  EXIT: {
    label: "EXIT",
    bg: "bg-red-600/20",
    text: "text-red-400",
    border: "border-red-500/40",
  },
};

const SIZE_CLASSES = {
  sm: "text-xs px-2 py-0.5",
  md: "text-sm px-3 py-1",
  lg: "text-base px-4 py-1.5",
};

export default function ActionBadge({ action, size = "md" }: ActionBadgeProps) {
  const config = ACTION_CONFIG[action] ?? ACTION_CONFIG.HOLD;
  const sizeClass = SIZE_CLASSES[size];

  return (
    <span
      className={`
        inline-flex items-center font-semibold tracking-wider rounded
        border ${config.bg} ${config.text} ${config.border} ${sizeClass}
      `}
    >
      {config.label}
    </span>
  );
}
