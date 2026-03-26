"use client";

import { useEffect, useRef, useState } from "react";
import type { SSEEvent } from "@/lib/types";

interface AgentStatus {
  name: string;
  label: string;
  status: "pending" | "running" | "complete" | "error";
}

const AGENTS: { name: string; label: string }[] = [
  { name: "orchestrate", label: "Orchestration" },
  { name: "macro", label: "Macro Analysis" },
  { name: "sector", label: "Sector Analysis" },
  { name: "fundamental", label: "Fundamental Analysis" },
  { name: "sa", label: "Seeking Alpha" },
  { name: "technical", label: "Technical Analysis" },
  { name: "synthesis", label: "Synthesis" },
  { name: "report", label: "Report Generation" },
];

interface AnalysisProgressProps {
  onComplete?: (reportId: string) => void;
  onError?: (message: string) => void;
  autoStart?: boolean;
}

export default function AnalysisProgress({
  onComplete,
  onError,
  autoStart = false,
}: AnalysisProgressProps) {
  const [agentStatuses, setAgentStatuses] = useState<AgentStatus[]>(
    AGENTS.map((a) => ({ ...a, status: "pending" }))
  );
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [runId, setRunId] = useState<string | null>(null);
  const abortRef = useRef<(() => void) | null>(null);

  const completedCount = agentStatuses.filter(
    (a) => a.status === "complete"
  ).length;
  const progressPct = Math.round((completedCount / AGENTS.length) * 100);

  const updateAgentStatus = (
    agentName: string,
    status: AgentStatus["status"]
  ) => {
    setAgentStatuses((prev) =>
      prev.map((a) => (a.name === agentName ? { ...a, status } : a))
    );
  };

  const handleEvent = (event: SSEEvent) => {
    if (event.event === "start") {
      setRunId(event.run_id ?? null);
      updateAgentStatus("orchestrate", "running");
    } else if (event.event === "agent_complete") {
      const agent = event.agent ?? "";
      updateAgentStatus(agent, "complete");

      // Mark subsequent agents as running based on pipeline order
      const agentOrder = [
        "macro",
        "sector",
        "fundamental",
        "sa",
        "technical",
        "synthesis",
        "report",
      ];
      const currentIdx = agentOrder.indexOf(agent);
      if (currentIdx >= 0 && currentIdx < agentOrder.length - 1) {
        updateAgentStatus(agentOrder[currentIdx + 1], "running");
      }
    } else if (event.event === "complete") {
      // Mark all remaining as complete
      setAgentStatuses((prev) =>
        prev.map((a) =>
          a.status !== "complete" ? { ...a, status: "complete" } : a
        )
      );
      setIsRunning(false);
      if (event.report_id) {
        onComplete?.(event.report_id);
      }
    } else if (event.event === "error") {
      setError(event.message ?? "Unknown error");
      setIsRunning(false);
      onError?.(event.message ?? "Unknown error");
    }
  };

  const startAnalysis = async () => {
    setIsRunning(true);
    setError(null);
    setAgentStatuses(AGENTS.map((a) => ({ ...a, status: "pending" })));
    updateAgentStatus("orchestrate", "running");

    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/analyze`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
        }
      );

      if (!response.ok || !response.body) {
        throw new Error(`HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      const cleanup = () => {
        reader.cancel();
        setIsRunning(false);
      };
      abortRef.current = cleanup;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const data = line.slice(6).trim();
            if (!data || data === "[DONE]") continue;
            try {
              const event: SSEEvent = JSON.parse(data);
              handleEvent(event);
            } catch {
              // skip
            }
          }
        }
      }
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
        onError?.(err.message);
      }
      setIsRunning(false);
    }
  };

  useEffect(() => {
    if (autoStart) {
      startAnalysis();
    }
    return () => {
      abortRef.current?.();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoStart]);

  const statusIcon = (status: AgentStatus["status"]) => {
    if (status === "complete")
      return <span className="text-green-400 text-base">✓</span>;
    if (status === "running")
      return (
        <span className="text-[#3B82F6] text-base animate-pulse">●</span>
      );
    if (status === "error")
      return <span className="text-red-400 text-base">✗</span>;
    return <span className="text-[#1E1E24] text-base">○</span>;
  };

  return (
    <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-6 space-y-5">
      <div className="flex items-center justify-between">
        <h3 className="text-[#F1F5F9] font-semibold">Analysis Pipeline</h3>
        {!isRunning && (
          <button
            onClick={startAnalysis}
            className="bg-[#3B82F6] text-white text-sm font-medium px-4 py-1.5 rounded hover:bg-blue-500 transition-colors"
          >
            Run Analysis
          </button>
        )}
        {isRunning && (
          <span className="text-[#94A3B8] text-sm animate-pulse">Running…</span>
        )}
      </div>

      {/* Progress bar */}
      <div className="w-full bg-[#1E1E24] rounded-full h-1.5">
        <div
          className="bg-[#3B82F6] h-1.5 rounded-full transition-all duration-500"
          style={{ width: `${progressPct}%` }}
        />
      </div>
      <p className="text-[#94A3B8] text-xs">
        {completedCount}/{AGENTS.length} stages complete
        {runId && <span className="ml-2 opacity-60">run {runId}</span>}
      </p>

      {/* Agent list */}
      <ul className="space-y-2.5">
        {agentStatuses.map((agent) => (
          <li key={agent.name} className="flex items-center gap-3">
            <div className="w-4 flex justify-center">{statusIcon(agent.status)}</div>
            <span
              className={`text-sm ${
                agent.status === "complete"
                  ? "text-[#F1F5F9]"
                  : agent.status === "running"
                  ? "text-[#3B82F6]"
                  : agent.status === "error"
                  ? "text-red-400"
                  : "text-[#94A3B8]"
              }`}
            >
              {agent.label}
            </span>
          </li>
        ))}
      </ul>

      {error && (
        <div className="bg-red-900/20 border border-red-500/30 rounded p-3">
          <p className="text-red-400 text-sm">{error}</p>
        </div>
      )}
    </div>
  );
}
