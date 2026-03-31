from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
import mysql.connector
import os
import uuid
import re
import secrets
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.secret_key = 'foodorahub_secret_key_2026_kenya'

# ─── Email Configuration (For Password Reset) ────────────────────────────────
# You need to configure these with your email settings
EMAIL_CONFIG = {
    'SMTP_SERVER': 'smtp.gmail.com',  # For Gmail
    'SMTP_PORT': 587,
    'SENDER_EMAIL': 'your_email@gmail.com',  # CHANGE THIS
    'SENDER_PASSWORD': 'your_app_password',  # CHANGE THIS (use App Password for Gmail)
    'USE_TLS': True
}

# ─── DB ────────────────────────────────────────────────────────────────────────
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Muguruki254@',
    'database': 'foodorahub',
    'charset': 'utf8mb4',
    'autocommit': False,
}

# File upload config
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
ALLOWED_MIMETYPES = {'image/jpeg', 'image/png', 'image/webp'}
MAX_UPLOAD_SIZE = 1 * 1024 * 1024  # 1MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD_SIZE
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# M-Pesa code pattern (10 alphanumeric)
MPESA_CODE_PATTERN = re.compile(r'^[A-Z0-9]{10}$')

def get_db():
    if 'db' not in g:
        try:
            g.db = mysql.connector.connect(**DB_CONFIG)
        except mysql.connector.Error as err:
            print(f"Database connection error: {err}")
            flash("Database connection error. Please try again later.", "error")
            raise
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()

def query(sql, params=(), fetchone=False, commit=False):
    db = get_db()
    cur = db.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        if commit:
            db.commit()
            return cur.lastrowid
        if fetchone:
            return cur.fetchone()
        return cur.fetchall()
    except mysql.connector.Error as err:
        db.rollback()
        print(f"Query error: {err}")
        raise
    finally:
        cur.close()

# ─── CSRF ──────────────────────────────────────────────────────────────────────
def generate_csrf():
    if '_csrf' not in session:
        session['_csrf'] = secrets.token_hex(32)
    return session['_csrf']

def validate_csrf(token):
    return token and token == session.get('_csrf')

app.jinja_env.globals['csrf_token'] = generate_csrf

# ─── Auth helpers ──────────────────────────────────────────────────────────────
def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session and 'vendor_id' not in session:
                flash('Please log in to continue.', 'error')
                return redirect(url_for('login'))
            if role == 'VENDOR' and session.get('role') != 'VENDOR':
                flash('Access denied. Vendor access required.', 'error')
                return redirect(url_for('index'))
            if role == 'ADMIN' and session.get('role') != 'ADMIN':
                flash('Access denied. Admin access required.', 'error')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated
    return decorator

def current_user():
    return {
        'id': session.get('user_id') or session.get('vendor_id'),
        'name': session.get('name'),
        'role': session.get('role'),
        'email': session.get('email'),
    }

app.jinja_env.globals['current_user'] = current_user

# ─── Email Function ──────────────────────────────────────────────────────────
def send_reset_email(to_email, reset_token, user_type='user'):
    """Send password reset email"""
    try:
        reset_link = f"http://localhost:5000/reset-password/{reset_token}"
        
        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG['SENDER_EMAIL']
        msg['To'] = to_email
        msg['Subject'] = "Password Reset Request - FoodoraHub"
        
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                <h2 style="color: #1a7a4a;">FoodoraHub Password Reset</h2>
                <p>You requested to reset your password. Click the button below to create a new password:</p>
                <a href="{reset_link}" style="display: inline-block; padding: 10px 20px; background-color: #1a7a4a; color: white; text-decoration: none; border-radius: 5px; margin: 10px 0;">Reset Password</a>
                <p>Or copy this link: <br>{reset_link}</p>
                <p>This link will expire in 1 hour.</p>
                <p>If you didn't request this, please ignore this email.</p>
                <hr>
                <p style="font-size: 12px; color: #666;">FoodoraHub - Kenya's Favorite Food Delivery</p>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        # Send email
        server = smtplib.SMTP(EMAIL_CONFIG['SMTP_SERVER'], EMAIL_CONFIG['SMTP_PORT'])
        if EMAIL_CONFIG['USE_TLS']:
            server.starttls()
        server.login(EMAIL_CONFIG['SENDER_EMAIL'], EMAIL_CONFIG['SENDER_PASSWORD'])
        server.send_message(msg)
        server.quit()
        
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

