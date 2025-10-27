from flask import Blueprint, request, jsonify, render_template, flash, redirect, url_for  # Added imports
from flask_login import login_required, current_user
from app import db
from app.models import Commission, WeeklySettlement, Driver, UserType, CommissionStatus
from datetime import datetime, timedelta

payment_bp = Blueprint('payment', __name__)

@payment_bp.route('/commission/settlement')
@login_required
def commission_settlement():
    """Commission settlement for drivers"""
    if current_user.user_type != UserType.DRIVER:
        flash('❌ Access denied. Driver account required.', 'danger')
        return redirect(url_for('auth.login'))
    
    # Get current week
    week_start = datetime.now().date() - timedelta(days=datetime.now().weekday())
    week_end = week_start + timedelta(days=6)
    
    # Get weekly commissions
    weekly_commissions = Commission.query.filter_by(
        driver_id=current_user.id,
        week_start=week_start
    ).all()
    
    # Get or create weekly settlement
    settlement = WeeklySettlement.query.filter_by(
        driver_id=current_user.id,
        week_start=week_start
    ).first()
    
    if not settlement:
        settlement = WeeklySettlement(
            driver_id=current_user.id,
            week_start=week_start,
            week_end=week_end
        )
        settlement.calculate_totals()
        db.session.add(settlement)
        db.session.commit()
    
    # Get payment history
    payment_history = WeeklySettlement.query.filter_by(
        driver_id=current_user.id
    ).order_by(WeeklySettlement.week_start.desc()).limit(12).all()
    
    return render_template('driver/commission_settlement.html',
                         weekly_commissions=weekly_commissions,
                         settlement=settlement,
                         payment_history=payment_history)

@payment_bp.route('/commission/mark-paid', methods=['POST'])
@login_required
def mark_commission_paid():
    """Mark commission as paid (Admin only)"""
    if current_user.user_type != UserType.ADMIN:
        return jsonify({'error': 'Access denied'}), 403
    
    try:
        data = request.get_json()
        driver_id = data.get('driver_id')
        week_start_str = data.get('week_start')
        amount_paid = float(data.get('amount_paid', 0))
        
        week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()
        
        # Get settlement
        settlement = WeeklySettlement.query.filter_by(
            driver_id=driver_id,
            week_start=week_start
        ).first()
        
        if not settlement:
            return jsonify({'error': 'Settlement not found'}), 404
        
        # Update settlement
        settlement.amount_paid += amount_paid
        settlement.balance = settlement.total_commission - settlement.amount_paid
        
        if settlement.balance <= 0:
            settlement.status = CommissionStatus.PAID
        
        # Mark individual commissions as paid
        commissions = Commission.query.filter_by(
            driver_id=driver_id,
            week_start=week_start
        ).all()
        
        for commission in commissions:
            if commission.status != CommissionStatus.PAID:
                commission.paid_at = datetime.utcnow()
                commission.status = CommissionStatus.PAID
        
        db.session.commit()
        
        # Notify driver
        from app.utils.notifications import send_notification
        send_notification(
            driver_id,
            'commission_paid',
            '💰 Commission Payment Received',
            f'Your commission of R{amount_paid:.2f} for week {week_start_str} has been processed.'
        )
        
        return jsonify({
            'success': True,
            'message': f'Commission marked as paid for driver {driver_id}',
            'new_balance': settlement.balance
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/driver/payments')
@login_required
def driver_payments():
    """Driver payment history"""
    if current_user.user_type != UserType.DRIVER:
        flash('❌ Access denied.', 'danger')
        return redirect(url_for('auth.login'))
    
    settlements = WeeklySettlement.query.filter_by(
        driver_id=current_user.id
    ).order_by(WeeklySettlement.week_start.desc()).all()
    
    return render_template('driver/payment_history.html', settlements=settlements)

@payment_bp.route('/admin/commission-overview')
@login_required
def admin_commission_overview():
    """Admin commission overview"""
    if current_user.user_type != UserType.ADMIN:
        flash('❌ Access denied.', 'danger')
        return redirect(url_for('auth.login'))
    
    # Get current week
    week_start = datetime.now().date() - timedelta(days=datetime.now().weekday())
    
    # Get all drivers with pending commissions
    drivers_with_commissions = db.session.query(
        Driver,
        db.func.sum(Commission.commission_amount).label('total_commission'),
        db.func.sum(Commission.commission_amount).filter(
            Commission.status == CommissionStatus.PAID
        ).label('paid_commission'),
        db.func.sum(Commission.commission_amount).filter(
            Commission.status == CommissionStatus.PENDING
        ).label('pending_commission')
    ).join(Commission).filter(
        Commission.week_start == week_start
    ).group_by(Driver.id).all()
    
    total_weekly_commission = db.session.query(
        db.func.sum(Commission.commission_amount)
    ).filter(Commission.week_start == week_start).scalar() or 0
    
    total_paid_commission = db.session.query(
        db.func.sum(Commission.commission_amount)
    ).filter(
        Commission.week_start == week_start,
        Commission.status == CommissionStatus.PAID
    ).scalar() or 0
    
    total_pending_commission = total_weekly_commission - total_paid_commission
    
    return render_template('admin/commission_overview.html',
                         drivers_with_commissions=drivers_with_commissions,
                         total_weekly_commission=total_weekly_commission,
                         total_paid_commission=total_paid_commission,
                         total_pending_commission=total_pending_commission,
                         week_start=week_start)

@payment_bp.route('/api/commission-stats')
@login_required
def api_commission_stats():
    """API endpoint for commission statistics"""
    if current_user.user_type != UserType.ADMIN:
        return jsonify({'error': 'Access denied'}), 403
    
    try:
        # Weekly stats
        week_start = datetime.now().date() - timedelta(days=datetime.now().weekday())
        
        total_commission = db.session.query(
            db.func.sum(Commission.commission_amount)
        ).filter(Commission.week_start == week_start).scalar() or 0
        
        paid_commission = db.session.query(
            db.func.sum(Commission.commission_amount)
        ).filter(
            Commission.week_start == week_start,
            Commission.status == CommissionStatus.PAID
        ).scalar() or 0
        
        pending_commission = total_commission - paid_commission
        
        # Monthly stats
        month_start = datetime.now().date().replace(day=1)
        monthly_commission = db.session.query(
            db.func.sum(Commission.commission_amount)
        ).filter(Commission.created_at >= month_start).scalar() or 0
        
        return jsonify({
            'success': True,
            'stats': {
                'weekly_total': total_commission,
                'weekly_paid': paid_commission,
                'weekly_pending': pending_commission,
                'monthly_total': monthly_commission,
                'currency': 'ZAR'
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500