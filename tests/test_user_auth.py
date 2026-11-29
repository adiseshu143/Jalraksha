from datetime import date
from app.models import CommunityUser, WaterReport
from app.extensions import db


def test_user_login_and_register_pages_return_200(client):
    """Test user login and registration pages render successfully."""
    resp_login = client.get('/user/login')
    assert resp_login.status_code == 200
    assert b"Community Sign In" in resp_login.data
    assert b"Sign In with Google" in resp_login.data

    resp_register = client.get('/user/register')
    assert resp_register.status_code == 200
    assert b"Create Account" in resp_register.data


def test_session_login_endpoint(client, app):
    """Test AJAX session-login establishes session and syncs CommunityUser."""
    payload = {
        'uid': 'firebase-uid-999',
        'email': 'citizen.test@example.com',
        'displayName': 'Citizen Test',
        'next': '/report'
    }
    response = client.post('/user/session-login', json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data['success'] is True
    assert data['redirect_url'] == '/report'

    # Verify session was set
    with client.session_transaction() as sess:
        assert sess['user_id'] == 'firebase-uid-999'
        assert sess['user_email'] == 'citizen.test@example.com'

    # Verify database model was populated
    with app.app_context():
        user = CommunityUser.query.filter_by(firebase_uid='firebase-uid-999').first()
        assert user is not None
        assert user.email == 'citizen.test@example.com'
        assert user.display_name == 'Citizen Test'


def test_dev_login_and_logout(client, app):
    """Test local dev login and subsequent logout."""
    resp_login = client.post('/user/dev-login', data={
        'email': 'dev.tester@example.com',
        'name': 'Dev Tester',
        'next': '/user/my-reports'
    }, follow_redirects=True)
    assert resp_login.status_code == 200

    with client.session_transaction() as sess:
        assert sess['user_email'] == 'dev.tester@example.com'

    # Logout
    resp_logout = client.get('/user/logout', follow_redirects=True)
    assert resp_logout.status_code == 200

    with client.session_transaction() as sess:
        assert 'user_id' not in sess
        assert 'user_email' not in sess


def test_my_reports_view_requires_auth(client):
    """Test /user/my-reports redirects unauthenticated visitors."""
    unauth_resp = client.get('/user/my-reports')
    assert unauth_resp.status_code == 302
    assert '/user/login' in unauth_resp.headers['Location']


def test_my_reports_view_authenticated(community_client):
    """Test /user/my-reports displays reports when authenticated."""
    auth_resp = community_client.get('/user/my-reports')
    assert auth_resp.status_code == 200
    assert b"My Damage Reports" in auth_resp.data


def test_damage_report_submission_links_to_authenticated_user(community_client, app):
    """Test submitting a report when authenticated attaches user UID and email."""
    data = {
        'category': 'Everyday Leak / Wastage (Taps, Pipes, Tanks)',
        'location_text': 'Hostel Block 4 Water Fountain',
        'observed_on': date.today().strftime('%Y-%m-%d'),
        'description': 'Continuous overflow from drinking water fountain line.'
    }
    resp = community_client.post('/report', data=data, follow_redirects=True)
    assert resp.status_code == 200
    assert b"JR-" in resp.data

    with app.app_context():
        rep = WaterReport.query.filter_by(location_text='Hostel Block 4 Water Fountain').first()
        assert rep is not None
        assert rep.user_id == 'firebase-test-uid-123'
        assert rep.user_email == 'testuser@example.com'

    # Verify it now appears on /user/my-reports
    my_reports_resp = community_client.get('/user/my-reports')
    assert my_reports_resp.status_code == 200
    assert b"Hostel Block 4 Water Fountain" in my_reports_resp.data


def test_unauthenticated_report_redirect_when_required(client, app):
    """Test /report redirects to login if REQUIRE_USER_AUTH is True and user is not logged in."""
    app.config['REQUIRE_USER_AUTH'] = True
    resp = client.get('/report')
    assert resp.status_code == 302
    assert '/user/login' in resp.headers['Location']
