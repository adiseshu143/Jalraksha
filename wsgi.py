"""
WSGI entrypoint for Render, Gunicorn, Heroku, and standard production web servers.
Exposes the Flask 'app' instance.
"""
from run import app

if __name__ == '__main__':
    app.run()
