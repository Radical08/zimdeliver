from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, FloatField, IntegerField, FieldList, FormField
from wtforms.validators import DataRequired, NumberRange, Optional

class OrderItemForm(FlaskForm):
    description = TextAreaField('📦 Item Description', validators=[DataRequired()])
    quantity = IntegerField('🔢 Quantity', default=1, validators=[NumberRange(min=1)])
    special_instructions = TextAreaField('💡 Special Instructions')

class OrderForm(FlaskForm):
    description = TextAreaField('📋 Order Description', validators=[DataRequired()])
    collection_address = TextAreaField('🏢 Collection Address', validators=[DataRequired()])
    delivery_address = TextAreaField('🏠 Delivery Address', validators=[DataRequired()])
    collection_latitude = FloatField('📍 Collection Latitude', validators=[Optional()])
    collection_longitude = FloatField('📍 Collection Longitude', validators=[Optional()])
    delivery_latitude = FloatField('📍 Delivery Latitude', validators=[Optional()])
    delivery_longitude = FloatField('📍 Delivery Longitude', validators=[Optional()])
    submit = SubmitField('🚀 Create Order')