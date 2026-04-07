from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory # type: ignore
from flask_sqlalchemy import SQLAlchemy # type: ignore
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user # type: ignore
from werkzeug.security import generate_password_hash, check_password_hash # type: ignore
from werkzeug.utils import secure_filename # type: ignore
from datetime import datetime, timedelta
import os
import secrets
import json
from functools import wraps
from sqlalchemy.sql import func # type: ignore

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'postgresql://postgres:password@localhost/bata_realty')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Subscription Plans
SUBSCRIPTION_PLANS = {
    'basic': {
        'price': 15000,
        'property_limit': 30,
        'duration_days': 30
    },
    'premium': {
        'price': 25000,
        'property_limit': 65,
        'duration_days': 30
    },
    'pro': {
        'price': 50000,
        'property_limit': 100,
        'duration_days': 30
    }
}

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    role = db.Column(db.String(20), default='seller')  # seller, admin
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    properties = db.relationship('Property', backref='seller', lazy=True)
    subscription = db.relationship('Subscription', backref='user', uselist=False, lazy=True)

class Property(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    location = db.Column(db.String(200), nullable=False)
    bedrooms = db.Column(db.Integer)
    bathrooms = db.Column(db.Integer)
    area_sqm = db.Column(db.Float)
    property_type = db.Column(db.String(50))  # house, apartment, land, commercial
    images = db.Column(db.Text)  # JSON array of image filenames
    is_active = db.Column(db.Boolean, default=True)
    view_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    inquiries = db.relationship('Inquiry', backref='property', lazy=True)

class Inquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('property.id'), nullable=False)
    buyer_name = db.Column(db.String(100), nullable=False)
    buyer_email = db.Column(db.String(120), nullable=False)
    buyer_phone = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)

class Subscription(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    plan_type = db.Column(db.String(20), nullable=False)  # basic, premium, pro
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime, nullable=False)
    payment_status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    payment_reference = db.Column(db.String(100))
    properties_uploaded = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=False)

class PaymentTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subscription_id = db.Column(db.Integer, db.ForeignKey('subscription.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(20), default='mobile_money')
    phone_number = db.Column(db.String(20), nullable=False)
    transaction_id = db.Column(db.String(100), unique=True)
    status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Decorators
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

def subscription_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('login'))
        
        subscription = current_user.subscription
        if not subscription or not subscription.is_active or subscription.end_date < datetime.utcnow():
            return redirect(url_for('subscription_plans'))
        
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def home():
    properties = Property.query.filter_by(is_active=True).order_by(Property.created_at.desc()).limit(12).all()
    return render_template('index.html', properties=properties)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.form
        email = data.get('email')
        password = data.get('password')
        full_name = data.get('full_name')
        phone_number = data.get('phone_number')
        
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already registered'}), 400
        
        user = User(
            email=email,
            password_hash=generate_password_hash(password),
            full_name=full_name,
            phone_number=phone_number
        )
        db.session.add(user)
        db.session.commit()
        
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.form
        email = data.get('email')
        password = data.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('seller_dashboard'))
        
        return jsonify({'error': 'Invalid credentials'}), 401
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/subscription-plans')
@login_required
def subscription_plans():
    return render_template('subscription_plans.html', plans=SUBSCRIPTION_PLANS)

@app.route('/initiate-payment', methods=['POST'])
@login_required
def initiate_payment():
    plan_type = request.json.get('plan_type')
    phone_number = request.json.get('phone_number')
    
    if plan_type not in SUBSCRIPTION_PLANS:
        return jsonify({'error': 'Invalid plan type'}), 400
    
    plan = SUBSCRIPTION_PLANS[plan_type]
    
    # Check if user already has active subscription
    existing_subscription = current_user.subscription
    if existing_subscription and existing_subscription.is_active and existing_subscription.end_date > datetime.utcnow():
        return jsonify({'error': 'You already have an active subscription'}), 400
    
    # Create subscription record
    subscription = Subscription(
        user_id=current_user.id,
        plan_type=plan_type,
        end_date=datetime.utcnow() + timedelta(days=plan['duration_days']),
        payment_status='pending'
    )
    db.session.add(subscription)
    db.session.flush()
    
    # Create payment transaction
    transaction_id = f"BATA{secrets.token_hex(8).upper()}"
    payment = PaymentTransaction(
        user_id=current_user.id,
        subscription_id=subscription.id,
        amount=plan['price'],
        phone_number=phone_number,
        transaction_id=transaction_id
    )
    db.session.add(payment)
    db.session.commit()
    
    # In a real implementation, this would integrate with MTN Uganda/Airtel Money APIs
    # For now, we'll simulate the mobile money prompt
    return jsonify({
        'message': 'Mobile money prompt sent to your phone',
        'transaction_id': transaction_id,
        'amount': plan['price'],
        'phone_number': phone_number
    })

@app.route('/verify-payment/<transaction_id>', methods=['POST'])
@login_required
def verify_payment(transaction_id):
    payment = PaymentTransaction.query.filter_by(transaction_id=transaction_id, user_id=current_user.id).first()
    
    if not payment:
        return jsonify({'error': 'Transaction not found'}), 404
    
    # In production, this would verify with the payment gateway
    # For demo purposes, we'll simulate successful payment
    payment.status = 'completed'
    payment.completed_at = datetime.utcnow()
    
    # Activate subscription
    subscription = payment.subscription
    subscription.payment_status = 'completed'
    subscription.is_active = True
    subscription.payment_reference = transaction_id
    
    db.session.commit()
    
    return jsonify({'message': 'Payment successful', 'redirect': url_for('seller_dashboard')})

