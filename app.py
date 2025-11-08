import os
import json
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from models import db, User, SIPPlan, SWPPlan
from forms import RegistrationForm, LoginForm, SIPForm, SWPForm

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Create database tables
with app.app_context():
    db.create_all()

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        # Check if user already exists
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered. Please use a different email.', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already taken. Please choose another.', 'danger')
            return redirect(url_for('register'))
        
        # Create new user
        user = User(
            username=form.username.data,
            email=form.email.data
        )
        user.set_password(form.password.data)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        
        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        
        flash('Login failed. Check your email and password.', 'danger')
    
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get user's latest SIP plan
    latest_sip = SIPPlan.query.filter_by(user_id=current_user.id).order_by(SIPPlan.created_at.desc()).first()
    latest_swp = SWPPlan.query.filter_by(user_id=current_user.id).order_by(SWPPlan.created_at.desc()).first()
    
    return render_template('dashboard.html', 
                         latest_sip=latest_sip,
                         latest_swp=latest_swp)

# SIP Calculator
@app.route('/sip', methods=['GET', 'POST'])
@login_required
def sip_calculator():
    form = SIPForm()
    result = None
    chart_data = None
    
    if form.validate_on_submit():
        # Save SIP plan
        sip_plan = SIPPlan(
            user_id=current_user.id,
            monthly_investment=form.monthly_investment.data,
            step_up_rate=form.step_up_rate.data / 100,  # Convert percentage to decimal
            investment_years=form.investment_years.data,
            rate_of_return=form.rate_of_return.data / 100,  # Convert percentage to decimal
            current_investment=form.current_investment.data or 0,
            inflation_rate=form.inflation_rate.data / 100
        )
        
        db.session.add(sip_plan)
        db.session.commit()
        
        # Calculate SIP
        monthly_rate = (form.rate_of_return.data / 100) / 12
        months = form.investment_years.data * 12
        monthly_investment = form.monthly_investment.data
        step_up = form.step_up_rate.data / 100
        current_investment = form.current_investment.data or 0
        
        # Initialize variables
        total_invested = current_investment
        corpus = current_investment
        data = []
        
        for month in range(1, months + 1):
            # Apply step-up annually (every 12 months, except first month)
            if month > 1 and (month - 1) % 12 == 0:
                monthly_investment *= (1 + step_up)
            
            # Add monthly investment
            total_invested += monthly_investment
            
            # Calculate returns
            corpus = (corpus + monthly_investment) * (1 + monthly_rate)
            
            # Store yearly data
            if month % 12 == 0:
                year = month // 12
                data.append({
                    'year': year,
                    'invested': total_invested,
                    'corpus': corpus,
                    'returns': corpus - total_invested
                })
        
        # Inflation-adjusted corpus (approx. discounting to present value)
        infl_annual = form.inflation_rate.data / 100
        real_corpus = corpus / ((1 + infl_annual) ** (months / 12)) if infl_annual > -1 else corpus

        # Prepare result
        result = {
            'total_invested': total_invested,
            'final_corpus': corpus,
            'final_corpus_real': real_corpus,
            'total_returns': corpus - total_invested,
            'xirr': ((corpus / current_investment) ** (12 / months) - 1) * 100 if current_investment > 0 else 0
        }
        
        # Prepare chart data
        chart_data = {
            'labels': [f"Year {d['year']}" for d in data],
            'invested': [round(d['invested'], 2) for d in data],
            'corpus': [round(d['corpus'], 2) for d in data],
            'returns': [round(d['returns'], 2) for d in data]
        }
        
        # Update SIP plan with final values
        sip_plan.total_invested = total_invested
        sip_plan.total_corpus = corpus
        sip_plan.rate_of_return = form.rate_of_return.data / 100  # Store as decimal
        sip_plan.inflation_rate = infl_annual
        db.session.commit()
        
        # Get updated SIP history
        sip_history = SIPPlan.query.filter_by(user_id=current_user.id).order_by(SIPPlan.created_at.desc()).all()
        
        return render_template('sip_calculator.html',
                            form=form,
                            result=result,
                            chart_data=json.dumps(chart_data) if chart_data else None,
                            sip_history=sip_history)
    
    # For GET request or invalid form
    sip_history = SIPPlan.query.filter_by(user_id=current_user.id).order_by(SIPPlan.created_at.desc()).all()
    
    return render_template('sip_calculator.html',
                        form=form,
                        result=result,
                        chart_data=chart_data,
                        sip_history=sip_history)
