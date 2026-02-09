"""Full tracking universe — companies, tickers, CIKs, and categories."""

from dataclasses import dataclass


@dataclass
class TrackedEntity:
    name: str
    ticker: str | None = None
    cik: str | None = None
    category: str = ""
    tier: int = 1


# ---------------------------------------------------------------------------
# Tier 1 — Health AI & Infrastructure
# ---------------------------------------------------------------------------

HEALTH_AI_COMPANIES = [
    TrackedEntity("Hippocratic AI", category="health_ai"),
    TrackedEntity("Abridge", category="health_ai"),
    TrackedEntity("Ambience Healthcare", category="health_ai"),
    TrackedEntity("Nabla", category="health_ai"),
    TrackedEntity("Regard", category="health_ai"),
    TrackedEntity("Google DeepMind Health", "GOOGL", "1652044", "health_ai"),
    TrackedEntity("Microsoft Nuance DAX", "MSFT", "789019", "health_ai"),
    TrackedEntity("AWS HealthLake", "AMZN", "1018724", "health_ai"),
    TrackedEntity("Oracle Health", "ORCL", "1341439", "health_ai"),
]

EMR_VENDORS = [
    TrackedEntity("Epic Systems", category="emr"),
    TrackedEntity("Oracle Health (Cerner)", "ORCL", "1341439", "emr"),
    TrackedEntity("athenahealth", category="emr"),
    TrackedEntity("MEDITECH", category="emr"),
    TrackedEntity("Veeva Systems", "VEEV", "1393052", "emr"),
]

PROVIDER_SYSTEMS = [
    TrackedEntity("HCA Healthcare", "HCA", "860730", "provider"),
    TrackedEntity("CommonSpirit Health", category="provider"),
    TrackedEntity("Kaiser Permanente", category="provider"),
    TrackedEntity("Ascension", category="provider"),
    TrackedEntity("Providence", category="provider"),
    TrackedEntity("Mayo Clinic", category="provider"),
    TrackedEntity("Cleveland Clinic", category="provider"),
]

# ---------------------------------------------------------------------------
# Tier 2 — Important Market Context
# ---------------------------------------------------------------------------

PAYERS = [
    TrackedEntity("UnitedHealth Group", "UNH", "731766", "payer", 2),
    TrackedEntity("Elevance Health", "ELV", "1156039", "payer", 2),
    TrackedEntity("Cigna Group", "CI", "1739940", "payer", 2),
    TrackedEntity("CVS Health / Aetna", "CVS", "64803", "payer", 2),
    TrackedEntity("Humana", "HUM", "49071", "payer", 2),
    TrackedEntity("Molina Healthcare", "MOH", "1179929", "payer", 2),
    TrackedEntity("Centene", "CNC", "1071739", "payer", 2),
]

RCM_COMPANIES = [
    TrackedEntity("R1 RCM", "RCM", "1472595", "rcm", 2),
    TrackedEntity("Waystar", "WAY", "1990354", "rcm", 2),
    TrackedEntity("Ensemble Health Partners", category="rcm", tier=2),
    TrackedEntity("Availity", category="rcm", tier=2),
    TrackedEntity("Change Healthcare", category="rcm", tier=2),
]

HEALTH_DATA_COMPANIES = [
    TrackedEntity("Tempus AI", "TEM", "1786842", "health_data", 2),
    TrackedEntity("Flatiron Health", category="health_data", tier=2),
    TrackedEntity("Health Catalyst", "HCAT", "1809519", "health_data", 2),
    TrackedEntity("Truveta", category="health_data", tier=2),
    TrackedEntity("Veracyte", "VCYT", "1384101", "health_data", 2),
]

DIGITAL_HEALTH = [
    TrackedEntity("Teladoc Health", "TDOC", "1477449", "digital_health", 2),
    TrackedEntity("Amwell", "AMWL", "1393584", "digital_health", 2),
    TrackedEntity("Hims & Hers", "HIMS", "1773751", "digital_health", 2),
    TrackedEntity("Transcarent", category="digital_health", tier=2),
]

VBC_COMPANIES = [
    TrackedEntity("Aledade", category="vbc", tier=2),
    TrackedEntity("Oak Street Health (CVS)", category="vbc", tier=2),
    TrackedEntity("Privia Health", "PRVA", "1832640", "vbc", 2),
    TrackedEntity("Agilon Health", "AGL", "1824502", "vbc", 2),
]

# ---------------------------------------------------------------------------
# Tier 3 — Broader Intelligence
# ---------------------------------------------------------------------------

MENTAL_HEALTH = [
    TrackedEntity("Lyra Health", category="mental_health", tier=3),
    TrackedEntity("Spring Health", category="mental_health", tier=3),
    TrackedEntity("Headway", category="mental_health", tier=3),
]

PHARMA_AI = [
    TrackedEntity("Recursion Pharmaceuticals", "RXRX", "1601830", "pharma_ai", 3),
    TrackedEntity("Insilico Medicine", category="pharma_ai", tier=3),
    TrackedEntity("Isomorphic Labs", category="pharma_ai", tier=3),
]


def get_all_entities() -> list[TrackedEntity]:
    """Return all tracked entities across all categories."""
    return (
        HEALTH_AI_COMPANIES
        + EMR_VENDORS
        + PROVIDER_SYSTEMS
        + PAYERS
        + RCM_COMPANIES
        + HEALTH_DATA_COMPANIES
        + DIGITAL_HEALTH
        + VBC_COMPANIES
        + MENTAL_HEALTH
        + PHARMA_AI
    )


def get_public_tickers() -> list[str]:
    """Return tickers for all publicly traded tracked companies."""
    return [e.ticker for e in get_all_entities() if e.ticker]


def get_entities_with_cik() -> list[TrackedEntity]:
    """Return entities that have a CIK for SEC filing lookup."""
    return [e for e in get_all_entities() if e.cik]


def get_entities_by_category(category: str) -> list[TrackedEntity]:
    """Return entities for a given category."""
    return [e for e in get_all_entities() if e.category == category]


# Quick-access ticker list for market collector
ALL_TICKERS: list[str] = get_public_tickers()

# CIK-to-name mapping for SEC collector
CIK_MAP: dict[str, str] = {e.cik: e.name for e in get_entities_with_cik()}
