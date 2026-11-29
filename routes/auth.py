from functools import wraps
from urllib.parse import urlparse, urljoin
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint('auth', __name__)

USERS = {
    'admin': {
        'id': 1,
        'username': 'admin',
        'full_name': 'Quản trị viên Hệ thống',
        'password_hash': generate_password_hash('Admin@123'),
        'role': 'admin',
        'is_locked': False,
        'failed_attempts': 0
    },
    'giaovien': {
        'id': 2,
        'username': 'giaovien',
        'full_name': 'Nguyễn Văn Giáo Viên',
        'password_hash': generate_password_hash('Gv@123'),
        'role': 'teacher',
        'is_locked': False,
        'failed_attempts': 0
    },
    'hocsinh': {
        'id': 3,
        'username': 'hocsinh',
        'full_name': 'Đỗ Thị Ngọc Hoa',
        'password_hash': generate_password_hash('Hs@123'),
        'role': 'student',
        'is_locked': False,
        'failed_attempts': 0
    },
    'locked_user': {
        'id': 4,
        'username': 'locked_user',
        'full_name': 'Tài khoản Bị Khóa',
        'password_hash': generate_password_hash('123456'),
        'role': 'student',
        'is_locked': True,
        'failed_attempts': 5
    }
}

def is_safe_url(target):
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ('http', 'https') and ref_url.netloc == test_url.netloc

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Vui lòng đăng nhập để tiếp tục.', 'warning')
            return redirect(url_for('auth.login', next=request.path))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Vui lòng đăng nhập để tiếp tục.', 'warning')
                return redirect(url_for('auth.login', next=request.path))
            if session.get('role') not in allowed_roles:
                flash('Bạn không có quyền truy cập chức năng này!', 'danger')
                return redirect(url_for('auth.dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('auth.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        next_page = request.args.get('next')

        user = USERS.get(username)
        if not user:
            flash('Tên đăng nhập hoặc mật khẩu không chính xác.', 'danger')
            return render_template('login.html')

        if user['is_locked']:
            flash('Tài khoản của bạn đã bị khóa. Vui lòng liên hệ Admin!', 'danger')
            return render_template('login.html')

        if not check_password_hash(user['password_hash'], password):
            user['failed_attempts'] += 1
            if user['failed_attempts'] >= 5:
                user['is_locked'] = True
                flash('Bạn đã nhập sai quá 5 lần. Tài khoản đã bị khóa!', 'danger')
            else:
                con_lai = 5 - user['failed_attempts']
                flash(f'Sai mật khẩu! Bạn còn {con_lai} lần thử trước khi bị khóa.', 'danger')
            return render_template('login.html')

        user['failed_attempts'] = 0
        session.clear()
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['full_name'] = user['full_name']
        session['role'] = user['role']

        flash(f"Chào mừng {user['full_name']} ({user['role']})!", 'success')

        if next_page and is_safe_url(next_page):
            return redirect(next_page)
        return redirect(url_for('auth.dashboard'))

    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    session.clear()
    flash('Bạn đã đăng xuất khỏi hệ thống.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@auth_bp.route('/admin-panel')
@role_required('admin')
def admin_panel():
    return "<h2>Trang Quản trị (Chỉ Admin truy cập được)</h2><a href='/dashboard'>Quay lại</a>"

@auth_bp.route('/teacher-panel')
@role_required('teacher', 'admin')
def teacher_panel():
    return "<h2>Trang Giáo viên - Quản lý đề thi (Teacher / Admin)</h2><a href='/dashboard'>Quay lại</a>"

@auth_bp.route('/student-panel')
@role_required('student', 'teacher', 'admin')
def student_panel():
    return "<h2>Trang Học sinh - Làm bài thi trực tuyến (Student)</h2><a href='/dashboard'>Quay lại</a>"