@app.route('/seller/dashboard')
@login_required
@subscription_required
def seller_dashboard():
    if current_user.role != 'seller':
        return redirect(url_for('home'))
    
    properties = Property.query.filter_by(seller_id=current_user.id).all()
    inquiries = Inquiry.query.join(Property).filter(Property.seller_id == current_user.id).order_by(Inquiry.created_at.desc()).all()
    
    subscription = current_user.subscription
    total_views = sum(p.view_count for p in properties)
    properties_remaining = subscription.plan_type and SUBSCRIPTION_PLANS[subscription.plan_type]['property_limit'] - len(properties)
    
    return render_template('seller_dashboard.html', 
                         properties=properties, 
                         inquiries=inquiries,
                         total_views=total_views,
                         properties_remaining=properties_remaining,
                         subscription=subscription)

@app.route('/seller/upload-property', methods=['GET', 'POST'])
@login_required
@subscription_required
def upload_property():
    subscription = current_user.subscription
    
    # Check property limit
    property_limit = SUBSCRIPTION_PLANS[subscription.plan_type]['property_limit']
    current_property_count = Property.query.filter_by(seller_id=current_user.id).count()
    
    if current_property_count >= property_limit:
        return jsonify({'error': f'You have reached your property limit. Please upgrade your subscription to upload more properties.'}), 400
    
    if request.method == 'POST':
        # Save form data
        property_data = {
            'seller_id': current_user.id,
            'title': request.form.get('title'),
            'description': request.form.get('description'),
            'price': float(request.form.get('price')),
            'location': request.form.get('location'),
            'bedrooms': int(request.form.get('bedrooms', 0)),
            'bathrooms': int(request.form.get('bathrooms', 0)),
            'area_sqm': float(request.form.get('area_sqm', 0)),
            'property_type': request.form.get('property_type')
        }
        
        # Handle image uploads
        images = []
        uploaded_files = request.files.getlist('images')
        
        for file in uploaded_files:
            if file and allowed_file(file.filename):
                filename = secure_filename(f"{secrets.token_hex(8)}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                images.append(filename)
        
        property_data['images'] = json.dumps(images)
        
        # Create property
        new_property = Property(**property_data)
        db.session.add(new_property)
        
        # Update subscription property count
        subscription.properties_uploaded = current_property_count + 1
        db.session.commit()
        
        return redirect(url_for('seller_dashboard'))
    
    return render_template('upload_property.html')

@app.route('/property/<int:property_id>')
def view_property(property_id):
    property = Property.query.get_or_404(property_id)
    
    if property.is_active:
        property.view_count += 1
        db.session.commit()
    
    return render_template('property_detail.html', property=property)

@app.route('/property/<int:property_id>/inquire', methods=['POST'])
def make_inquiry(property_id):
    property = Property.query.get_or_404(property_id)
    
    inquiry = Inquiry(
        property_id=property.id,
        buyer_name=request.form.get('name'),
        buyer_email=request.form.get('email'),
        buyer_phone=request.form.get('phone'),
        message=request.form.get('message')
    )
    
    db.session.add(inquiry)
    db.session.commit()
    
    return jsonify({'message': 'Inquiry sent successfully'})

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_properties = Property.query.count()
    total_inquiries = Inquiry.query.count()
    total_subscriptions = Subscription.query.filter_by(payment_status='completed').count()
    
    recent_properties = Property.query.order_by(Property.created_at.desc()).limit(10).all()
    recent_inquiries = Inquiry.query.order_by(Inquiry.created_at.desc()).limit(10).all()
    recent_subscriptions = Subscription.query.filter_by(payment_status='completed').order_by(Subscription.created_at.desc()).limit(10).all()
    
    revenue = db.session.query(func.sum(PaymentTransaction.amount)).filter_by(status='completed').scalar() or 0
    
    return render_template('admin_dashboard.html',
                         total_users=total_users,
                         total_properties=total_properties,
                         total_inquiries=total_inquiries,
                         total_subscriptions=total_subscriptions,
                         revenue=revenue,
                         recent_properties=recent_properties,
                         recent_inquiries=recent_inquiries,
                         recent_subscriptions=recent_subscriptions)

@app.route('/admin/api/stats')
@login_required
@admin_required
def admin_stats():
    stats = {
        'users': User.query.count(),
        'properties': Property.query.count(),
        'inquiries': Inquiry.query.count(),
        'subscriptions': Subscription.query.filter_by(payment_status='completed').count(),
        'revenue': db.session.query(func.sum(PaymentTransaction.amount)).filter_by(status='completed').scalar() or 0
    }
    return jsonify(stats)

@app.route('/admin/properties')
@login_required
@admin_required
def admin_properties():
    properties = Property.query.order_by(Property.created_at.desc()).all()
    return render_template('admin_properties.html', properties=properties)

@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/toggle-property/<int:property_id>', methods=['POST'])
@login_required
@admin_required
def toggle_property(property_id):
    property = Property.query.get_or_404(property_id)
    property.is_active = not property.is_active
    db.session.commit()
    return jsonify({'success': True})

# Utility functions
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Initialize database
@app.before_request
def create_tables():
    if not hasattr(app, '_tables_created'):
        db.create_all()
        app._tables_created = True
        
        # Create default admin user if not exists
        if not User.query.filter_by(email='admin@batarealty.com').first():
            admin = User(
                email='admin@batarealty.com',
                password_hash=generate_password_hash('admin123'),
                full_name='System Administrator',
                phone_number='+256700000000',
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)