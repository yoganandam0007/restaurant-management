"""WSGI entrypoint for production servers (Gunicorn, PythonAnywhere, Render)."""

from app import create_app

app = create_app()
application = app
