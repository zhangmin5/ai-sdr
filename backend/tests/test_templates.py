"""Tests for Template System."""
import pytest


class TestTemplateCRUD:
    """Test template CRUD operations."""

    def test_create_template(self, client):
        resp = client.post("/api/templates/", json={
            "name": "测试模板",
            "category": "outreach",
            "subject": "您好 {contact_name}",
            "body": "尊敬的{contact_name}，来自{company_name}的邀请。",
            "variables": ["contact_name", "company_name"],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "测试模板"
        assert data["category"] == "outreach"
        assert data["variables"] == ["contact_name", "company_name"]
        assert data["usage_count"] == 0

    def test_list_templates(self, client):
        # Create a couple templates
        client.post("/api/templates/", json={
            "name": "T1", "category": "outreach", "body": "Body 1",
        })
        client.post("/api/templates/", json={
            "name": "T2", "category": "followup", "body": "Body 2",
        })

        resp = client.get("/api/templates/")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 2

    def test_list_templates_by_category(self, client):
        client.post("/api/templates/", json={
            "name": "Outreach T", "category": "outreach", "body": "B",
        })
        client.post("/api/templates/", json={
            "name": "Followup T", "category": "followup", "body": "B",
        })

        resp = client.get("/api/templates/", params={"category": "outreach"})
        assert resp.status_code == 200
        for t in resp.json():
            assert t["category"] == "outreach"

    def test_get_template(self, client):
        create = client.post("/api/templates/", json={
            "name": "GetTest", "category": "outreach", "body": "Body",
        })
        tpl_id = create.json()["id"]

        resp = client.get(f"/api/templates/{tpl_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "GetTest"

    def test_get_template_not_found(self, client):
        resp = client.get("/api/templates/99999")
        assert resp.status_code == 404

    def test_update_template(self, client):
        create = client.post("/api/templates/", json={
            "name": "Original", "category": "outreach", "body": "Original body",
        })
        tpl_id = create.json()["id"]

        resp = client.put(f"/api/templates/{tpl_id}", json={
            "name": "Updated",
            "body": "Updated body",
        })
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated"
        assert resp.json()["body"] == "Updated body"

    def test_delete_template(self, client):
        create = client.post("/api/templates/", json={
            "name": "ToDelete", "category": "outreach", "body": "Bye",
        })
        tpl_id = create.json()["id"]

        resp = client.delete(f"/api/templates/{tpl_id}")
        assert resp.status_code == 200

        resp = client.get(f"/api/templates/{tpl_id}")
        assert resp.status_code == 404

    def test_delete_template_not_found(self, client):
        resp = client.delete("/api/templates/99999")
        assert resp.status_code == 404


class TestTemplateRender:
    """Test template rendering."""

    def test_render_template_basic(self, client):
        create = client.post("/api/templates/", json={
            "name": "Render Test",
            "category": "outreach",
            "subject": "Hi {contact_name}",
            "body": "Hello {contact_name}, welcome to {company_name}!",
            "variables": ["contact_name", "company_name"],
        })
        tpl_id = create.json()["id"]

        resp = client.post(f"/api/templates/{tpl_id}/render", json={
            "variables": {
                "contact_name": "张伟",
                "company_name": "平安保险",
            }
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["body"] == "Hello 张伟, welcome to 平安保险!"
        assert data["subject"] == "Hi 张伟"

    def test_render_template_missing_vars_unchanged(self, client):
        create = client.post("/api/templates/", json={
            "name": "Missing Var",
            "category": "outreach",
            "body": "Hi {contact_name} from {company_name}",
        })
        tpl_id = create.json()["id"]

        resp = client.post(f"/api/templates/{tpl_id}/render", json={
            "variables": {"contact_name": "Test"}
        })
        assert resp.status_code == 200
        # company_name should remain as placeholder
        assert "{company_name}" in resp.json()["body"]
        assert "Test" in resp.json()["body"]

    def test_render_template_increments_usage(self, client):
        create = client.post("/api/templates/", json={
            "name": "Usage Count",
            "category": "outreach",
            "body": "Hi {name}",
        })
        tpl_id = create.json()["id"]
        assert create.json()["usage_count"] == 0

        client.post(f"/api/templates/{tpl_id}/render", json={"variables": {"name": "A"}})
        client.post(f"/api/templates/{tpl_id}/render", json={"variables": {"name": "B"}})

        resp = client.get(f"/api/templates/{tpl_id}")
        assert resp.json()["usage_count"] == 2

    def test_render_template_no_subject(self, client):
        create = client.post("/api/templates/", json={
            "name": "No Subject",
            "category": "outreach",
            "body": "Just body {name}",
        })
        tpl_id = create.json()["id"]

        resp = client.post(f"/api/templates/{tpl_id}/render", json={
            "variables": {"name": "Test"},
        })
        assert resp.status_code == 200
        assert resp.json()["subject"] is None
        assert "Test" in resp.json()["body"]

    def test_render_template_not_found(self, client):
        resp = client.post("/api/templates/99999/render", json={"variables": {}})
        assert resp.status_code == 404


class TestTemplateCategories:
    """Test all template categories work."""

    @pytest.mark.parametrize("category", [
        "outreach", "followup", "meeting_invite", "thank_you",
    ])
    def test_create_each_category(self, client, category):
        resp = client.post("/api/templates/", json={
            "name": f"Cat-{category}",
            "category": category,
            "body": f"Body for {category}",
        })
        assert resp.status_code == 200
        assert resp.json()["category"] == category

    def test_create_invalid_category(self, client):
        resp = client.post("/api/templates/", json={
            "name": "Bad Cat",
            "category": "invalid",
            "body": "Body",
        })
        assert resp.status_code == 422


class TestTemplateRendererUnit:
    """Unit tests for the template renderer function."""

    def test_render_simple(self):
        from app.services.template_renderer import render_template
        result = render_template("Hello {name}", {"name": "World"})
        assert result == "Hello World"

    def test_render_multiple_vars(self):
        from app.services.template_renderer import render_template
        result = render_template(
            "{greeting} {name}, welcome to {place}!",
            {"greeting": "Hi", "name": "Alice", "place": "Wonderland"},
        )
        assert result == "Hi Alice, welcome to Wonderland!"

    def test_render_missing_var_preserved(self):
        from app.services.template_renderer import render_template
        result = render_template("Hi {name} from {place}", {"name": "Bob"})
        assert result == "Hi Bob from {place}"

    def test_render_empty_string(self):
        from app.services.template_renderer import render_template
        result = render_template("", {"key": "val"})
        assert result == ""

    def test_render_no_placeholders(self):
        from app.services.template_renderer import render_template
        result = render_template("No placeholders", {"key": "val"})
        assert result == "No placeholders"

    def test_render_numeric_value(self):
        from app.services.template_renderer import render_template
        result = render_template("Count: {n}", {"n": 42})
        assert result == "Count: 42"
