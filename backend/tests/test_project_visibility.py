from sqlalchemy import create_engine, text
from fastapi.testclient import TestClient

import database.models as models
from main import app


def test_project_list_excludes_templates_and_includes_new_user_projects():
    client = TestClient(app)
    user_response = client.post(
        "/projects",
        json={"name": "My Screenplay", "description": "A user project"},
    )
    template_response = client.post(
        "/projects",
        json={"name": "Legacy Sample", "description": "A sample template"},
    )
    assert user_response.status_code == 200
    assert template_response.status_code == 200

    db = models.SessionLocal()
    try:
        template = db.get(models.Project, template_response.json()["id"])
        assert template is not None
        template.project_type = "template"
        db.commit()
    finally:
        db.close()

    try:
        response = client.get("/projects")
        assert response.status_code == 200
        listed_ids = {project["id"] for project in response.json()}
        assert user_response.json()["id"] in listed_ids
        assert template_response.json()["id"] not in listed_ids
    finally:
        client.delete(f"/projects/{user_response.json()['id']}")
        client.delete(f"/projects/{template_response.json()['id']}")


def test_legacy_sample_projects_are_classified_during_migration(tmp_path, monkeypatch):
    legacy_engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    with legacy_engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE projects (id VARCHAR PRIMARY KEY, name VARCHAR NOT NULL, "
            "description TEXT, created_at DATETIME)"
        ))
        connection.execute(text(
            "CREATE TABLE scripts (id VARCHAR PRIMARY KEY, project_id VARCHAR, "
            "content TEXT NOT NULL, filename VARCHAR)"
        ))
        connection.execute(text(
            "INSERT INTO projects (id, name, description) VALUES "
            "('sample-id', 'The Alchemist''s Horizon', 'example'), "
            "('user-id', 'My Feature', 'original screenplay'), "
            "('default-id', 'New Storyboard Project', 'AI Screenplay Analysis'), "
            "('test-id', 'trav', 't')"
        ))
        connection.execute(text(
            "INSERT INTO scripts (id, project_id, content, filename) "
            "VALUES ('script-id', 'sample-id', '...', '10_story_doctor_15_beats.fountain')"
        ))

    monkeypatch.setattr(models, "engine", legacy_engine)
    try:
        models.init_db(example_filenames={"10_story_doctor_15_beats.fountain"})
        with legacy_engine.connect() as connection:
            projects = dict(connection.execute(
                text("SELECT id, project_type FROM projects")
            ).all())
        assert projects == {
            "sample-id": "template",
            "user-id": "user",
            "default-id": "template",
            "test-id": "template",
        }
    finally:
        legacy_engine.dispose()
