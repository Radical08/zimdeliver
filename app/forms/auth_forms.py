from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, SelectField, FileField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from app.models import User

class LoginForm(FlaskForm):
    email = StringField('📧 Email', validators=[DataRequired(), Email()])
    password = PasswordField('🔒 Password', validators=[DataRequired()])
    user_type = SelectField('👤 User Type', choices=[
        ('customer', '👤 Customer'),
        ('driver', '🏍️ Driver'),
        ('admin', '👑 Admin')
    ], validators=[DataRequired()])
    submit = SubmitField('🚀 Login')

class CustomerRegistrationForm(FlaskForm):
    first_name = StringField('👤 First Name', validators=[DataRequired(), Length(max=50)])
    last_name = StringField('👤 Last Name', validators=[DataRequired(), Length(max=50)])
    email = StringField('📧 Email', validators=[DataRequired(), Email()])
    phone = StringField('📞 Phone', validators=[DataRequired(), Length(max=20)])
    address = TextAreaField('🏠 Address', validators=[DataRequired()])
    profile_picture = FileField('📸 Profile Picture (Optional)')
    password = PasswordField('🔒 Password', validators=[
        DataRequired(), 
        Length(min=6, message='Password must be at least 6 characters long')
    ])
    confirm_password = PasswordField('✅ Confirm Password', validators=[
        DataRequired(), 
        EqualTo('password', message='Passwords must match')
    ])
    submit = SubmitField('📝 Register as Customer')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('📧 This email is already registered.')

class DriverRegistrationForm(FlaskForm):
    first_name = StringField('👤 First Name', validators=[DataRequired(), Length(max=50)])
    last_name = StringField('👤 Last Name', validators=[DataRequired(), Length(max=50)])
    email = StringField('📧 Email', validators=[DataRequired(), Email()])
    phone = StringField('📞 Phone', validators=[DataRequired(), Length(max=20)])
    id_number = StringField('🆔 ID Number', validators=[DataRequired(), Length(max=20)])
    license_number = StringField('📄 License Number', validators=[DataRequired(), Length(max=50)])
    bike_model = StringField('🏍️ Bike Model', validators=[DataRequired(), Length(max=100)])
    bike_registration = StringField('🔢 Bike Registration', validators=[DataRequired(), Length(max=20)])
    bike_color = StringField('🎨 Bike Color', validators=[Length(max=30)])
    profile_picture = FileField('📸 Profile Picture (Optional)')
    bike_picture = FileField('🏍️ Bike Picture (Optional)')
    password = PasswordField('🔒 Password', validators=[
        DataRequired(), 
        Length(min=6, message='Password must be at least 6 characters long')
    ])
    confirm_password = PasswordField('✅ Confirm Password', validators=[
        DataRequired(), 
        EqualTo('password', message='Passwords must match')
    ])
    submit = SubmitField('📝 Register as Driver')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('📧 This email is already registered.')
    
    def validate_id_number(self, id_number):
        from app.models import Driver
        driver = Driver.query.filter_by(id_number=id_number.data).first()
        if driver:
            raise ValidationError('🆔 This ID number is already registered.')