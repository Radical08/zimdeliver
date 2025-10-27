
#!/usr/bin/env python3
"""
ZimDeliver Setup Script
Run this to quickly set up the application
"""
import os
import sys
import subprocess
import sqlite3

def run_command(command, description):
    """Run a shell command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def create_env_file():
    """Create .env file with default configuration"""
    env_content = """# Flask Configuration
SECRET_KEY=your-super-secret-key-change-in-production-12345
DATABASE_URL=sqlite:///zimdeliver.db

# Email Configuration (Optional)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

# App Settings
DEBUG=True
BASE_FEE=30
COMMISSION_RATE=0.15

# API Keys (Optional)
CURRENCY_API_KEY=your-free-currency-api-key
OPENROUTE_API_KEY=your-openroute-api-key
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    print("✅ Created .env file with default configuration")

def create_upload_dirs():
    """Create necessary upload directories"""
    directories = [
        'app/static/uploads/profiles',
        'app/static/uploads/vehicles',
        'app/static/uploads/chat'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        # Create .gitkeep file
        with open(os.path.join(directory, '.gitkeep'), 'w') as f:
            f.write('')
    
    print("✅ Created upload directories")

def setup_database():
    """Initialize the database"""
    try:
        # Import after dependencies are installed
        from app import create_app, db
        
        app = create_app()
        with app.app_context():
            db.create_all()
            print("✅ Database tables created successfully")
            
            # Create a default admin user
            from app.models import Admin, UserType, UserStatus
            from werkzeug.security import generate_password_hash
            
            # Check if admin already exists
            admin = Admin.query.filter_by(email='admin@zimdeliver.com').first()
            if not admin:
                admin = Admin(
                    name='System Administrator',
                    email='admin@zimdeliver.com',
                    phone='0770000000',
                    password_hash=generate_password_hash('admin123'),
                    user_type=UserType.ADMIN,
                    status=UserStatus.ACTIVE
                )
                db.session.add(admin)
                db.session.commit()
                print("✅ Default admin user created:")
                print("   Email: admin@zimdeliver.com")
                print("   Password: admin123")
            
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
        return False
    
    return True

def main():
    """Main setup function"""
    print("🚀 ZimDeliver Setup Script")
    print("=" * 50)
    
    # Check Python version
    if sys.version_info < (3, 9):
        print("❌ Python 3.9 or higher is required")
        sys.exit(1)
    
    # Create virtual environment
    if not os.path.exists('venv'):
        if not run_command('python -m venv venv', 'Creating virtual environment'):
            sys.exit(1)
    
    # Activate virtual environment and install dependencies
    if os.name == 'nt':  # Windows
        pip_path = 'venv\\Scripts\\pip'
        python_path = 'venv\\Scripts\\python'
    else:  # Unix/Linux/Mac
        pip_path = 'venv/bin/pip'
        python_path = 'venv/bin/python'
    
    # Install dependencies
    if not run_command(f'{pip_path} install -r requirements.txt', 'Installing dependencies'):
        print("⚠️  Trying alternative pip command...")
        if not run_command(f'{python_path} -m pip install -r requirements.txt', 'Installing dependencies with alternative command'):
            sys.exit(1)
    
    # Create environment file
    create_env_file()
    
    # Create upload directories
    create_upload_dirs()
    
    # Setup database
    if not setup_database():
        print("⚠️  Database setup had issues, but continuing...")
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Edit .env file with your actual configuration")
    print("2. Run the application: python run.py")
    print("3. Open http://localhost:5000 in your browser")
    print("\n🔧 Default admin login:")
    print("   Email: admin@zimdeliver.com")
    print("   Password: admin123")
    
    # Ask if user wants to run the app now
    response = input("\n🚀 Do you want to start the application now? (y/n): ")
    if response.lower() in ['y', 'yes']:
        print("\nStarting ZimDeliver...")
        if os.name == 'nt':  # Windows
            os.system(f'{python_path} run.py')
        else:  # Unix/Linux/Mac
            os.system(f'{python_path} run.py')

if __name__ == '__main__':
    main()