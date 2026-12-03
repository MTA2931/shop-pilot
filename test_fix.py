#!/usr/bin/env python
"""Quick verification test for the session fixation fix."""
import os
os.environ['DEFAULT_ADMIN_PASSWORD'] = 'admin123'
os.environ['FLASK_ENV'] = 'testing'
os.environ['SECRET_KEY'] = 'test-secret-key'

import tempfile
import sqlite3

# Create temp database
db_fd, db_path = tempfile.mkstemp(suffix='.db')
os.close(db_fd)

os.environ['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'

from app import create_app
from app.extensions import db

# Create app
app = create_app('testing')

with app.app_context():
    # Create tables (will fail if already exist, that's OK)
    try:
        db.create_all()
    except Exception:
        pass
    
    # Check if administrator already exists
    from app.models.administrator import Administrator
    admin = Administrator.query.filter_by(username='Admin').first()
    
    if not admin:
        # Create default administrator
        admin = Administrator(
            username='Admin',
            role='super_admin',
            is_active=True,
            must_change_password=True
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("Created default administrator")
    else:
        print(f"Using existing administrator: {admin.username}")
    
    print("=== Test 1: Login and session persistence ===")
    with app.test_client() as client:
        # Get CSRF token
        response = client.get('/auth/login')
        print(f"Login page status: {response.status_code}")
        
        # Extract CSRF token
        import re
        csrf_match = re.search(r'name=\"csrf_token\" value=\"([^\"]+)\"', response.data.decode('utf-8'))
        csrf_token = csrf_match.group(1) if csrf_match else None
        print(f"CSRF token: {csrf_token}")
        
        # Login
        if csrf_token:
            response = client.post(
                '/auth/login',
                data={
                    'csrf_token': csrf_token,
                    'username': 'Admin',
                    'password': 'admin123',
                },
                follow_redirects=True
            )
            print(f"After login - Status: {response.status_code}")
            print(f"After login - Path: {response.request.path}")
            
            # Check if we're still logged in after redirect
            # The key test: can we access dashboard?
            print(f"\nDashboard accessible: checking /...")
            dashboard_response = client.get('/')
            print(f"Dashboard status: {dashboard_response.status_code}")
            print(f"Dashboard path: {dashboard_response.request.path}")
            
            if dashboard_response.status_code == 200:
                print("✓ SUCCESS: Dashboard accessible after login!")
            else:
                print("✗ FAIL: Dashboard not accessible - redirect loop detected")
                # Show the redirect chain
                print(f"Final URL: {dashboard_response.request.url}")
        else:
            print("✗ FAIL: Could not extract CSRF token")
    
    print("\n=== Test 2: Logout ===")
    with app.test_client() as client:
        response = client.get('/auth/logout', follow_redirects=True)
        print(f"After logout - Status: {response.status_code}")
        print(f"After logout - Path: {response.request.path}")
        if response.request.path == '/auth/login':
            print("✓ SUCCESS: Logout redirects to login page")
        else:
            print("✗ FAIL: Logout didn't redirect properly")
    
    print("\n=== Test 3: Unauthenticated access redirected ===")
    with app.test_client() as client:
        response = client.get('/dashboard', follow_redirects=True)
        print(f"Dashboard without login - Status: {response.status_code}")
        print(f"Dashboard without login - Path: {response.request.path}")
        if response.request.path == '/auth/login':
            print("✓ SUCCESS: Unauthenticated redirected to login")
        else:
            print("✗ FAIL: Unexpected redirect")
    
    # Cleanup
    os.unlink(db_path)
    print("\n=== All tests completed ===")