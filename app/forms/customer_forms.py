from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, FloatField, FileField
from wtforms.validators import DataRequired, Length, Optional

class CustomerProfileForm(FlaskForm):
    first_name = StringField('👤 First Name', validators=[DataRequired(), Length(max=50)])
    last_name = StringField('👤 Last Name', validators=[DataRequired(), Length(max=50)])
    phone = StringField('📞 Phone', validators=[DataRequired(), Length(max=20)])
    profile_picture = FileField('📸 Profile Picture')
    submit = SubmitField('💾 Update Profile')

class AddressForm(FlaskForm):
    address = TextAreaField('🏠 Address', validators=[DataRequired()])
    latitude = FloatField('📍 Latitude', validators=[Optional()])
    longitude = FloatField('📍 Longitude', validators=[Optional()])
    submit = SubmitField('💾 Save Address')