# ─── File upload ───────────────────────────────────────────────────────────────
def allowed_file(filename, fileobj):
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False
    header = fileobj.read(12)
    fileobj.seek(0)
    mime = None
    if header[:4] == b'\xff\xd8\xff\xe0' or header[:4] == b'\xff\xd8\xff\xe1':
        mime = 'image/jpeg'
    elif header[:8] == b'\x89PNG\r\n\x1a\n':
        mime = 'image/png'
    elif header[:4] == b'RIFF' and header[8:12] == b'WEBP':
        mime = 'image/webp'
    return mime in ALLOWED_MIMETYPES

# ─── Cart helpers ──────────────────────────────────────────────────────────────
def get_cart_items(cart):
    """Resolve cart items from DB given cart dict {food_id: qty}."""
    if not cart:
        return [], 0, None
    ids = [int(k) for k in cart.keys()]
    fmt = ','.join(['%s'] * len(ids))
    items = query(
        f"""SELECT f.food_id, f.name, f.price, f.image_path, f.vendor_id,
                   v.name AS vendor_name, v.till_number
            FROM FoodItems f JOIN Vendors v USING(vendor_id)
            WHERE f.food_id IN ({fmt}) AND f.is_active=1""",
        ids
    )
    total = 0
    result = []
    vendor_id = None
    till_number = None
    for item in items:
        qty = cart.get(str(item['food_id']), 0)
        item['qty'] = qty
        item['subtotal'] = float(item['price']) * qty
        total += item['subtotal']
        vendor_id = item['vendor_id']
        till_number = item['till_number']
        result.append(item)
    return result, round(total, 2), {'vendor_id': vendor_id, 'till_number': till_number}

# ─── Routes ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    featured = query(
        """SELECT f.food_id, f.name, f.price, f.image_path, f.category,
                  v.name AS vendor_name,
                  COALESCE(AVG(r.stars),0) AS avg_rating,
                  COUNT(r.rating_id) AS rating_count
           FROM FoodItems f
           JOIN Vendors v USING(vendor_id)
           LEFT JOIN Ratings r USING(food_id)
           WHERE f.is_active=1 AND v.is_active=1
           GROUP BY f.food_id
           ORDER BY avg_rating DESC, f.created_at DESC
           LIMIT 6"""
    )
    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    else:
        cart_count = 0
    return render_template('index.html', featured=featured, cart_count=cart_count)


@app.route('/menu')
def menu():
    search = request.args.get('search', '').strip()
    category = request.args.get('category', 'All')
    sql = """SELECT f.food_id, f.name, f.price, f.image_path, f.category,
                    v.name AS vendor_name,
                    COALESCE(AVG(r.stars),0) AS avg_rating,
                    COUNT(r.rating_id) AS rating_count
             FROM FoodItems f
             JOIN Vendors v USING(vendor_id)
             LEFT JOIN Ratings r USING(food_id)
             WHERE f.is_active=1 AND v.is_active=1"""
    params = []
    if search:
        sql += " AND f.name LIKE %s"
        params.append(f'%{search}%')
    if category and category != 'All':
        sql += " AND f.category = %s"
        params.append(category)
    sql += " GROUP BY f.food_id ORDER BY avg_rating DESC, f.name"
    foods = query(sql, params)
    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    else:
        cart_count = 0
    return render_template('menu.html', foods=foods, search=search,
                           active_category=category, cart_count=cart_count)


@app.route('/cart')
@login_required()
def cart():
    cart_data = session.get('cart', {})
    items, total, vendor_info = get_cart_items(cart_data)
    cart_count = sum(cart_data.values())
    return render_template('cart.html', items=items, total=total,
                           vendor_info=vendor_info, cart_count=cart_count)


