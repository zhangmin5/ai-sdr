"""Tests for Lead Enrichment System."""
import pytest
from app.services.enrichment import LeadEnricher


class TestLeadEnricher:
    """Test the LeadEnricher class."""

    def test_enrich_lead_with_insurance_industry(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "平安保险",
            "industry": "保险",
            "email": "test@pingan.com",
        })
        assert "company_size" in result
        assert "revenue_range" in result
        assert "tech_stack" in result
        assert "funding_stage" in result
        assert result["company_size"] == "1000-5000人"
        assert result["funding_stage"] == "已上市"

    def test_enrich_lead_with_finance_industry(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "蚂蚁金融",
            "industry": "金融",
        })
        assert result["company_size"] == "5000-10000人"
        assert result["funding_stage"] == "D轮"

    def test_enrich_lead_with_bank_industry(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "招商银行",
            "industry": "银行",
        })
        assert result["company_size"] == "10000+人"
        assert result["funding_stage"] == "已上市"

    def test_enrich_lead_with_securities_industry(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "中信证券",
            "industry": "证券",
        })
        assert "company_size" in result
        assert result["funding_stage"] == "已上市"

    def test_enrich_lead_by_company_name_suffix(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "某某银行",
            "industry": "",
        })
        assert result["company_size"] == "10000+人"

    def test_enrich_lead_by_company_name_tech_suffix(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "某某科技",
            "industry": "",
        })
        # "科技" maps to "金融" mock data
        assert "company_size" in result

    def test_enrich_lead_by_email_domain(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "Unknown Corp",
            "email": "test@mycompany.com",
        })
        assert "company_size" in result
        assert result["website"] == "https://www.mycompany.com"

    def test_enrich_lead_default_fallback(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "Unknown Corp",
            "industry": "制造",
            "email": "test@unknown.xyz",
        })
        assert result["company_size"] == "100-500人"
        assert result["funding_stage"] == "A轮"

    def test_enrich_lead_returns_key_contacts(self):
        enricher = LeadEnricher(mock=True)
        result = enricher.enrich_lead({
            "company_name": "平安保险",
            "industry": "保险",
        })
        assert "key_contacts" in result
        assert isinstance(result["key_contacts"], list)

    def test_enrich_lead_real_mode_falls_back_to_mock(self):
        enricher = LeadEnricher(mock=False)
        result = enricher.enrich_lead({
            "company_name": "平安保险",
            "industry": "保险",
        })
        # Real mode falls back to mock when no API configured
        assert "company_size" in result


class TestEnrichmentEndpoints:
    """Test the enrichment API endpoints."""

    def test_enrich_single_lead(self, client):
        # Create a lead first
        resp = client.post("/api/leads/", json={
            "company_name": "平安保险",
            "contact_name": "张伟",
            "email": "zhangwei@pingan.com",
            "industry": "保险",
        })
        assert resp.status_code == 200
        lead_id = resp.json()["id"]

        # Enrich it
        resp = client.post(f"/api/leads/{lead_id}/enrich")
        assert resp.status_code == 200
        data = resp.json()
        assert data["lead_id"] == lead_id
        assert data["status"] == "enriched"
        assert "company_size" in data["enriched_data"]
        assert "revenue_range" in data["enriched_data"]
        assert "tech_stack" in data["enriched_data"]

    def test_enrich_lead_updates_lead_record(self, client):
        resp = client.post("/api/leads/", json={
            "company_name": "中国人寿",
            "contact_name": "李芳",
            "email": "lifang@chinalife.cn",
            "industry": "保险",
        })
        lead_id = resp.json()["id"]

        # Enrich
        client.post(f"/api/leads/{lead_id}/enrich")

        # Check lead is updated
        resp = client.get(f"/api/leads/{lead_id}")
        data = resp.json()
        assert data["company_size"] is not None
        assert data["revenue_range"] is not None
        assert data["tech_stack"] is not None
        assert data["funding_stage"] is not None

    def test_enrich_lead_not_found(self, client):
        resp = client.post("/api/leads/99999/enrich")
        assert resp.status_code == 404

    def test_batch_enrich_leads(self, client):
        # Create leads
        ids = []
        for i, (name, email, ind) in enumerate([
            ("平安保险", "test1@pingan.com", "保险"),
            ("蚂蚁集团", "test2@antgroup.com", "金融"),
            ("招商银行", "test3@cmbchina.com", "银行"),
        ]):
            resp = client.post("/api/leads/", json={
                "company_name": name,
                "contact_name": f"测试{i}",
                "email": email,
                "industry": ind,
            })
            ids.append(resp.json()["id"])

        # Batch enrich
        resp = client.post("/api/leads/batch-enrich", json={"lead_ids": ids})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 3
        for item in data:
            assert item["status"] == "enriched"
            assert "company_size" in item["enriched_data"]

    def test_batch_enrich_skips_missing_leads(self, client):
        resp = client.post("/api/leads/", json={
            "company_name": "Test",
            "contact_name": "T",
            "email": "t@test.com",
        })
        lead_id = resp.json()["id"]

        resp = client.post("/api/leads/batch-enrich", json={
            "lead_ids": [lead_id, 99999],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1

    def test_enrich_lead_with_finance_industry(self, client):
        resp = client.post("/api/leads/", json={
            "company_name": "蚂蚁集团",
            "contact_name": "陈明",
            "email": "chenming@antgroup.com",
            "industry": "金融",
        })
        lead_id = resp.json()["id"]

        resp = client.post(f"/api/leads/{lead_id}/enrich")
        data = resp.json()
        assert data["enriched_data"]["company_size"] == "5000-10000人"
        assert data["enriched_data"]["funding_stage"] == "D轮"
