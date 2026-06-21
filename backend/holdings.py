"""Holdings persistence — JSON file storage + Pydantic models."""
from __future__ import annotations
import json, os
from pydantic import BaseModel
from typing import Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)


def _holdings_path(market: str) -> str:
    return os.path.join(DATA_DIR, f"holdings_{market}.json")


def load_holdings(market: str) -> list:
    p = _holdings_path(market)
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def save_holdings(market: str, data: list):
    with open(_holdings_path(market), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class Holding(BaseModel):
    id: str
    name: str
    ticker: str
    category: str
    shares: float
    avgCost: float
    currentPrice: float
    notes: Optional[str] = ""


class HoldingList(BaseModel):
    holdings: list[Holding]


class AIAnalysisRequest(BaseModel):
    usHoldings: list[dict] = []
    cnHoldings: list[dict] = []
    fxRate: float = 7.25
    summary: dict = {}