@app.route('/cart/add', methods=['POST'])
@login_required()
def cart_add():
    food_id = str(request.form.get('food_id', ''))
    if not food_id:
        return jsonify({'success': False}), 400
    cart = session.get('cart', {})
    cart[food_id] = cart.get(food_id, 0) + 1
    session['cart'] = cart
    return jsonify({'success': True, 'count': sum(cart.values())})


@app.route('/cart/update', methods=['POST'])
@login_required()
def cart_update():
    food_id = str(request.form.get('food_id', ''))
    action = request.form.get('action', '')
    cart = session.get('cart', {})
    if food_id in cart:
        if action == 'inc':
            cart[food_id] += 1
        elif action == 'dec':
            cart[food_id] -= 1
            if cart[food_id] <= 0:
                del cart[food_id]
        elif action == 'remove':
            del cart[food_id]
    session['cart'] = cart
    return redirect(url_for('cart'))


@app.route('/cart/checkout', methods=['POST'])
def checkout():
    csrf = request.form.get('csrf_token')
    if not validate_csrf(csrf):
        flash('Invalid form submission.', 'error')
        return redirect(url_for('cart'))

    if 'user_id' not in session:
        flash('Please log in to place an order.', 'error')
        return redirect(url_for('login'))

    cart_data = session.get('cart', {})
    if not cart_data:
        flash('Your cart is empty.', 'error')
        return redirect(url_for('cart'))

    items, total, vendor_info = get_cart_items(cart_data)
    if not items:
        flash('Cart items are no longer available.', 'error')
        return redirect(url_for('cart'))

    payment_method = request.form.get('payment_method', 'M-Pesa')
    mpesa_code = request.form.get('mpesa_code', '').strip().upper()

    if payment_method == 'M-Pesa':
        if not mpesa_code:
            flash('Please enter a valid M-Pesa transaction code to complete your order.', 'error')
            return redirect(url_for('cart'))
        if not MPESA_CODE_PATTERN.match(mpesa_code):
            flash('Please enter a valid M-Pesa transaction code to complete your order.', 'error')
            return redirect(url_for('cart'))
        existing = query("SELECT payment_id FROM Payments WHERE mpesa_code=%s", (mpesa_code,), fetchone=True)
        if existing:
            flash('This M-Pesa code has already been used.', 'error')
            return redirect(url_for('cart'))

    vendor_id = vendor_info['vendor_id']
    customer_id = session['user_id']
    order_status = 'Paid via M-Pesa'

    order_id = query(
        "INSERT INTO Orders (customer_id, vendor_id, total_price, status) VALUES (%s,%s,%s,%s)",
        (customer_id, vendor_id, total, order_status), commit=True
    )

    for item in items:
        query(
            "INSERT INTO OrderItems (order_id, food_id, quantity, unit_price) VALUES (%s,%s,%s,%s)",
            (order_id, item['food_id'], item['qty'], float(item['price'])), commit=True
        )

    query(
        "INSERT INTO Payments (order_id, method, amount, status, mpesa_code) VALUES (%s,%s,%s,%s,%s)",
        (order_id, payment_method, total, 'Paid', mpesa_code if payment_method == 'M-Pesa' else None),
        commit=True
    )

    session['cart'] = {}
    flash('Order placed successfully!', 'success')
    return redirect(url_for('order_summary', order_id=order_id))


@app.route('/order-summary/<int:order_id>')
@login_required()
def order_summary(order_id):
    customer_id = session.get('user_id')
    order = query(
        """SELECT o.*, p.method, p.mpesa_code, p.status AS pay_status,
                  v.name AS vendor_name, v.till_number,
                  u.name AS customer_name
           FROM Orders o
           JOIN Payments p USING(order_id)
           JOIN Vendors v USING(vendor_id)
           JOIN Users u ON u.user_id = o.customer_id
           WHERE o.order_id=%s AND o.customer_id=%s""",
        (order_id, customer_id), fetchone=True
    )
    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('index'))

    items = query(
        """SELECT oi.*, f.name, f.image_path, f.food_id
           FROM OrderItems oi JOIN FoodItems f USING(food_id)
           WHERE oi.order_id=%s""",
        (order_id,)
    )

    already_rated = {}
    for item in items:
        r = query(
            "SELECT rating_id FROM Ratings WHERE customer_id=%s AND food_id=%s",
            (customer_id, item['food_id']), fetchone=True
        )
        already_rated[item['food_id']] = bool(r)

    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    else:
        cart_count = 0
    return render_template('order_summary.html', order=order, items=items,
                           already_rated=already_rated, cart_count=cart_count)


