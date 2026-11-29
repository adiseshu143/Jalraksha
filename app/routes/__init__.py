from app.routes.public import public_bp
from app.routes.reports import reports_bp
from app.routes.survey import survey_bp
from app.routes.admin import admin_bp
from app.routes.user import user_bp, user_login_required

__all__ = ['public_bp', 'reports_bp', 'survey_bp', 'admin_bp', 'user_bp', 'user_login_required']
