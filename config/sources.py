"""Data source configuration — RSS feeds, API endpoints, and search terms."""

# ---------------------------------------------------------------------------
# RSS Feeds — Healthcare news
# ---------------------------------------------------------------------------

NEWS_RSS_FEEDS: dict[str, str] = {
    "STAT News": "https://www.statnews.com/feed/",
    "Fierce Healthcare": "https://www.fiercehealthcare.com/rss/xml",
    "Modern Healthcare": "https://www.modernhealthcare.com/section/rss",
    "Healthcare IT News": "https://www.healthcareitnews.com/feed",
    "Healthcare Dive": "https://www.healthcaredive.com/feeds/news/",
    "Beckers Hospital Review": "https://www.beckershospitalreview.com/feed.xml",
    "MobiHealthNews": "https://www.mobihealthnews.com/feed",
    "Health Affairs Blog": "https://www.healthaffairs.org/do/section/blog/rss",
}

# ---------------------------------------------------------------------------
# Funding / VC RSS Feeds
# ---------------------------------------------------------------------------

FUNDING_RSS_FEEDS: dict[str, str] = {
    "TechCrunch Health": "https://techcrunch.com/category/health/feed/",
    "Rock Health": "https://rockhealth.com/feed/",
    "Fierce Biotech": "https://www.fiercebiotech.com/rss/xml",
}

# ---------------------------------------------------------------------------
# Federal Register API
# ---------------------------------------------------------------------------

FEDERAL_REGISTER_BASE_URL = "https://www.federalregister.gov/api/v1"

# Agencies to monitor for healthcare regulation
FEDERAL_REGISTER_AGENCIES: list[str] = [
    "health-and-human-services-department",
    "centers-for-medicare-medicaid-services",
    "food-and-drug-administration",
    "national-coordinator-for-health-information-technology",
]

# Search terms for Federal Register
FEDERAL_REGISTER_SEARCH_TERMS: list[str] = [
    "artificial intelligence health",
    "machine learning medical",
    "health information technology",
    "interoperability",
    "prior authorization",
    "telehealth",
    "hospital at home",
    "value based care",
]

# ---------------------------------------------------------------------------
# PubMed / NCBI
# ---------------------------------------------------------------------------

PUBMED_SEARCH_QUERIES: list[str] = [
    '("artificial intelligence" OR "machine learning" OR "deep learning") AND ("healthcare" OR "clinical")',
    '"large language model" AND ("medical" OR "health")',
    '"clinical decision support" AND "AI"',
    '"natural language processing" AND "electronic health record"',
    '"FHIR" AND ("artificial intelligence" OR "interoperability")',
]

PUBMED_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

# ---------------------------------------------------------------------------
# SEC EDGAR
# ---------------------------------------------------------------------------

SEC_FILING_TYPES: list[str] = ["10-K", "10-Q", "8-K"]

# ---------------------------------------------------------------------------
# Keywords for relevance scoring
# ---------------------------------------------------------------------------

HIGH_SIGNAL_KEYWORDS: list[str] = [
    "artificial intelligence",
    "machine learning",
    "generative AI",
    "large language model",
    "ambient listening",
    "clinical documentation",
    "prior authorization",
    "revenue cycle",
    "FHIR",
    "interoperability",
    "TEFCA",
    "value-based care",
    "hospital at home",
    "telehealth",
    "remote patient monitoring",
    "FDA clearance",
    "510(k)",
    "HIPAA",
    "cybersecurity",
    "health equity",
    "workforce shortage",
    "nurse staffing",
    "Epic",
    "Oracle Health",
    "Cerner",
]

# Categories for content classification
CONTENT_CATEGORIES: list[str] = [
    "health_ai",
    "regulation",
    "earnings",
    "funding",
    "emr",
    "payer",
    "provider",
    "cybersecurity",
    "workforce",
    "policy",
    "research",
    "interoperability",
    "digital_health",
    "pharma_ai",
]
