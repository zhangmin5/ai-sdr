"""Lead Enrichment Service - enriches leads with company/contact data."""
import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

# Mock company data patterns for Chinese insurance/finance industry
_MOCK_COMPANY_DB: dict[str, dict] = {
    "保险": {
        "company_size": "1000-5000人",
        "revenue_range": "10亿-50亿元",
        "tech_stack": ["Java", "Spring Boot", "MySQL", "Redis", "Kafka"],
        "funding_stage": "已上市",
        "website": "https://example-insurance.com",
        "description": "大型保险企业，主营人寿保险、财产保险、健康保险等业务。",
        "key_contacts": [
            {"name": "技术总监", "title": "CTO", "email": "cto@example.com"},
            {"name": "市场总监", "title": "CMO", "email": "cmo@example.com"},
        ],
    },
    "金融": {
        "company_size": "5000-10000人",
        "revenue_range": "50亿-100亿元",
        "tech_stack": ["Python", "Go", "Kubernetes", "PostgreSQL", "ElasticSearch"],
        "funding_stage": "D轮",
        "website": "https://example-fintech.com",
        "description": "领先的金融科技公司，提供智能投顾、风控系统和数字支付解决方案。",
        "key_contacts": [
            {"name": "产品VP", "title": "VP Product", "email": "vp@example.com"},
        ],
    },
    "银行": {
        "company_size": "10000+人",
        "revenue_range": "100亿+元",
        "tech_stack": ["Java", "Oracle", "Redis", "MQ", "Dubbo"],
        "funding_stage": "已上市",
        "website": "https://example-bank.com",
        "description": "全国性股份制商业银行，致力于数字化转型和金融创新。",
        "key_contacts": [
            {"name": "数字银行总监", "title": "Director", "email": "director@example.com"},
        ],
    },
    "证券": {
        "company_size": "1000-3000人",
        "revenue_range": "5亿-20亿元",
        "tech_stack": ["C++", "Python", "Kafka", "Redis", "FPGA"],
        "funding_stage": "已上市",
        "website": "https://example-securities.com",
        "description": "综合性证券公司，提供证券经纪、投资银行和资产管理服务。",
        "key_contacts": [
            {"name": "IT总经理", "title": "GM IT", "email": "gm@example.com"},
        ],
    },
}

_DEFAULT_ENRICHMENT = {
    "company_size": "100-500人",
    "revenue_range": "1000万-5000万元",
    "tech_stack": ["Python", "React", "PostgreSQL"],
    "funding_stage": "A轮",
    "website": "",
    "description": "成长型企业，业务稳步发展中。",
    "key_contacts": [],
}


class LeadEnricher:
    """Enrich leads with company and contact information.

    In mock mode, returns realistic data based on industry/company patterns.
    In real mode, would call TianYanCha/Apollo-like APIs.
    """

    def __init__(self, mock: bool = True, api_key: Optional[str] = None):
        self.mock = mock
        self.api_key = api_key

    def enrich_lead(self, lead_data: dict) -> dict:
        """Enrich a single lead with company data.

        Args:
            lead_data: Dict with company_name, email, and/or industry.

        Returns:
            Enriched data dict with company_size, revenue_range, tech_stack,
            funding_stage, website, description, key_contacts.
        """
        if self.mock:
            return self._mock_enrich(lead_data)
        return self._real_enrich(lead_data)

    def _mock_enrich(self, lead_data: dict) -> dict:
        """Return realistic mock enrichment data based on company patterns."""
        company_name = lead_data.get("company_name", "") or ""
        industry = lead_data.get("industry", "") or ""
        email = lead_data.get("email", "") or ""

        # Try to match by industry
        for industry_key, data in _MOCK_COMPANY_DB.items():
            if industry_key in industry or industry_key in company_name:
                result = dict(data)
                # Customize website based on company name
                if company_name:
                    slug = re.sub(r"[^a-zA-Z0-9]", "", company_name[:20]).lower()
                    result["website"] = f"https://www.{slug}.com" if slug else result["website"]
                return result

        # Try to guess from company name suffixes
        name_hints = {
            "银行": "银行",
            "保险": "保险",
            "证券": "证券",
            "金融": "金融",
            "科技": "金融",
            "集团": "金融",
        }
        for suffix, ind in name_hints.items():
            if suffix in company_name:
                return dict(_MOCK_COMPANY_DB.get(ind, _DEFAULT_ENRICHMENT))

        # Try to derive from email domain
        if email and "@" in email:
            domain = email.split("@")[1]
            result = dict(_DEFAULT_ENRICHMENT)
            result["website"] = f"https://www.{domain}"
            return result

        return dict(_DEFAULT_ENRICHMENT)

    def _real_enrich(self, lead_data: dict) -> dict:
        """Placeholder for real API enrichment (TianYanCha/Apollo/etc)."""
        company_name = lead_data.get("company_name", "")
        logger.info(f"Real enrichment for {company_name} - not implemented, using mock fallback")
        return self._mock_enrich(lead_data)
