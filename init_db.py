from app import create_app, db
from app.models import User, Customer, Driver, Admin, UserType, UserStatus
from werkzeug.security import generate_password_hash
from datetime import datetime, timezone
import os

app = create_app()

with app.app_context():
    try:
        # Only create tables if they don't exist
        db.create_all()
        print("✅ Database tables checked/created successfully!")
        
        # Check if admin user already exists
        admin = Admin.query.filter_by(email='admin@zimdeliver.com').first()
        if not admin:
            admin = Admin(
                email='admin@zimdeliver.com',
                phone='+263771234567',
                password_hash=generate_password_hash('password123'),
                user_type=UserType.ADMIN.value,
                status=UserStatus.ACTIVE.value,
                name='System Administrator',
                created_at=datetime.now(timezone.utc)
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin user created: admin@zimdeliver.com / password123")
        else:
            print("✅ Admin user already exists")
        
        # Check if sample driver exists
        driver = Driver.query.filter_by(email='driver@example.com').first()
        if not driver:
            driver = Driver(
                first_name='John',
                last_name='Doe',
                email='driver@example.com',
                phone='+263772345678',
                password_hash=generate_password_hash('password123'),
                user_type=UserType.DRIVER.value,
                status=UserStatus.ACTIVE.value,
                id_number='63-123456-A-12',
                license_number='DRV123456',
                bike_model='Honda CG125',
                bike_registration='ABC1234',
                bike_color='Red',
                is_available=True,
                created_at=datetime.now(timezone.utc)
            )
            db.session.add(driver)
            db.session.commit()
            print("✅ Sample driver created: driver@example.com / password123")
        else:
            print("✅ Sample driver already exists")
        
        # Check if sample customer exists
        customer = Customer.query.filter_by(email='customer@example.com').first()
        if not customer:
            customer = Customer(
                first_name='Jane',
                last_name='Smith',
                email='customer@example.com',
                phone='+263773456789',
                password_hash=generate_password_hash('password123'),
                user_type=UserType.CUSTOMER.value,
                status=UserStatus.ACTIVE.value,
                address='123 Main Street, BeitBridge, Zimbabwe',
                created_at=datetime.now(timezone.utc)
            )
            db.session.add(customer)
            db.session.commit()
            print("✅ Sample customer created: customer@example.com / password123")
        else:
            print("✅ Sample customer already exists")
        
        print("🎉 Database initialization complete!")
        print("\n📋 Demo Accounts:")
        print("👑 Admin: admin@zimdeliver.com / password123")
        print("🏍️ Driver: driver@example.com / password123") 
        print("📦 Customer: customer@example.com / password123")
        
    except Exception as e:
        print(f"❌ Error during database initialization: {e}")
        db.session.rollback()