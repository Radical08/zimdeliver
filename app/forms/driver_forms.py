from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, BooleanField, FloatField, FileField
from wtforms.validators import DataRequired, Length, Optional, NumberRange

class DriverProfileForm(FlaskForm):
    first_name = StringField('👤 First Name', validators=[DataRequired(), Length(max=50)])
    last_name = StringField('👤 Last Name', validators=[DataRequired(), Length(max=50)])
    phone = StringField('📞 Phone', validators=[DataRequired(), Length(max=20)])
    profile_picture = FileField('📸 Profile Picture')
    current_latitude = FloatField('📍 Current Latitude', validators=[Optional()])
    current_longitude = FloatField('📍 Current Longitude', validators=[Optional()])
    submit = SubmitField('💾 Update Profile')

class VehicleForm(FlaskForm):
    bike_model = StringField('🏍️ Bike Model', validators=[DataRequired(), Length(max=100)])
    bike_registration = StringField('🔢 Bike Registration', validators=[DataRequired(), Length(max=20)])
    bike_color = StringField('🎨 Bike Color', validators=[Length(max=30)])
    bike_picture = FileField('🏍️ Bike Picture')
    submit = SubmitField('💾 Update Vehicle Info')