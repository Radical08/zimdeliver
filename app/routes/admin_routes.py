from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import User, Customer, Driver, Admin, Order, Commission, UserType, UserStatus, OrderStatus
from app.utils.notifications import send_notification
import json
from datetime import datetime, timedelta

admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
@login_required
def require_admin():
    """Ensure only admins can access admin routes"""
    if not current_user.is_authenticated or current_user.user_type != UserType.ADMIN:
        flash('❌ Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('auth.login'))

@admin_bp.route('/dashboard')
def dashboard():
    """Admin dashboard"""
    # Statistics
    total_customers = Customer.query.count()
    total_drivers = Driver.query.count()
    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status=OrderStatus.PENDING).count()
    pending_drivers = Driver.query.filter_by(status=UserStatus.PENDING).count()
    
    # Weekly commission
    week_start = datetime.now().date() - timedelta(days=datetime.now().weekday())
    week_end = week_start + timedelta(days=6)
    weekly_commission = db.session.query(db.func.sum(Commission.commission_amount)).filter(
        Commission.week_start == week_start,
        Commission.status == 'paid'
    ).scalar() or 0
    
    # Recent orders
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html',
                         total_customers=total_customers,
                         total_drivers=total_drivers,
                         total_orders=total_orders,
                         pending_orders=pending_orders,
                         pending_drivers=pending_drivers,
                         weekly_commission=weekly_commission,
                         recent_orders=recent_orders)

@admin_bp.route('/drivers')
def drivers():
    """Driver management"""
    drivers = Driver.query.all()
    return render_template('admin/drivers.html', drivers=drivers)

@admin_bp.route('/driver/<int:driver_id>/verify', methods=['POST'])
def verify_driver(driver_id):
    """Verify/approve a driver"""
    driver = Driver.query.get_or_404(driver_id)
    
    if driver.status == UserStatus.PENDING:
        driver.status = UserStatus.ACTIVE
        db.session.commit()
        
        # Send notification to driver
        send_notification(
            driver.id,
            'account_approved',
            '🎉 Account Verified!',
            'Your driver account has been approved. You can now start accepting deliveries.'
        )
        
        flash('✅ Driver verified successfully!', 'success')
    else:
        flash('⚠️ Driver is already verified.', 'warning')
    
    return redirect(url_for('admin.drivers'))

@admin_bp.route('/driver/<int:driver_id>/reject', methods=['POST'])
def reject_driver(driver_id):
    """Reject a driver application"""
    driver = Driver.query.get_or_404(driver_id)
    
    if driver.status == UserStatus.PENDING:
        driver.status = UserStatus.REJECTED
        db.session.commit()
        
        # Send notification to driver
        send_notification(
            driver.id,
            'account_rejected',
            '❌ Account Rejected',
            'Your driver application has been rejected. Please contact support for more information.'
        )
        
        flash('❌ Driver application rejected.', 'info')
    else:
        flash('⚠️ Cannot reject an active driver.', 'warning')
    
    return redirect(url_for('admin.drivers'))

@admin_bp.route('/customers')
def customers():
    """Customer management"""
    customers = Customer.query.all()
    return render_template('admin/customers.html', customers=customers)

@admin_bp.route('/orders')
def orders():
    """Order management"""
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)

@admin_bp.route('/finance')
def finance():
    """Financial management"""
    # Commission summary
    commissions = Commission.query.order_by(Commission.created_at.desc()).limit(50).all()
    
    # Weekly totals
    week_start = datetime.now().date() - timedelta(days=datetime.now().weekday())
    week_end = week_start + timedelta(days=6)
    
    total_commission = db.session.query(db.func.sum(Commission.commission_amount)).filter(
        Commission.week_start == week_start
    ).scalar() or 0
    
    paid_commission = db.session.query(db.func.sum(Commission.commission_amount)).filter(
        Commission.week_start == week_start,
        Commission.status == 'paid'
    ).scalar() or 0
    
    pending_commission = total_commission - paid_commission
    
    return render_template('admin/finance.html',
                         commissions=commissions,
                         total_commission=total_commission,
                         paid_commission=paid_commission,
                         pending_commission=pending_commission,
                         week_start=week_start,
                         week_end=week_end)

@admin_bp.route('/settings', methods=['GET', 'POST'])
def settings():
    """System settings"""
    if request.method == 'POST':
        # Update pricing settings
        base_fee = float(request.form.get('base_fee', 30))
        rate_per_km = float(request.form.get('rate_per_km', 5))
        
        # In a real app, you'd save these to a settings table
        flash('✅ Settings updated successfully!', 'success')
        return redirect(url_for('admin.settings'))
    
    return render_template('admin/settings.html')

@admin_bp.route('/api/stats')
def api_stats():
    """API endpoint for dashboard statistics"""
    # Real-time stats for dashboard
    stats = {
        'total_orders': Order.query.count(),
        'pending_orders': Order.query.filter_by(status=OrderStatus.PENDING).count(),
        'active_drivers': Driver.query.filter_by(status=UserStatus.ACTIVE, is_available=True).count(),
        'today_earnings': 0  # You can implement this based on your needs
    }
    
    return jsonify(stats)