@app.route('/api/order-status/<int:order_id>')
@login_required()
def api_order_status(order_id):
    customer_id = session.get('user_id')
    order = query(
        "SELECT status FROM Orders WHERE order_id=%s AND customer_id=%s",
        (order_id, customer_id), fetchone=True
    )
    if not order:
        return jsonify({'error': 'Not found'}), 404
    return jsonify({'status': order['status']})


@app.route('/rate', methods=['POST'])
@login_required()
def rate():
    csrf = request.form.get('csrf_token')
    if not validate_csrf(csrf):
        flash('Invalid form submission.', 'error')
        return redirect(url_for('index'))

    customer_id = session['user_id']
    food_id = int(request.form.get('food_id', 0))
    stars = int(request.form.get('stars', 0))
    comment = request.form.get('comment', '').strip()
    order_id = int(request.form.get('order_id', 0))

    if not (1 <= stars <= 5) or not food_id:
        flash('Invalid rating.', 'error')
        return redirect(url_for('order_summary', order_id=order_id))

    food = query("SELECT vendor_id FROM FoodItems WHERE food_id=%s", (food_id,), fetchone=True)
    if not food:
        flash('Food item not found.', 'error')
        return redirect(url_for('order_summary', order_id=order_id))

    existing = query(
        "SELECT rating_id FROM Ratings WHERE customer_id=%s AND food_id=%s",
        (customer_id, food_id), fetchone=True
    )
    if existing:
        flash('You have already rated this item.', 'error')
    else:
        query(
            "INSERT INTO Ratings (customer_id, vendor_id, food_id, stars, comment) VALUES (%s,%s,%s,%s,%s)",
            (customer_id, food['vendor_id'], food_id, stars, comment), commit=True
        )
        flash('Thank you for your rating!', 'success')
    return redirect(url_for('order_summary', order_id=order_id))


# ─── PASSWORD RESET ROUTES ────────────────────────────────────────────────────

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        csrf = request.form.get('csrf_token')
        if not validate_csrf(csrf):
            flash('Invalid form submission.', 'error')
            return redirect(url_for('forgot_password'))
        
        email = request.form.get('email', '').strip().lower()
        
        # Check if email exists in Users or Vendors
        user = query("SELECT user_id, email, name FROM Users WHERE email=%s AND is_active=1", (email,), fetchone=True)
        vendor = None
        user_type = 'user'
        
        if not user:
            vendor = query("SELECT vendor_id, email, name FROM Vendors WHERE email=%s AND is_active=1", (email,), fetchone=True)
            if vendor:
                user_type = 'vendor'
        
        if not user and not vendor:
            flash('If an account exists with that email, you will receive a password reset link.', 'info')
            return redirect(url_for('login'))
        
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(hours=1)
        
        # Store token in database (create password_resets table if not exists)
        query("""
            CREATE TABLE IF NOT EXISTS password_resets (
                id INT PRIMARY KEY AUTO_INCREMENT,
                email VARCHAR(150) NOT NULL,
                token VARCHAR(100) NOT NULL,
                user_type ENUM('user', 'vendor') DEFAULT 'user',
                expires_at DATETIME NOT NULL,
                used BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """, commit=True)
        
        # Delete old tokens for this email
        query("DELETE FROM password_resets WHERE email=%s AND used=0", (email,), commit=True)
        
        # Save new token
        query("""
            INSERT INTO password_resets (email, token, user_type, expires_at)
            VALUES (%s, %s, %s, %s)
        """, (email, reset_token, user_type, expires_at), commit=True)
        
        # Send email
        if send_reset_email(email, reset_token, user_type):
            flash('Password reset link has been sent to your email. Check your inbox!', 'success')
        else:
            # For development without email, show link in console
            reset_link = f"http://localhost:5000/reset-password/{reset_token}"
            flash(f'[DEMO MODE] Use this link to reset password: {reset_link}', 'info')
        
        return redirect(url_for('login'))
    
    cart_count = 0
    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    
    return render_template('forgot_password.html', cart_count=cart_count)


