"""
SEC EDGAR tools — fetch latest 10-K / 10-Q filings.
"""
from __future__ import annotations

import re
from typing import Optional

import httpx
from loguru import logger

EDGAR_BASE = "https://data.sec.gov"
EFTS_BASE = "https://efts.sec.gov"

HEADERS = {
    "User-Agent": "GrowthStockIntelligence research@example.com",
    "Accept-Encoding": "gzip, deflate",
}


def get_cik_for_ticker(symbol: str) -> Optional[str]:
    """
    Look up the SEC CIK number for a stock ticker symbol.
    Returns zero-padded 10-digit CIK string or None.
    """
    try:
        url = "https://www.sec.gov/files/company_tickers.json"
        resp = httpx.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        symbol_upper = symbol.upper()
        for _, entry in data.items():
            if entry.get("ticker", "").upper() == symbol_upper:
                cik = str(entry["cik_str"]).zfill(10)
                return cik
        return None
    except Exception as exc:
        logger.error(f"[sec_tools] get_cik_for_ticker({symbol}): {exc}")
        return None


def get_recent_filings(
    cik: str,
    form_types: list[str] = ("10-K", "10-Q"),
    limit: int = 4,
) -> list[dict]:
    """
    Fetch recent filings metadata for a given CIK.
    Returns list of filing dicts with keys: form, filed, accession_number, description.
    """
    try:
        url = f"{EDGAR_BASE}/submissions/CIK{cik}.json"
        resp = httpx.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        recent = data.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        dates = recent.get("filingDate", [])
        accessions = recent.get("accessionNumber", [])
        descriptions = recent.get("primaryDocument", [])

        filings = []
        for i, form in enumerate(forms):
            if form in form_types:
                filings.append({
                    "form": form,
                    "filed": dates[i] if i < len(dates) else "",
                    "accession_number": accessions[i] if i < len(accessions) else "",
                    "primary_document": descriptions[i] if i < len(descriptions) else "",
                })
                if len(filings) >= limit:
                    break
        return filings
    except Exception as exc:
        logger.error(f"[sec_tools] get_recent_filings({cik}): {exc}")
        return []


def get_filing_text(cik: str, accession_number: str, primary_document: str) -> str:
    """
    Fetch the text content of a specific SEC filing document.
    Returns truncated text (first 6000 chars) for LLM context.
    """
    try:
        acc_clean = accession_number.replace("-", "")
        url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_clean}/{primary_document}"
        resp = httpx.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()

        content = resp.text

        # Strip HTML tags if present
        if "<html" in content.lower() or "<body" in content.lower():
            content = re.sub(r"<[^>]+>", " ", content)
            content = re.sub(r"&[a-zA-Z]+;", " ", content)
            content = re.sub(r"\s+", " ", content).strip()

        # Extract business description and risk factors sections
        sections = _extract_key_sections(content)
        return sections[:6000]
    except Exception as exc:
        logger.error(f"[sec_tools] get_filing_text({accession_number}): {exc}")
        return ""


def _extract_key_sections(text: str) -> str:
    """
    Try to extract 'Item 1: Business' and 'Item 1A: Risk Factors' sections.
    Falls back to first N chars.
    """
    result_parts = []

    # Look for business description
    biz_match = re.search(
        r"item\s+1[.\s]+business(.*?)(?=item\s+1a|item\s+2|\Z)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if biz_match:
        result_parts.append("BUSINESS:\n" + biz_match.group(1)[:2000].strip())

    # Look for risk factors
    risk_match = re.search(
        r"item\s+1a[.\s]+risk\s+factors(.*?)(?=item\s+1b|item\s+2|\Z)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if risk_match:
        result_parts.append("RISK FACTORS:\n" + risk_match.group(1)[:2000].strip())

    if result_parts:
        return "\n\n".join(result_parts)

    # Fallback: first 4000 chars
    return text[:4000]


def get_latest_filing_summary(symbol: str) -> dict:
    """
    High-level function: get CIK, find latest 10-K and 10-Q, return text summaries.
    """
    try:
        cik = get_cik_for_ticker(symbol)
        if not cik:
            logger.warning(f"[sec_tools] Could not find CIK for {symbol}")
            return {"symbol": symbol, "error": "CIK not found"}

        filings = get_recent_filings(cik, form_types=["10-K", "10-Q"], limit=4)
        result = {"symbol": symbol, "cik": cik, "filings": []}

        for filing in filings[:2]:  # get text for first 2 filings
            text = ""
            if filing.get("primary_document") and filing.get("accession_number"):
                text = get_filing_text(
                    cik,
                    filing["accession_number"],
                    filing["primary_document"],
                )
            result["filings"].append({
                "form": filing["form"],
                "filed": filing["filed"],
                "text_excerpt": text[:3000],
            })

        return result
    except Exception as exc:
        logger.error(f"[sec_tools] get_latest_filing_summary({symbol}): {exc}")
        return {"symbol": symbol, "error": str(exc)}
