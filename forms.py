from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, FloatField, IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', 
                                   validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class SIPForm(FlaskForm):
    monthly_investment = FloatField('Monthly Investment (₹)', 
                                  validators=[DataRequired(), NumberRange(min=500)])
    step_up_rate = FloatField('Step-up Rate (% per year)', 
                            validators=[NumberRange(min=0, max=100), DataRequired()], 
                            default=10.0)
    investment_years = IntegerField('Investment Period (Years)', 
                                  validators=[DataRequired(), NumberRange(min=1, max=50)])
    rate_of_return = FloatField('Expected Annual Return (%)', 
                              validators=[DataRequired(), NumberRange(min=0, max=100)])
    inflation_rate = FloatField('Expected Annual Inflation (%)',
                              validators=[DataRequired(), NumberRange(min=0, max=50)],
                              default=6.0)
    current_investment = FloatField('Current Investment (₹)', 
                                  validators=[NumberRange(min=0)],
                                  default=0.0)
    submit = SubmitField('Calculate SIP')

class SWPForm(FlaskForm):
    corpus_amount = FloatField('Corpus Amount (₹)', 
                             validators=[DataRequired(), NumberRange(min=100000)])
    monthly_withdrawal = FloatField('Monthly Withdrawal (₹)', 
                                  validators=[DataRequired(), NumberRange(min=1000)])
    annual_inflation_rate = FloatField('Expected Annual Inflation Rate (%)', 
                                     validators=[DataRequired(), 
                                                NumberRange(min=0, max=50)],
                                     default=6.0)
    annual_return_rate = FloatField('Expected Annual Return Rate (%)', 
                                  validators=[DataRequired(), 
                                             NumberRange(min=0, max=100)],
                                  default=8.0)
    submit = SubmitField('Calculate SWP')