@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    # Verify token
    reset_data = query("""
        SELECT * FROM password_resets 
        WHERE token=%s AND used=0 AND expires_at > NOW()
    """, (token,), fetchone=True)
    
    if not reset_data:
        flash('Invalid or expired password reset link. Please request a new one.', 'error')
        return redirect(url_for('forgot_password'))
    
    if request.method == 'POST':
        csrf = request.form.get('csrf_token')
        if not validate_csrf(csrf):
            flash('Invalid form submission.', 'error')
            return redirect(url_for('reset_password', token=token))
        
        new_password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not new_password or len(new_password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return redirect(url_for('reset_password', token=token))
        
        if new_password != confirm_password:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('reset_password', token=token))
        
        # Hash the new password
        hashed_password = generate_password_hash(new_password)
        
        # Update password in appropriate table
        if reset_data['user_type'] == 'vendor':
            query("UPDATE Vendors SET password=%s WHERE email=%s", (hashed_password, reset_data['email']), commit=True)
        else:
            query("UPDATE Users SET password=%s WHERE email=%s", (hashed_password, reset_data['email']), commit=True)
        
        # Mark token as used
        query("UPDATE password_resets SET used=1 WHERE token=%s", (token,), commit=True)
        
        flash('Your password has been reset successfully! Please login with your new password.', 'success')
        return redirect(url_for('login'))
    
    cart_count = 0
    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    
    return render_template('reset_password.html', token=token, cart_count=cart_count)


# ─── Auth ──────────────────────────────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        csrf = request.form.get('csrf_token')
        if not validate_csrf(csrf):
            flash('Invalid form submission.', 'error')
            return redirect(url_for('login'))

        action = request.form.get('action', 'login')

        if action == 'register':
            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            role = request.form.get('role', 'CUSTOMER')
            till = request.form.get('till_number', '').strip()

            if not all([name, email, password]):
                flash('All fields are required.', 'error')
                return redirect(url_for('login'))
            if role not in ('CUSTOMER', 'VENDOR'):
                flash('Invalid role.', 'error')
                return redirect(url_for('login'))
            if role == 'VENDOR' and not till:
                flash('Till number is required for vendors.', 'error')
                return redirect(url_for('login'))

            hashed_password = generate_password_hash(password)

            if role == 'VENDOR':
                existing = query("SELECT vendor_id FROM Vendors WHERE email=%s", (email,), fetchone=True)
                if existing:
                    flash('Email already registered.', 'error')
                    return redirect(url_for('login'))
                query(
                    "INSERT INTO Vendors (name, email, password, till_number) VALUES (%s,%s,%s,%s)",
                    (name, email, hashed_password, till), commit=True
                )
                vendor = query("SELECT * FROM Vendors WHERE email=%s", (email,), fetchone=True)
                session.clear()
                session['vendor_id'] = vendor['vendor_id']
                session['name'] = vendor['name']
                session['email'] = vendor['email']
                session['role'] = 'VENDOR'
                session['cart'] = {}
                flash(f'Welcome, {name}!', 'success')
                return redirect(url_for('vendor'))
            else:
                existing = query("SELECT user_id FROM Users WHERE email=%s", (email,), fetchone=True)
                if existing:
                    flash('Email already registered.', 'error')
                    return redirect(url_for('login'))
                query(
                    "INSERT INTO Users (name, email, password, role) VALUES (%s,%s,%s,%s)",
                    (name, email, hashed_password, 'CUSTOMER'), commit=True
                )
                user = query("SELECT * FROM Users WHERE email=%s", (email,), fetchone=True)
                session.clear()
                session['user_id'] = user['user_id']
                session['name'] = user['name']
                session['email'] = user['email']
                session['role'] = 'CUSTOMER'
                session['cart'] = {}
                flash(f'Welcome, {name}!', 'success')
                return redirect(url_for('index'))

        else:  # LOGIN
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            login_role = request.form.get('login_role', 'CUSTOMER')

            if login_role == 'VENDOR':
                vendor = query("SELECT * FROM Vendors WHERE email=%s AND is_active=1", (email,), fetchone=True)
                if vendor:
                    password_valid = (vendor['password'] == password) or check_password_hash(vendor['password'], password)
                    if password_valid:
                        if vendor['password'] == password:
                            hashed = generate_password_hash(password)
                            query("UPDATE Vendors SET password=%s WHERE vendor_id=%s", (hashed, vendor['vendor_id']), commit=True)
                        
                        session.clear()
                        session['vendor_id'] = vendor['vendor_id']
                        session['name'] = vendor['name']
                        session['email'] = vendor['email']
                        session['role'] = 'VENDOR'
                        session['cart'] = {}
                        flash(f'Welcome back, {vendor["name"]}!', 'success')
                        return redirect(url_for('vendor'))
                flash('Invalid credentials.', 'error')
                return redirect(url_for('login'))
            
            else:
                user = query("SELECT * FROM Users WHERE email=%s AND is_active=1", (email,), fetchone=True)
                if user:
                    password_valid = (user['password'] == password) or check_password_hash(user['password'], password)
                    if password_valid:
                        if user['password'] == password:
                            hashed = generate_password_hash(password)
                            query("UPDATE Users SET password=%s WHERE user_id=%s", (hashed, user['user_id']), commit=True)
                        
                        session.clear()
                        session['user_id'] = user['user_id']
                        session['name'] = user['name']
                        session['email'] = user['email']
                        session['role'] = user['role']
                        session['cart'] = {}
                        flash(f'Welcome back, {user["name"]}!', 'success')
                        if user['role'] == 'ADMIN':
                            return redirect(url_for('admin'))
                        return redirect(url_for('index'))
                flash('Invalid credentials.', 'error')
                return redirect(url_for('login'))

    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    else:
        cart_count = 0
    return render_template('login.html', cart_count=cart_count)


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('index'))


