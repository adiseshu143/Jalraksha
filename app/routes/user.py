from datetime import datetime, timezone
from functools import wraps
from flask import (
    Blueprint, render_template, redirect, url_for,
    flash, request, session, jsonify, current_app
)
from app.extensions import db
from app.models import CommunityUser, WaterReport

user_bp = Blueprint('user', __name__, url_prefix='/user')


def user_login_required(f):
    """Decorator to protect routes requiring an authenticated community member."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('user_id'):
            flash("Please sign in with your community account to access this page.", "info")
            next_url = request.full_path if request.method == 'GET' else request.path
            return redirect(url_for('user.login', next=next_url))
        return f(*args, **kwargs)
    return decorated_function


@user_bp.route('/login', methods=['GET'])
def login():
    """User Sign In page with Firebase Web Authentication."""
    if session.get('user_id'):
        next_page = request.args.get('next')
        if next_page and not next_page.startswith('/admin'):
            return redirect(next_page)
        return redirect(url_for('user.my_reports'))

    return render_template(
        'user/login.html',
        next=request.args.get('next', '')
    )


@user_bp.route('/register', methods=['GET'])
def register():
    """User Sign Up page with Firebase Web Authentication."""
    if session.get('user_id'):
        return redirect(url_for('user.my_reports'))

    return render_template(
        'user/register.html',
        next=request.args.get('next', '')
    )


@user_bp.route('/session-login', methods=['POST'])
def session_login():
    """
    AJAX endpoint called by the frontend Firebase SDK after successful authentication.
    Syncs the user profile into the local SQLite database and establishes the Flask session.
    """
    data = request.get_json(silent=True) or {}
    uid = (data.get('uid') or '').strip()
    email = (data.get('email') or '').strip().lower()
    display_name = (data.get('displayName') or '').strip()
    next_page = (data.get('next') or '').strip()

    if not uid:
        return jsonify({'success': False, 'error': 'Missing authentication identifier.'}), 400

    # Establish user session
    session['user_id'] = uid
    session['user_email'] = email
    session['user_name'] = display_name or (email.split('@')[0] if email else 'Community Member')
    session.permanent = True

    # Sync profile with local SQLite CommunityUser record
    try:
        user = CommunityUser.query.filter_by(firebase_uid=uid).first()
        if not user:
            user = CommunityUser(
                firebase_uid=uid,
                email=email if email else None,
                display_name=display_name if display_name else None,
                last_login_at=datetime.now(timezone.utc)
            )
            db.session.add(user)
        else:
            if email:
                user.email = email
            if display_name:
                user.display_name = display_name
            user.last_login_at = datetime.now(timezone.utc)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error syncing CommunityUser: {e}")

    # Determine redirect destination
    target_url = url_for('reports.new_report')
    if next_page and not next_page.startswith('/admin') and not next_page.startswith('http'):
        target_url = next_page
    elif not next_page:
        target_url = url_for('user.my_reports')

    flash(f"Welcome, {session['user_name']}!", "success")
    return jsonify({
        'success': True,
        'redirect_url': target_url
    })


@user_bp.route('/dev-login', methods=['POST'])
def dev_login():
    """
    Quick local development login helper when Firebase keys are not yet configured in .env.
    Enables testing damage report submission without external network requests.
    """
    email = (request.form.get('email') or 'community.reporter@example.com').strip().lower()
    name = (request.form.get('name') or email.split('@')[0]).strip()
    next_page = request.form.get('next', '').strip()

    # Create deterministic local test UID
    dev_uid = f"dev-{abs(hash(email)) % 1000000:06d}"

    session['user_id'] = dev_uid
    session['user_email'] = email
    session['user_name'] = name
    session.permanent = True

    # Sync with local DB
    user = CommunityUser.query.filter_by(firebase_uid=dev_uid).first()
    if not user:
        user = CommunityUser(
            firebase_uid=dev_uid,
            email=email,
            display_name=name,
            last_login_at=datetime.now(timezone.utc)
        )
        db.session.add(user)
    else:
        user.last_login_at = datetime.now(timezone.utc)
    db.session.commit()

    flash(f"Signed in as {name} (Local Test Mode).", "success")

    if next_page and not next_page.startswith('/admin') and not next_page.startswith('http'):
        return redirect(next_page)
    return redirect(url_for('user.my_reports'))


@user_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    """Sign out the current community member."""
    session.pop('user_id', None)
    session.pop('user_email', None)
    session.pop('user_name', None)
    flash("You have been signed out.", "info")
    return redirect(url_for('public.index'))


@user_bp.route('/my-reports')
@user_bp.route('/reports')
@user_login_required
def my_reports():
    """Display damage reports submitted by the currently authenticated user."""
    uid = session.get('user_id')
    email = session.get('user_email')

    query = WaterReport.query
    if email:
        query = query.filter((WaterReport.user_id == uid) | (WaterReport.user_email == email))
    else:
        query = query.filter(WaterReport.user_id == uid)

    user_reports = query.order_by(WaterReport.created_at.desc()).all()

    return render_template('user/my_reports.html', reports=user_reports)
