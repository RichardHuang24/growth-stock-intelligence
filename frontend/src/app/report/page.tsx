"use client";

import { useEffect, useState } from "react";
import { fetchLatestReport } from "@/lib/api";

// Simple markdown renderer (headings, bold, lists, hr, table)
function renderMarkdown(md: string): string {
  if (!md) return "";

  let html = md
    // Escape HTML entities
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")

    // Headers
    .replace(/^### (.+)$/gm, '<h3 class="text-lg font-semibold text-[#F1F5F9] mt-6 mb-2">$1</h3>')
    .replace(/^## (.+)$/gm, '<h2 class="text-xl font-bold text-[#F1F5F9] mt-8 mb-3 border-b border-[#1E1E24] pb-2">$1</h2>')
    .replace(/^# (.+)$/gm, '<h1 class="text-2xl font-bold text-[#F1F5F9] mt-0 mb-1">$1</h1>')

    // Bold
    .replace(/\*\*(.+?)\*\*/g, '<strong class="text-[#F1F5F9] font-semibold">$1</strong>')

    // Horizontal rule
    .replace(/^---$/gm, '<hr class="border-[#1E1E24] my-6" />')

    // Table rows (simple)
    .replace(/^\|(.+)\|$/gm, (_, row) => {
      const cells = row.split("|").map((c: string) => c.trim());
      const tds = cells.map((c: string) =>
        `<td class="px-3 py-2 text-sm text-[#F1F5F9] border-b border-[#1E1E24]">${c}</td>`
      ).join("");
      return `<tr>${tds}</tr>`;
    })
    .replace(/(<tr>[\s\S]*?<\/tr>\n?)+/g, (match) =>
      `<table class="w-full border-collapse my-4 bg-[#111114] rounded">${match}</table>`
    )

    // Unordered lists
    .replace(/^- (.+)$/gm, '<li class="text-[#F1F5F9] text-sm leading-6 flex gap-2"><span class="text-[#94A3B8] mt-1">▸</span><span>$1</span></li>')
    .replace(/(<li[^>]*>[\s\S]*?<\/li>\n?)+/g, (match) => `<ul class="space-y-1 my-3 ml-2">${match}</ul>`)

    // Paragraphs — wrap bare lines
    .replace(/^(?!<[hultdp])(.+)$/gm, '<p class="text-[#F1F5F9] text-sm leading-7 my-2">$1</p>')

    // Clean up consecutive newlines
    .replace(/\n{3,}/g, "\n\n");

  return html;
}

export default function ReportPage() {
  const [report, setReport] = useState<{
    report_id: string;
    generated_at: string | null;
    markdown: string;
    watchlist: string[];
    error_count: number;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const data = await fetchLatestReport();
        setReport(data);
      } catch (err: unknown) {
        if (err instanceof Error) {
          setError(err.message);
        } else {
          setError("Failed to load report");
        }
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) {
    return (
      <div className="pt-10 text-center">
        <p className="text-[#94A3B8] animate-pulse">Loading report…</p>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="pt-10">
        <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8 text-center">
          <h1 className="text-[#F1F5F9] text-xl font-bold mb-3">Weekly Report</h1>
          <p className="text-[#94A3B8] text-sm">
            {error || "No report available yet. Run analysis from the Dashboard."}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="pt-8 space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-[#F1F5F9] text-2xl font-bold">Weekly Report</h1>
          <p className="text-[#94A3B8] text-sm mt-1">
            Report ID: {report.report_id}
            {report.generated_at && (
              <span className="ml-3">
                Generated{" "}
                {new Date(report.generated_at).toLocaleString("en-US", {
                  dateStyle: "long",
                  timeStyle: "short",
                })}
              </span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {report.error_count > 0 && (
            <span className="text-xs text-yellow-400 border border-yellow-500/30 bg-yellow-900/10 px-2 py-1 rounded">
              {report.error_count} warning{report.error_count !== 1 ? "s" : ""}
            </span>
          )}
          <button
            onClick={() => {
              const blob = new Blob([report.markdown], { type: "text/markdown" });
              const url = URL.createObjectURL(blob);
              const a = document.createElement("a");
              a.href = url;
              a.download = `growth-intel-${report.report_id}.md`;
              a.click();
              URL.revokeObjectURL(url);
            }}
            className="text-sm border border-[#1E1E24] text-[#94A3B8] px-3 py-1.5 rounded hover:border-[#3B82F6]/40 hover:text-[#F1F5F9] transition-colors"
          >
            Download .md
          </button>
        </div>
      </div>

      {/* Watchlist quick-nav */}
      {report.watchlist.length > 0 && (
        <div className="flex gap-2 flex-wrap">
          {report.watchlist.map((sym) => (
            <a
              key={sym}
              href={`/stock/${sym}`}
              className="text-[#3B82F6] text-xs border border-[#3B82F6]/30 px-2.5 py-1 rounded hover:bg-[#3B82F6]/10 transition-colors"
            >
              {sym}
            </a>
          ))}
        </div>
      )}

      {/* Report content */}
      <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8">
        <div
          className="prose-sm max-w-none"
          dangerouslySetInnerHTML={{ __html: renderMarkdown(report.markdown) }}
        />
      </div>
    </div>
  );
}
