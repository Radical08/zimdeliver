from flask import Blueprint, render_template
from datetime import datetime

static_pages_bp = Blueprint('static_pages', __name__)

@static_pages_bp.route('/about')
def about():
    return render_template('static/about.html')

@static_pages_bp.route('/privacy-policy')
def privacy_policy():
    return render_template('static/privacy_policy.html', now=datetime.now())

@static_pages_bp.route('/terms')
def terms():
    return render_template('static/terms.html', now=datetime.now())

@static_pages_bp.route('/contact')
def contact():
    return render_template('static/contact.html')

# Register custom Jinja2 filters
@static_pages_bp.app_template_filter('datetimeformat')
def datetimeformat(value, format='%B %d, %Y'):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return value.strftime(format)