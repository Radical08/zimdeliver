from app import create_app, socketio
import os

# Determine the environment
environment = os.environ.get('FLASK_ENV', 'development')
app = create_app(environment)

if __name__ == '__main__':
    if environment == 'production':
        # In production, use gunicorn + eventlet
        socketio.run(app, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
    else:
        # In development, use Flask's built-in server
        socketio.run(app, debug=True, host='0.0.0.0', port=5000)