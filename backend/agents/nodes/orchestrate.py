"""
Orchestrate node — load watchlist config and initialise state.
"""
from __future__ import annotations

import os
from pathlib import Path

import yaml
from loguru import logger

from models.state import AnalysisState


def orchestrate_node(state: AnalysisState) -> AnalysisState:
    """
    Read config/watchlist.yaml, set watchlist symbols in state.
    If target_symbol is set (single-stock mode), filter to just that symbol.
    """
    logger.info("[Orchestrate] Starting analysis pipeline")

    try:
        # Locate watchlist.yaml relative to this file or via env
        config_path = os.getenv(
            "WATCHLIST_CONFIG_PATH",
            str(Path(__file__).parent.parent.parent / "config" / "watchlist.yaml"),
        )

        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        watchlist_entries: list[dict] = config.get("watchlist", [])
        all_symbols = [entry["symbol"] for entry in watchlist_entries]

        if state.target_symbol:
            # Single-stock mode: only analyse the requested symbol
            target = state.target_symbol.upper()
            if target in all_symbols:
                symbols = [target]
            else:
                # Still run it even if not in official watchlist
                logger.warning(
                    f"[Orchestrate] {target} not in watchlist — running ad-hoc analysis"
                )
                symbols = [target]
            logger.info(f"[Orchestrate] Single-stock mode for {target}")
        else:
            symbols = all_symbols
            logger.info(f"[Orchestrate] Full watchlist mode: {symbols}")

        return AnalysisState(
            **{
                **state.model_dump(),
                "watchlist": symbols,
            }
        )

    except FileNotFoundError as exc:
        msg = f"[Orchestrate] watchlist.yaml not found: {exc}"
        logger.error(msg)
        return AnalysisState(
            **{
                **state.model_dump(),
                "error_log": state.error_log + [msg],
            }
        )
    except Exception as exc:
        msg = f"[Orchestrate] Unexpected error: {exc}"
        logger.error(msg)
        return AnalysisState(
            **{
                **state.model_dump(),
                "error_log": state.error_log + [msg],
            }
        )