# ─── Vendor ────────────────────────────────────────────────────────────────────

@app.route('/vendor')
@login_required(role='VENDOR')
def vendor():
    vendor_id = session['vendor_id']
    foods = query(
        """SELECT f.*, COALESCE(AVG(r.stars),0) AS avg_rating,
                  COUNT(r.rating_id) AS rating_count
           FROM FoodItems f LEFT JOIN Ratings r USING(food_id)
           WHERE f.vendor_id=%s AND f.is_active=1
           GROUP BY f.food_id ORDER BY f.created_at DESC""",
        (vendor_id,)
    )
    orders = query(
        """SELECT o.*, u.name AS customer_name,
                  GROUP_CONCAT(f.name ORDER BY f.name SEPARATOR ', ') AS item_names,
                  p.method, p.mpesa_code, p.status AS pay_status
           FROM Orders o
           JOIN Users u ON u.user_id=o.customer_id
           JOIN OrderItems oi USING(order_id)
           JOIN FoodItems f USING(food_id)
           LEFT JOIN Payments p USING(order_id)
           WHERE o.vendor_id=%s
           GROUP BY o.order_id
           ORDER BY o.created_at DESC""",
        (vendor_id,)
    )
    stats = query(
        """SELECT COUNT(*) AS total_orders,
                  COALESCE(SUM(total_price),0) AS total_revenue,
                  COALESCE(AVG(r.stars),0) AS avg_rating
           FROM Orders o
           LEFT JOIN Ratings r ON r.vendor_id=o.vendor_id
           WHERE o.vendor_id=%s AND o.status != 'Pending'""",
        (vendor_id,), fetchone=True
    )
    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    else:
        cart_count = 0
    return render_template('vendor.html', foods=foods, orders=orders,
                           stats=stats, cart_count=cart_count)


