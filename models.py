from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    sip_plans = db.relationship('SIPPlan', backref='user', lazy=True)
    swp_plans = db.relationship('SWPPlan', backref='user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class SIPPlan(db.Model):
    __tablename__ = 'sip_plans'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    monthly_investment = db.Column(db.Float, nullable=False)
    step_up_rate = db.Column(db.Float, default=0.0)
    investment_years = db.Column(db.Integer, nullable=False)
    rate_of_return = db.Column(db.Float, nullable=False)
    current_investment = db.Column(db.Float, default=0.0)
    inflation_rate = db.Column(db.Float, default=0.0)  # stored as decimal, e.g., 0.06 for 6%
    total_invested = db.Column(db.Float, default=0.0)
    total_corpus = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class SWPPlan(db.Model):
    __tablename__ = 'swp_plans'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    corpus_amount = db.Column(db.Float, nullable=False)
    monthly_withdrawal = db.Column(db.Float, nullable=False)
    annual_inflation_rate = db.Column(db.Float, nullable=False)
    annual_return_rate = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
