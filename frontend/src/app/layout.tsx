import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "Growth Intel",
  description: "AI-powered growth stock intelligence platform",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={inter.variable}>
      <body
        className="bg-[#0A0A0B] text-[#F1F5F9] min-h-screen"
        style={{ fontFamily: "var(--font-inter), Inter, sans-serif" }}
      >
        {/* Global header */}
        <header className="border-b border-[#1E1E24] bg-[#0A0A0B]">
          <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
            {/* Logo */}
            <Link
              href="/"
              className="flex items-center gap-2.5 text-[#F1F5F9] font-bold text-lg tracking-tight hover:opacity-80 transition-opacity"
            >
              <span className="bg-[#3B82F6] text-white w-7 h-7 rounded flex items-center justify-center text-sm font-black">
                G
              </span>
              Growth Intel
            </Link>

            {/* Nav */}
            <nav className="flex items-center gap-6">
              <Link
                href="/"
                className="text-[#94A3B8] text-sm hover:text-[#F1F5F9] transition-colors"
              >
                Dashboard
              </Link>
              <Link
                href="/report"
                className="text-[#94A3B8] text-sm hover:text-[#F1F5F9] transition-colors"
              >
                Report
              </Link>
              <Link
                href="/charts"
                className="text-[#94A3B8] text-sm hover:text-[#F1F5F9] transition-colors"
              >
                Charts
              </Link>
              <Link
                href="/seeking-alpha"
                className="text-[#94A3B8] text-sm hover:text-[#F1F5F9] transition-colors"
              >
                SA Intel
              </Link>
              <Link
                href="/news"
                className="text-[#94A3B8] text-sm hover:text-[#F1F5F9] transition-colors"
              >
                News
              </Link>
              <Link
                href="/watchlist"
                className="text-[#94A3B8] text-sm hover:text-[#F1F5F9] transition-colors"
              >
                Watchlist
              </Link>
            </nav>
          </div>
        </header>

        {/* Page content */}
        <main className="max-w-7xl mx-auto px-6 pb-16">{children}</main>
      </body>
    </html>
  );
}