@app.route('/vendor/add-food', methods=['POST'])
@login_required(role='VENDOR')
def vendor_add_food():
    csrf = request.form.get('csrf_token')
    if not validate_csrf(csrf):
        flash('Invalid form submission.', 'error')
        return redirect(url_for('vendor'))

    vendor_id = session['vendor_id']
    name = request.form.get('name', '').strip()
    category = request.form.get('category', '')
    price = request.form.get('price', '0')
    image_file = request.files.get('image')

    if not all([name, category, price]):
        flash('All fields are required.', 'error')
        return redirect(url_for('vendor'))
    if category not in ('Breakfast', 'Lunch', 'Dinner', 'Drinks'):
        flash('Invalid category.', 'error')
        return redirect(url_for('vendor'))
    try:
        price = float(price)
        if price <= 0:
            raise ValueError
    except ValueError:
        flash('Invalid price.', 'error')
        return redirect(url_for('vendor'))

    image_path = None
    if image_file and image_file.filename:
        if image_file.content_length and image_file.content_length > MAX_UPLOAD_SIZE:
            flash('Image must be less than 1MB.', 'error')
            return redirect(url_for('vendor'))
        data = image_file.read()
        if len(data) > MAX_UPLOAD_SIZE:
            flash('Image must be less than 1MB.', 'error')
            return redirect(url_for('vendor'))
        image_file.seek(0)
        if not allowed_file(image_file.filename, image_file):
            flash('Only JPG, PNG, and WebP images are allowed.', 'error')
            return redirect(url_for('vendor'))
        ext = image_file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image_file.seek(0)
        image_file.save(save_path)
        image_path = f"uploads/{filename}"

    query(
        "INSERT INTO FoodItems (vendor_id, name, category, price, image_path) VALUES (%s,%s,%s,%s,%s)",
        (vendor_id, name, category, price, image_path), commit=True
    )
    flash(f'"{name}" added to your menu!', 'success')
    return redirect(url_for('vendor'))


@app.route('/vendor/edit-food', methods=['POST'])
@login_required(role='VENDOR')
def vendor_edit_food():
    csrf = request.form.get('csrf_token')
    if not validate_csrf(csrf):
        flash('Invalid form submission.', 'error')
        return redirect(url_for('vendor'))

    vendor_id = session['vendor_id']
    food_id = int(request.form.get('food_id', 0))
    name = request.form.get('name', '').strip()
    category = request.form.get('category', '')
    price = request.form.get('price', '0')

    try:
        price = float(price)
        if price <= 0:
            raise ValueError
    except ValueError:
        flash('Invalid price.', 'error')
        return redirect(url_for('vendor'))

    query(
        "UPDATE FoodItems SET name=%s, category=%s, price=%s WHERE food_id=%s AND vendor_id=%s",
        (name, category, price, food_id, vendor_id), commit=True
    )
    flash('Food item updated.', 'success')
    return redirect(url_for('vendor'))


@app.route('/vendor/delete-food', methods=['POST'])
@login_required(role='VENDOR')
def vendor_delete_food():
    csrf = request.form.get('csrf_token')
    if not validate_csrf(csrf):
        flash('Invalid form.', 'error')
        return redirect(url_for('vendor'))
    vendor_id = session['vendor_id']
    food_id = int(request.form.get('food_id', 0))
    query(
        "UPDATE FoodItems SET is_active=0 WHERE food_id=%s AND vendor_id=%s",
        (food_id, vendor_id), commit=True
    )
    flash('Food item removed.', 'success')
    return redirect(url_for('vendor'))


@app.route('/vendor/update-status', methods=['POST'])
@login_required(role='VENDOR')
def vendor_update_status():
    csrf = request.form.get('csrf_token')
    if not validate_csrf(csrf):
        flash('Invalid form.', 'error')
        return redirect(url_for('vendor'))

    vendor_id = session['vendor_id']
    order_id = int(request.form.get('order_id', 0))
    new_status = request.form.get('status', '')

    if new_status not in ('Shipped', 'Delivered'):
        flash('Invalid status.', 'error')
        return redirect(url_for('vendor'))

    order = query(
        "SELECT * FROM Orders WHERE order_id=%s AND vendor_id=%s",
        (order_id, vendor_id), fetchone=True
    )
    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('vendor'))
    if order['status'] == 'Pending':
        flash('Cannot update unpaid order.', 'error')
        return redirect(url_for('vendor'))

    query(
        "UPDATE Orders SET status=%s WHERE order_id=%s AND vendor_id=%s",
        (new_status, order_id, vendor_id), commit=True
    )
    flash(f'Order #{order_id} marked as {new_status}.', 'success')
    return redirect(url_for('vendor'))


