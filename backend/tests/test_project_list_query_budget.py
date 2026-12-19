import uuid

from sqlalchemy import event
from fastapi.testclient import TestClient

import database.models as models
from main import app


def test_project_list_query_count_does_not_grow_with_project_count():
    client = TestClient(app)
    project_ids = []
    for index in range(1):
        response = client.post(
            "/projects",
            json={"name": f"Query Budget {index}", "description": "aggregate query regression"},
        )
        assert response.status_code == 200
        project_ids.append(response.json()["id"])

    select_statements = []

    def count_selects(_connection, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            select_statements.append(statement)

    event.listen(models.engine, "before_cursor_execute", count_selects)
    try:
        one_project_response = client.get("/projects")
        one_project_count = len(select_statements)
        select_statements.clear()

        for index in range(7):
            response = client.post(
                "/projects",
                json={
                    "name": f"Query Budget {uuid.uuid4()}",
                    "description": f"additional project {index}",
                },
            )
            assert response.status_code == 200
            project_ids.append(response.json()["id"])

        select_statements.clear()
        many_projects_response = client.get("/projects")
        many_project_count = len(select_statements)
    finally:
        event.remove(models.engine, "before_cursor_execute", count_selects)
        for project_id in project_ids:
            client.delete(f"/projects/{project_id}")

    assert one_project_response.status_code == 200
    initial_projects = one_project_response.json()
    initial_project_count = len(initial_projects)
    assert any(project["id"] == project_ids[0] for project in initial_projects)
    assert many_projects_response.status_code == 200
    assert len(many_projects_response.json()) == initial_project_count + 7
    assert one_project_count <= 6
    assert many_project_count == one_project_count
