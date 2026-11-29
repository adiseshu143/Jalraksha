import os
from dotenv import load_dotenv
from app import create_app, db

# Load local environment variables from .env file (override existing)
load_dotenv(override=True)

app = create_app()

# Auto-initialize SQLite database tables on startup if not yet created
with app.app_context():
    db.create_all()
    from app.models import AdminUser
    if not AdminUser.query.first():
        default_user = os.environ.get('DEFAULT_ADMIN_USER', 'admin')
        default_pass = os.environ.get('DEFAULT_ADMIN_PASSWORD', 'Admin@12345')
        admin = AdminUser(username=default_user)
        admin.set_password(default_pass)
        db.session.add(admin)
        db.session.commit()

if __name__ == '__main__':
    debug_mode = os.environ.get('DEBUG', 'True').lower() in ('true', '1', 't')
    port = int(os.environ.get('PORT', 5000))
    print(f"\n=======================================================")
    print(f" JalRakshak — Water Conservation & Wastage Reporting")
    print(f" Local URL: http://localhost:{port} or http://127.0.0.1:{port}")
    print(f" Administrator Login: http://localhost:{port}/admin/login")
    print(f"=======================================================\n")
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