# ─── Admin ─────────────────────────────────────────────────────────────────────

@app.route('/admin')
@login_required(role='ADMIN')
def admin():
    vendors = query(
        """SELECT v.*,
                  COUNT(DISTINCT o.order_id) AS total_orders,
                  COALESCE(SUM(o.total_price),0) AS total_revenue,
                  COALESCE(AVG(r.stars),0) AS avg_rating
           FROM Vendors v
           LEFT JOIN Orders o ON o.vendor_id=v.vendor_id
           LEFT JOIN Ratings r ON r.vendor_id=v.vendor_id
           GROUP BY v.vendor_id
           ORDER BY v.created_at DESC"""
    )
    orders = query(
        """SELECT o.*, u.name AS customer_name, v.name AS vendor_name,
                  p.method, p.mpesa_code, p.status AS pay_status
           FROM Orders o
           JOIN Users u ON u.user_id=o.customer_id
           JOIN Vendors v USING(vendor_id)
           LEFT JOIN Payments p USING(order_id)
           ORDER BY o.created_at DESC LIMIT 100"""
    )
    stats = query(
        """SELECT
            (SELECT COUNT(*) FROM Users WHERE role='CUSTOMER') AS total_customers,
            (SELECT COUNT(*) FROM Vendors WHERE is_active=1) AS total_vendors,
            (SELECT COUNT(*) FROM Orders) AS total_orders,
            (SELECT COALESCE(SUM(amount),0) FROM Payments WHERE status='Paid') AS total_revenue"""
        , fetchone=True
    )
    flagged = query(
        """SELECT v.name, v.email, AVG(r.stars) AS avg_rating, COUNT(r.rating_id) AS count
           FROM Vendors v JOIN Ratings r ON r.vendor_id=v.vendor_id
           GROUP BY v.vendor_id HAVING avg_rating < 2 AND count >= 3"""
    )
    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    else:
        cart_count = 0
    return render_template('admin.html', vendors=vendors, orders=orders,
                           stats=stats, flagged=flagged, cart_count=cart_count)


@app.route('/admin/toggle-commission', methods=['POST'])
@login_required(role='ADMIN')
def admin_toggle_commission():
    csrf = request.form.get('csrf_token')
    if not validate_csrf(csrf):
        flash('Invalid form.', 'error')
        return redirect(url_for('admin'))
    vendor_id = int(request.form.get('vendor_id', 0))
    query(
        "UPDATE Vendors SET commission_paid = NOT commission_paid WHERE vendor_id=%s",
        (vendor_id,), commit=True
    )
    flash('Commission status updated.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/remove-vendor', methods=['POST'])
@login_required(role='ADMIN')
def admin_remove_vendor():
    csrf = request.form.get('csrf_token')
    if not validate_csrf(csrf):
        flash('Invalid form.', 'error')
        return redirect(url_for('admin'))
    vendor_id = int(request.form.get('vendor_id', 0))
    query("UPDATE Vendors SET is_active=0 WHERE vendor_id=%s", (vendor_id,), commit=True)
    flash('Vendor deactivated.', 'success')
    return redirect(url_for('admin'))


# ─── Error handlers ────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    if session.get('user_id') or session.get('vendor_id'):
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    else:
        cart_count = 0
    return render_template('404.html', cart_count=cart_count), 404

@app.errorhandler(413)
def too_large(e):
    flash('File too large. Maximum size is 1MB.', 'error')
    return redirect(url_for('vendor'))

@app.errorhandler(500)
def internal_error(e):
    flash('An internal server error occurred. Please try again later.', 'error')
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)