from app import db
from app.models import Commission, Order, Transaction, TransactionType
from datetime import datetime, timedelta

def calculate_commission(order_amount, commission_rate=0.15):
    """Calculate commission and driver earnings"""
    commission_amount = order_amount * commission_rate
    driver_earnings = order_amount - commission_amount
    return commission_amount, driver_earnings

def create_commission_record(order_id, driver_id, delivery_amount, commission_rate=0.15):
    """Create a commission record for a completed delivery"""
    try:
        # Calculate week range
        today = datetime.now().date()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        commission = Commission(
            driver_id=driver_id,
            order_id=order_id,
            delivery_amount=delivery_amount,
            commission_rate=commission_rate,
            week_start=week_start,
            week_end=week_end
        )
        
        commission.calculate_earnings()
        
        db.session.add(commission)
        
        # Create transaction record
        transaction = Transaction(
            order_id=order_id,
            transaction_type=TransactionType.COMMISSION,
            amount=commission.commission_amount,
            description=f"Commission for order #{order_id}"
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        return commission
        
    except Exception as e:
        db.session.rollback()
        raise e

def get_weekly_commission_summary(driver_id, week_start=None):
    """Get weekly commission summary for a driver"""
    if not week_start:
        week_start = datetime.now().date() - timedelta(days=datetime.now().weekday())
    
    week_end = week_start + timedelta(days=6)
    
    commissions = Commission.query.filter_by(
        driver_id=driver_id,
        week_start=week_start
    ).all()
    
    total_earnings = sum(comm.delivery_amount for comm in commissions)
    total_commission = sum(comm.commission_amount for comm in commissions)
    total_driver_earnings = sum(comm.driver_earnings for comm in commissions)
    
    return {
        'week_start': week_start,
        'week_end': week_end,
        'total_earnings': total_earnings,
        'total_commission': total_commission,
        'total_driver_earnings': total_driver_earnings,
        'delivery_count': len(commissions),
        'commissions': commissions
    }

def mark_commission_paid(commission_ids):
    """Mark commissions as paid"""
    try:
        commissions = Commission.query.filter(Commission.id.in_(commission_ids)).all()
        
        for commission in commissions:
            commission.status = 'paid'
            commission.paid_at = datetime.utcnow()
        
        db.session.commit()
        return True
        
    except Exception as e:
        db.session.rollback()
        return False

def get_driver_earnings_summary(driver_id, period_days=30):
    """Get driver earnings summary for a period"""
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=period_days)
    
    commissions = Commission.query.filter(
        Commission.driver_id == driver_id,
        Commission.created_at >= start_date
    ).all()
    
    total_earnings = sum(comm.driver_earnings for comm in commissions)
    total_commission = sum(comm.commission_amount for comm in commissions)
    total_deliveries = len(commissions)
    
    # Daily breakdown
    daily_breakdown = {}
    for comm in commissions:
        day = comm.created_at.date()
        if day not in daily_breakdown:
            daily_breakdown[day] = {
                'earnings': 0,
                'commission': 0,
                'deliveries': 0
            }
        
        daily_breakdown[day]['earnings'] += comm.driver_earnings
        daily_breakdown[day]['commission'] += comm.commission_amount
        daily_breakdown[day]['deliveries'] += 1
    
    return {
        'period': f'{start_date} to {end_date}',
        'total_earnings': total_earnings,
        'total_commission': total_commission,
        'total_deliveries': total_deliveries,
        'daily_breakdown': daily_breakdown
    }