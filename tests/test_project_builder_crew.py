from crews.project_builder_crew import ProjectBuilderCrew


def test_parse_files_from_plan():
    crew = ProjectBuilderCrew()
    plan = """
Project Name:
todo_api

Files To Create:
1. app.py - FastAPI entrypoint
2. models.py - data models
3. README.md - docs

Build Steps:
1. scaffold
"""
    files = crew._parse_files_from_plan(plan)
    assert len(files) == 3
    assert files[0][0] == "app.py"


def test_parse_project_name():
    crew = ProjectBuilderCrew()
    name = crew._parse_project_name("Project Name:\nmy_cool_app\n\nModules:")
    assert name == "my_cool_app"
