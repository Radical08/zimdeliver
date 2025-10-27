from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.forms.auth_forms import LoginForm, CustomerRegistrationForm, DriverRegistrationForm
from app.models import User, Customer, Driver, Admin, UserType, UserStatus
from app.utils.file_handlers import save_profile_picture, save_vehicle_picture
import os

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
@auth_bp.route('/home')
def home():
    """Home page with role selection"""
    return render_template('index.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page for all user types"""
    if current_user.is_authenticated:
        return redirect_user_by_role(current_user)
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        
        if user and check_password_hash(user.password_hash, form.password.data):
            if user.status != UserStatus.ACTIVE:
                flash('❌ Your account is not active yet. Please wait for admin approval.', 'warning')
                return redirect(url_for('auth.login'))
            
            if (form.user_type.data == 'admin' and user.user_type != UserType.ADMIN) or \
               (form.user_type.data == 'driver' and user.user_type != UserType.DRIVER) or \
               (form.user_type.data == 'customer' and user.user_type != UserType.CUSTOMER):
                flash('❌ Invalid user type for this account.', 'danger')
                return redirect(url_for('auth.login'))
            
            login_user(user, remember=True)
            flash(f'🎉 Welcome back, {get_user_display_name(user)}!', 'success')
            return redirect_user_by_role(user)
        else:
            flash('❌ Invalid email or password.', 'danger')
    
    return render_template('auth/login.html', form=form)

@auth_bp.route('/register/customer', methods=['GET', 'POST'])
def register_customer():
    """Customer registration"""
    if current_user.is_authenticated:
        return redirect_user_by_role(current_user)
    
    form = CustomerRegistrationForm()
    if form.validate_on_submit():
        # Check if user already exists
        if User.query.filter_by(email=form.email.data).first():
            flash('❌ Email already registered.', 'danger')
            return redirect(url_for('auth.register_customer'))
        
        # Create customer
        customer = Customer(
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            email=form.email.data,
            phone=form.phone.data,
            address=form.address.data,
            password_hash=generate_password_hash(form.password.data),
            user_type=UserType.CUSTOMER,
            status=UserStatus.ACTIVE  # Auto-activate customers
        )
        
        db.session.add(customer)
        db.session.commit()
        
        flash('✅ Registration successful! You can now login.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register_customer.html', form=form)

@auth_bp.route('/register/driver', methods=['GET', 'POST'])
def register_driver():
    """Driver registration"""
    if current_user.is_authenticated:
        return redirect_user_by_role(current_user)
    
    form = DriverRegistrationForm()
    if form.validate_on_submit():
        # Check if user already exists
        if User.query.filter_by(email=form.email.data).first():
            flash('❌ Email already registered.', 'danger')
            return redirect(url_for('auth.register_driver'))
        
        # Check if ID number already exists
        if Driver.query.filter_by(id_number=form.id_number.data).first():
            flash('❌ ID number already registered.', 'danger')
            return redirect(url_for('auth.register_driver'))
        
        # Create driver (pending approval)
        driver = Driver(
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            email=form.email.data,
            phone=form.phone.data,
            id_number=form.id_number.data,
            license_number=form.license_number.data,
            bike_model=form.bike_model.data,
            bike_registration=form.bike_registration.data,
            bike_color=form.bike_color.data,
            password_hash=generate_password_hash(form.password.data),
            user_type=UserType.DRIVER,
            status=UserStatus.PENDING  # Requires admin approval
        )
        
        # Handle file uploads
        if form.profile_picture.data:
            filename = save_profile_picture(form.profile_picture.data, 'drivers')
            driver.profile_picture = filename
        
        if form.bike_picture.data:
            filename = save_vehicle_picture(form.bike_picture.data)
            driver.bike_picture = filename
        
        db.session.add(driver)
        db.session.commit()
        
        flash('✅ Registration submitted! Please wait for admin approval.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register_driver.html', form=form)

@auth_bp.route('/logout')
@login_required
def logout():
    """Logout user"""
    logout_user()
    flash('👋 You have been logged out successfully.', 'info')
    return redirect(url_for('auth.home'))

def redirect_user_by_role(user):
    """Redirect user based on their role"""
    if user.user_type == UserType.ADMIN:
        return redirect(url_for('admin.dashboard'))
    elif user.user_type == UserType.DRIVER:
        return redirect(url_for('driver.dashboard'))
    elif user.user_type == UserType.CUSTOMER:
        return redirect(url_for('customer.dashboard'))
    return redirect(url_for('auth.home'))

def get_user_display_name(user):
    """Get display name based on user type"""
    if user.user_type == UserType.CUSTOMER:
        return f"{user.first_name} {user.last_name}"
    elif user.user_type == UserType.DRIVER:
        return f"{user.first_name} {user.last_name}"
    elif user.user_type == UserType.ADMIN:
        return user.name
    return user.email