"""Tests for Multi-tenant Team System - CRUD, members, usage."""
import pytest


class TestTeamCRUD:
    def test_create_team(self, client):
        resp = client.post("/api/teams/", json={
            "name": "测试团队",
            "slug": "test-team",
            "plan": "pro",
            "max_members": 10,
            "max_leads": 1000,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "测试团队"
        assert data["slug"] == "test-team"
        assert data["plan"] == "pro"
        assert data["max_members"] == 10
        assert data["max_leads"] == 1000
        assert "id" in data

    def test_create_team_duplicate_slug(self, client):
        client.post("/api/teams/", json={"name": "Team1", "slug": "dup-slug"})
        resp = client.post("/api/teams/", json={"name": "Team2", "slug": "dup-slug"})
        assert resp.status_code == 400

    def test_list_teams(self, client):
        client.post("/api/teams/", json={"name": "Team A", "slug": "team-a"})
        client.post("/api/teams/", json={"name": "Team B", "slug": "team-b"})
        resp = client.get("/api/teams/")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 2

    def test_get_team(self, client):
        create = client.post("/api/teams/", json={"name": "Get Team", "slug": "get-team"})
        team_id = create.json()["id"]
        resp = client.get(f"/api/teams/{team_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Get Team"
        assert "members" in resp.json()

    def test_get_team_not_found(self, client):
        resp = client.get("/api/teams/9999")
        assert resp.status_code == 404

    def test_update_team(self, client):
        create = client.post("/api/teams/", json={"name": "Old", "slug": "update-team"})
        team_id = create.json()["id"]
        resp = client.put(f"/api/teams/{team_id}", json={
            "name": "Updated",
            "max_members": 20,
        })
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated"
        assert resp.json()["max_members"] == 20

    def test_delete_team(self, client):
        create = client.post("/api/teams/", json={"name": "Delete", "slug": "delete-team"})
        team_id = create.json()["id"]
        resp = client.delete(f"/api/teams/{team_id}")
        assert resp.status_code == 200
        resp = client.get(f"/api/teams/{team_id}")
        assert resp.status_code == 404

    def test_update_team_duplicate_slug(self, client):
        client.post("/api/teams/", json={"name": "TeamX", "slug": "slug-x"})
        create = client.post("/api/teams/", json={"name": "TeamY", "slug": "slug-y"})
        team_id = create.json()["id"]
        resp = client.put(f"/api/teams/{team_id}", json={"slug": "slug-x"})
        assert resp.status_code == 400


class TestTeamMembers:
    def _create_team(self, client):
        resp = client.post("/api/teams/", json={
            "name": "Member Team", "slug": "member-team", "max_members": 5,
        })
        return resp.json()["id"]

    def test_add_member(self, client):
        team_id = self._create_team(client)
        resp = client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "张三",
            "email": "zhangsan@example.com",
            "role": "admin",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_name"] == "张三"
        assert data["email"] == "zhangsan@example.com"
        assert data["role"] == "admin"
        assert data["is_active"] is True

    def test_add_member_default_role(self, client):
        team_id = self._create_team(client)
        resp = client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "李四",
            "email": "lisi@example.com",
        })
        assert resp.status_code == 200
        assert resp.json()["role"] == "member"

    def test_list_members(self, client):
        team_id = self._create_team(client)
        client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "A", "email": "a@example.com",
        })
        client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "B", "email": "b@example.com",
        })
        resp = client.get(f"/api/teams/{team_id}/members")
        assert resp.status_code == 200
        assert len(resp.json()) >= 2

    def test_remove_member(self, client):
        team_id = self._create_team(client)
        create = client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "Remove", "email": "remove@example.com",
        })
        member_id = create.json()["id"]
        resp = client.delete(f"/api/teams/{team_id}/members/{member_id}")
        assert resp.status_code == 200

    def test_update_member_role(self, client):
        team_id = self._create_team(client)
        create = client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "Update", "email": "update@example.com",
        })
        member_id = create.json()["id"]
        resp = client.put(f"/api/teams/{team_id}/members/{member_id}", json={
            "role": "admin",
        })
        assert resp.status_code == 200
        assert resp.json()["role"] == "admin"

    def test_update_member_not_found(self, client):
        team_id = self._create_team(client)
        resp = client.put(f"/api/teams/{team_id}/members/9999", json={"role": "admin"})
        assert resp.status_code == 404

    def test_add_member_limit_reached(self, client):
        # Create team with max_members=1
        resp = client.post("/api/teams/", json={
            "name": "Small Team", "slug": "small-team", "max_members": 1,
        })
        team_id = resp.json()["id"]
        # Add first member
        client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "First", "email": "first@example.com",
        })
        # Try to add second
        resp = client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "Second", "email": "second@example.com",
        })
        assert resp.status_code == 400


class TestTeamUsage:
    def test_get_usage(self, client):
        resp = client.post("/api/teams/", json={
            "name": "Usage Team", "slug": "usage-team", "max_members": 10, "max_leads": 500,
        })
        team_id = resp.json()["id"]
        client.post(f"/api/teams/{team_id}/members", json={
            "user_name": "User1", "email": "user1@example.com",
        })
        resp = client.get(f"/api/teams/{team_id}/usage")
        assert resp.status_code == 200
        data = resp.json()
        assert data["member_count"] >= 1
        assert data["max_members"] == 10
        assert "lead_count" in data
        assert data["max_leads"] == 500

    def test_get_usage_not_found(self, client):
        resp = client.get("/api/teams/9999/usage")
        assert resp.status_code == 404