# SWP Calculator
@app.route('/swp', methods=['GET', 'POST'])
@login_required
def swp_calculator():
    form = SWPForm()
    result = None
    chart_data = None
    swp_history = SWPPlan.query.filter_by(user_id=current_user.id).order_by(SWPPlan.created_at.desc()).all()
    
    # Auto-fill with latest SIP data if available
    if request.method == 'GET':
        latest_sip = SIPPlan.query.filter_by(user_id=current_user.id).order_by(SIPPlan.created_at.desc()).first()
        if latest_sip and latest_sip.total_corpus:
            form.corpus_amount.data = latest_sip.total_corpus
            form.annual_return_rate.data = latest_sip.rate_of_return * 100  # Use SIP's rate of return
            form.annual_inflation_rate.data = (latest_sip.rate_of_return * 100) - 2  # Default 2% real return

    if form.validate_on_submit():
        # SWP calculation logic
        monthly_withdrawal = form.monthly_withdrawal.data
        corpus = form.corpus_amount.data
        inflation_rate = form.annual_inflation_rate.data / 100
        return_rate = form.annual_return_rate.data / 100
        
        months = 0
        remaining_corpus = corpus
        data = []
        
        while remaining_corpus > 0 and months < 50*12:  # Max 50 years
            # Adjust withdrawal for inflation
            adjusted_withdrawal = monthly_withdrawal * ((1 + inflation_rate/12) ** months)
            
            # Calculate monthly returns and adjust for inflation
            monthly_interest = remaining_corpus * (return_rate / 12)
            remaining_corpus = remaining_corpus + monthly_interest - adjusted_withdrawal
            
            if remaining_corpus <= 0:
                remaining_corpus = 0
                break
                
            months += 1
            if months % 12 == 0:  # Record yearly data
                data.append({
                    'year': months // 12,
                    'corpus': remaining_corpus,
                    'withdrawal': adjusted_withdrawal * 12  # Annual withdrawal
                })
        
        # Save to database
        swp_plan = SWPPlan(
            user_id=current_user.id,
            corpus_amount=corpus,
            monthly_withdrawal=monthly_withdrawal,
            annual_inflation_rate=inflation_rate * 100,
            annual_return_rate=return_rate * 100
        )
        db.session.add(swp_plan)
        db.session.commit()
        
        # Prepare chart data
        chart_data = {
            'labels': [f"Year {d['year']}" for d in data],
            'corpus': [round(d['corpus'], 2) for d in data],
            'withdrawal': [round(d['withdrawal'], 2) for d in data]
        }
        
        result = {
            'years': months // 12,
            'months': months % 12,
            'total_withdrawn': sum(d['withdrawal'] for d in data),
            'final_corpus': remaining_corpus
        }
        
        # Render page with results
        return render_template(
            'swp_calculator.html',
            form=form,
            result=result,
            chart_data=json.dumps(chart_data) if chart_data else None,
            swp_history=swp_history
        )
    
    # Get user's SWP history
    swp_history = SWPPlan.query.filter_by(user_id=current_user.id).order_by(SWPPlan.created_at.desc()).all()
    
    return render_template('swp_calculator.html', 
                         form=form, 
                         result=result, 
                         chart_data=json.dumps(chart_data) if chart_data else None,
                         swp_history=swp_history)

if __name__ == '__main__':
    app.run(debug=True)
