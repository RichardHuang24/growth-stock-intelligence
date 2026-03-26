"use client";

import { useEffect, useState } from "react";
import {
  fetchWatchlistConfig,
  updateWatchlist,
  fetchSchedulerStatus,
  triggerScheduler,
  type WatchlistConfig,
  type WatchlistEntry,
} from "@/lib/api";
import type { SchedulerStatus } from "@/lib/types";

function ToggleSwitch({
  enabled,
  onChange,
}: {
  enabled: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <button
      onClick={() => onChange(!enabled)}
      className={`relative w-10 h-5 rounded-full transition-colors ${
        enabled ? "bg-[#3B82F6]" : "bg-[#1E1E24]"
      }`}
    >
      <span
        className={`absolute top-0.5 left-0.5 w-4 h-4 rounded-full bg-white transition-transform ${
          enabled ? "translate-x-5" : "translate-x-0"
        }`}
      />
    </button>
  );
}

export default function WatchlistPage() {
  const [config, setConfig] = useState<WatchlistConfig | null>(null);
  const [scheduler, setScheduler] = useState<SchedulerStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Editable state
  const [watchlistEntries, setWatchlistEntries] = useState<WatchlistEntry[]>([]);
  const [analysts, setAnalysts] = useState<{ id: string; name: string }[]>([]);
  const [settings, setSettings] = useState<WatchlistConfig["settings"] | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const [cfg, sched] = await Promise.all([
          fetchWatchlistConfig(),
          fetchSchedulerStatus(),
        ]);
        setConfig(cfg);
        setWatchlistEntries(cfg.watchlist);
        setAnalysts(cfg.trusted_analysts);
        setSettings(cfg.settings);
        setScheduler(sched);
      } catch (err: unknown) {
        if (err instanceof Error) setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const handleSave = async () => {
    if (!settings) return;
    setSaving(true);
    setError(null);
    try {
      await updateWatchlist({
        watchlist: watchlistEntries,
        trusted_analysts: analysts,
        settings,
      });
      setSuccessMsg("Watchlist saved successfully");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (err: unknown) {
      if (err instanceof Error) setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleTriggerScheduler = async () => {
    try {
      await triggerScheduler();
      setSuccessMsg("Weekly analysis triggered");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (err: unknown) {
      if (err instanceof Error) setError(err.message);
    }
  };

  const removeEntry = (index: number) => {
    setWatchlistEntries((prev) => prev.filter((_, i) => i !== index));
  };

  const addEntry = () => {
    setWatchlistEntries((prev) => [
      ...prev,
      { symbol: "", company: "", sector: "", thesis_one_liner: "" },
    ]);
  };

  const updateEntry = (
    index: number,
    field: keyof WatchlistEntry,
    value: string
  ) => {
    setWatchlistEntries((prev) =>
      prev.map((e, i) => (i === index ? { ...e, [field]: value } : e))
    );
  };

  const removeAnalyst = (index: number) => {
    setAnalysts((prev) => prev.filter((_, i) => i !== index));
  };

  const addAnalyst = () => {
    setAnalysts((prev) => [...prev, { id: "", name: "" }]);
  };

  if (loading) {
    return (
      <div className="pt-10 text-center">
        <p className="text-[#94A3B8] animate-pulse">Loading…</p>
      </div>
    );
  }

  return (
    <div className="pt-8 space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-[#F1F5F9] text-2xl font-bold">Watchlist Settings</h1>
        <button
          onClick={handleSave}
          disabled={saving}
          className="bg-[#3B82F6] text-white text-sm font-medium px-5 py-2 rounded hover:bg-blue-500 disabled:opacity-50 transition-colors"
        >
          {saving ? "Saving…" : "Save Changes"}
        </button>
      </div>

      {/* Status messages */}
      {successMsg && (
        <div className="bg-green-900/20 border border-green-500/30 rounded p-3">
          <p className="text-green-400 text-sm">{successMsg}</p>
        </div>
      )}
      {error && (
        <div className="bg-red-900/20 border border-red-500/30 rounded p-3">
          <p className="text-red-400 text-sm">{error}</p>
        </div>
      )}

      {/* Watchlist entries */}
      <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-6 space-y-4">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-[#F1F5F9] font-semibold">Watchlist</h2>
          <button
            onClick={addEntry}
            className="text-[#3B82F6] text-sm border border-[#3B82F6]/30 px-3 py-1 rounded hover:bg-[#3B82F6]/10 transition-colors"
          >
            + Add Stock
          </button>
        </div>

        {watchlistEntries.map((entry, i) => (
          <div
            key={i}
            className="grid grid-cols-12 gap-3 items-start p-4 bg-[#0A0A0B] rounded border border-[#1E1E24]"
          >
            <input
              value={entry.symbol}
              onChange={(e) => updateEntry(i, "symbol", e.target.value.toUpperCase())}
              placeholder="TICKER"
              className="col-span-2 bg-[#111114] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm font-mono placeholder-[#94A3B8] focus:outline-none focus:border-[#3B82F6]/60"
            />
            <input
              value={entry.company}
              onChange={(e) => updateEntry(i, "company", e.target.value)}
              placeholder="Company name"
              className="col-span-3 bg-[#111114] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm placeholder-[#94A3B8] focus:outline-none focus:border-[#3B82F6]/60"
            />
            <input
              value={entry.sector}
              onChange={(e) => updateEntry(i, "sector", e.target.value)}
              placeholder="sector"
              className="col-span-2 bg-[#111114] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm placeholder-[#94A3B8] focus:outline-none focus:border-[#3B82F6]/60"
            />
            <input
              value={entry.thesis_one_liner}
              onChange={(e) => updateEntry(i, "thesis_one_liner", e.target.value)}
              placeholder="Thesis one-liner"
              className="col-span-4 bg-[#111114] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm placeholder-[#94A3B8] focus:outline-none focus:border-[#3B82F6]/60"
            />
            <button
              onClick={() => removeEntry(i)}
              className="col-span-1 text-red-400 hover:text-red-300 text-lg leading-none flex items-center justify-center"
            >
              ×
            </button>
          </div>
        ))}
      </div>

      {/* Trusted analysts */}
      <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-6 space-y-4">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-[#F1F5F9] font-semibold">Trusted SA Analysts</h2>
          <button
            onClick={addAnalyst}
            className="text-[#3B82F6] text-sm border border-[#3B82F6]/30 px-3 py-1 rounded hover:bg-[#3B82F6]/10 transition-colors"
          >
            + Add Analyst
          </button>
        </div>

        {analysts.map((a, i) => (
          <div key={i} className="flex items-center gap-3">
            <input
              value={a.id}
              onChange={(e) =>
                setAnalysts((prev) =>
                  prev.map((an, j) =>
                    j === i ? { ...an, id: e.target.value } : an
                  )
                )
              }
              placeholder="Seeking Alpha author ID"
              className="flex-1 bg-[#0A0A0B] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm font-mono placeholder-[#94A3B8] focus:outline-none focus:border-[#3B82F6]/60"
            />
            <input
              value={a.name}
              onChange={(e) =>
                setAnalysts((prev) =>
                  prev.map((an, j) =>
                    j === i ? { ...an, name: e.target.value } : an
                  )
                )
              }
              placeholder="Display name"
              className="flex-1 bg-[#0A0A0B] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm placeholder-[#94A3B8] focus:outline-none focus:border-[#3B82F6]/60"
            />
            <button
              onClick={() => removeAnalyst(i)}
              className="text-red-400 hover:text-red-300 text-lg leading-none px-2"
            >
              ×
            </button>
          </div>
        ))}
      </div>

      {/* Scheduler */}
      <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-6 space-y-5">
        <h2 className="text-[#F1F5F9] font-semibold">Scheduler</h2>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-1">Status</p>
            <div className="flex items-center gap-2">
              <span
                className={`w-2 h-2 rounded-full ${
                  scheduler?.scheduler_running ? "bg-green-400" : "bg-[#94A3B8]"
                }`}
              />
              <span className="text-[#F1F5F9] text-sm">
                {scheduler?.scheduler_running ? "Running" : "Stopped"}
              </span>
            </div>
          </div>

          <div>
            <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-1">
              Next Run
            </p>
            <p className="text-[#F1F5F9] text-sm">
              {scheduler?.next_run_time
                ? new Date(scheduler.next_run_time).toLocaleString("en-US", {
                    dateStyle: "medium",
                    timeStyle: "short",
                  })
                : "—"}
            </p>
          </div>

          <div>
            <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-1">
              Last Run
            </p>
            <p className="text-[#F1F5F9] text-sm">
              {scheduler?.last_run_time
                ? new Date(scheduler.last_run_time).toLocaleString("en-US", {
                    dateStyle: "medium",
                    timeStyle: "short",
                  })
                : "Never"}
            </p>
          </div>
        </div>

        {settings && (
          <div className="grid grid-cols-2 gap-4 pt-4 border-t border-[#1E1E24]">
            <div>
              <label className="text-[#94A3B8] text-xs uppercase tracking-widest block mb-1.5">
                Run Day
              </label>
              <select
                value={settings.weekly_run_day}
                onChange={(e) =>
                  setSettings((s) => s && { ...s, weekly_run_day: e.target.value })
                }
                className="w-full bg-[#0A0A0B] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm focus:outline-none focus:border-[#3B82F6]/60"
              >
                {["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"].map(
                  (d) => (
                    <option key={d} value={d} className="bg-[#111114]">
                      {d.charAt(0).toUpperCase() + d.slice(1)}
                    </option>
                  )
                )}
              </select>
            </div>

            <div>
              <label className="text-[#94A3B8] text-xs uppercase tracking-widest block mb-1.5">
                Run Time
              </label>
              <input
                type="time"
                value={settings.weekly_run_time}
                onChange={(e) =>
                  setSettings((s) => s && { ...s, weekly_run_time: e.target.value })
                }
                className="w-full bg-[#0A0A0B] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm focus:outline-none focus:border-[#3B82F6]/60"
              />
            </div>

            <div>
              <label className="text-[#94A3B8] text-xs uppercase tracking-widest block mb-1.5">
                SA Lookback (days)
              </label>
              <input
                type="number"
                value={settings.sa_lookback_days}
                onChange={(e) =>
                  setSettings(
                    (s) => s && { ...s, sa_lookback_days: parseInt(e.target.value) }
                  )
                }
                className="w-full bg-[#0A0A0B] border border-[#1E1E24] rounded px-3 py-2 text-[#F1F5F9] text-sm focus:outline-none focus:border-[#3B82F6]/60"
              />
            </div>

            <div className="flex items-center gap-3 pt-5">
              <ToggleSwitch
                enabled={settings.sa_include_buy_ratings}
                onChange={(v) =>
                  setSettings((s) => s && { ...s, sa_include_buy_ratings: v })
                }
              />
              <span className="text-[#94A3B8] text-sm">Include Buy Ratings</span>
            </div>
          </div>
        )}

        <button
          onClick={handleTriggerScheduler}
          className="w-full border border-[#3B82F6]/30 text-[#3B82F6] text-sm font-medium py-2.5 rounded hover:bg-[#3B82F6]/10 transition-colors"
        >
          Trigger Weekly Run Now
        </button>
      </div>
    </div>
  );
}
