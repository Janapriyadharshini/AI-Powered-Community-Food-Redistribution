# --- app.py (Final Version with Real Chart Data) ---

from flask import Flask, request, jsonify, render_template, redirect, url_for, session
from flask_cors import CORS
import os
import random
from spoilage_detection import predict_spoilage
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, extract # <-- 'extract'-a inga serthukonga
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
CORS(app)
app.secret_key = 'a-very-strong-secret-key-that-no-one-can-guess'

UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Database setup
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'foodnet.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- MODELS (No changes here) ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

class Donation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    food_item = db.Column(db.String(100), nullable=False)
    expiry_date = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.String(50), nullable=False)
    address = db.Column(db.Text, nullable=False)
    username = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Volunteer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    area = db.Column(db.String(150), nullable=False)
    username = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# --- ROUTES (No changes here) ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        if not username or not email or not password: return "Please fill all fields", 400
        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first(): return "Username or email already registered", 400
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, email=email, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if not username or not password: return "Please enter username and password", 400
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['username'] = username
            session['email'] = user.email
            return redirect(url_for('available_donations'))
        else:
            return "Invalid username or password", 401
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- PRIVATE ROUTES (No changes here) ---
@app.route('/available_donations')
def available_donations():
    if 'username' not in session: return redirect(url_for('login'))
    all_donations = Donation.query.order_by(Donation.created_at.desc()).all()
    return render_template('available_donations.html', donations=all_donations)

@app.route('/detect')
def detect():
    if 'username' not in session: return redirect(url_for('login'))
    return render_template('detect.html')

@app.route('/donate')
def donate():
    if 'username' not in session: return redirect(url_for('login'))
    return render_template('donate.html')

@app.route('/volunteer')
def volunteer():
    if 'username' not in session: return redirect(url_for('login'))
    return render_template('volunteer.html')

@app.route('/analytics')
def analytics():
    if 'username' not in session: return redirect(url_for('login'))
    return render_template('analytics.html')

# --- API ENDPOINTS ---

@app.route('/submit-donation', methods=['POST'])
def submit_donation():
    if 'username' not in session: return jsonify({'error': 'Unauthorized'}), 401
    data = request.form
    donation = Donation(name=data.get('name'), phone=data.get('phone'), email=data.get('email'), food_item=data.get('food_item'), expiry_date=data.get('expiry_date'), quantity=data.get('quantity'), address=data.get('address'), username=session['username'])
    db.session.add(donation)
    db.session.commit()
    return jsonify({'message': 'Donation submitted successfully!'})

@app.route('/submit-volunteer', methods=['POST'])
def submit_volunteer():
    if 'username' not in session: return jsonify({'error': 'Unauthorized'}), 401
    data = request.form
    volunteer = Volunteer(name=data.get('name'), email=data.get('email'), phone=data.get('phone'), area=data.get('area'), username=session['username'])
    db.session.add(volunteer)
    db.session.commit()
    return jsonify({'message': 'Volunteer request submitted successfully!'})

# --- MAATHAPATTA (CHANGED) ANALYTICS API ---
# --- MAATHAPATTA (CHANGED) ANALYTICS API ---
@app.route('/api/analytics-data')
def analytics_data():
    # Part 1: Real Counts
    total_users = User.query.count()
    total_donations = Donation.query.count()
    total_volunteers = Volunteer.query.count()

    # Part 2: Food Category Data (Real Data)
    food_category_data = db.session.query(
        Donation.food_item,
        func.count(Donation.food_item).label('count')
    ).group_by(Donation.food_item).order_by(func.count(Donation.food_item).desc()).limit(5).all()
    food_labels = [item[0] for item in food_category_data]
    food_values = [item[1] for item in food_category_data]

    # Part 3: City Data (Real Data)
    city_data_query = db.session.query(
        Donation.address,
        func.count(Donation.address).label('count')
    ).group_by(Donation.address).order_by(func.count(Donation.address).desc()).limit(5).all()
    city_labels = [item[0] for item in city_data_query]
    city_values = [item[1] for item in city_data_query]

    # Part 4: Monthly Donations (Real Data)
    monthly_donations_query = db.session.query(
        extract('year', Donation.created_at).label('year'),
        extract('month', Donation.created_at).label('month'),
        func.count(Donation.id).label('count')
    ).group_by('year', 'month').order_by(
        extract('year', Donation.created_at).desc(),
        extract('month', Donation.created_at).desc()
    ).limit(6).all()

    monthly_labels = []
    monthly_values = []
    for item in reversed(monthly_donations_query):
        month_name = datetime(item.year, item.month, 1).strftime('%b')
        monthly_labels.append(f"{month_name} {item.year}")
        monthly_values.append(item.count)  # <-- real count, no multiplication

    # Part 5: Final JSON Response with corrected real numbers
    data = {
        "mealsDelivered": total_donations,       # real donation count
        "registeredDonors": total_users,         # real user count
        "volunteersActive": total_volunteers,    # real volunteer count
        "pickupLocations": total_donations,      # real donation locations
        "foodCategoryLabels": food_labels,
        "foodCategoryValues": food_values,
        "cityLabels": city_labels,
        "cityValues": city_values,
        "monthlyLabels": monthly_labels,
        "monthlyValues": monthly_values,
        "spoilageData": [random.randint(50, 800) for _ in range(len(monthly_values))],  # still dummy
    }

    return jsonify(data)


@app.route('/predict', methods=['POST'])
def predict():
    if 'image' not in request.files: return jsonify({'error': 'No image uploaded'}), 400
    image = request.files['image']
    if image.filename == '': return jsonify({'error': 'No selected file'}), 400
    image_path = os.path.join(UPLOAD_FOLDER, image.filename)
    image.save(image_path)
    result = predict_spoilage(image_path)
    return jsonify({'result': result})

@app.route('/init-sample-data')
def init_sample_data():
    if not User.query.filter_by(username='testuser').first():
        user = User(username='testuser', email='test@example.com', password=generate_password_hash('1234'))
        db.session.add(user)
    if not Donation.query.first():
        donation = Donation(name='John Doe', phone='9876543210', email='john@example.com', food_item='Rice', expiry_date='2025-08-20', quantity='5 kg', address='Chennai', username='testuser')
        db.session.add(donation)
    if not Volunteer.query.first():
        volunteer = Volunteer(name='Jane Smith', email='jane@example.com', phone='9123456780', area='Central City', username='testuser')
        db.session.add(volunteer)
    db.session.commit()
    return "Sample data inserted into foodnet.db"

if __name__ == '__main__':
    import sys
    with app.app_context():
        try:
            db.create_all()
            print("Database tables created successfully.")
        except Exception as e:
            print("Error creating tables:", e)
            sys.exit(1)
    app.run(debug=True, host='0.0.0.0', port=5000)