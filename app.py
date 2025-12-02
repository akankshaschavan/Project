import pandas as pd
import numpy as np
import joblib
from flask import Flask, render_template, request, redirect, url_for, flash, session
from tensorflow.keras.models import load_model
from sklearn.preprocessing import StandardScaler
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change this to a random secret key

# Load the trained ANNsss model
ann_model = load_model("fake_account_ann_model.h5")

# Load the same scaler used for training
scaler = joblib.load("scaler.pkl")

# Database initialization
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT UNIQUE
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# User registration
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form.get('email', '')

        if not username or not password:
            flash('Username and password are required!', 'error')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        try:
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)', 
                          (username, hashed_password, email))
            conn.commit()
            conn.close()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists!', 'error')
            return redirect(url_for('register'))
    
    return render_template('register.html')

# User login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            flash('Login successful!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Invalid username or password!', 'error')
            return redirect(url_for('login'))
    
    return render_template('login.html')

# User logout
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# Home page (protected route)
@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')

# Prediction route (protected)
@app.route('/predict', methods=['POST'])
def predict():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    try:
        # Get form data
        form_data = {
            "AbuseReports": float(request.form['AbuseReports']),
            "RejectedFriendRequests": float(request.form['RejectedFriendRequests']),
            "UnacceptedFriendRequests": float(request.form['UnacceptedFriendRequests']),
            "Friends": float(request.form['Friends']),
            "Followers": float(request.form['Followers']),
            "LikesToUnknown": float(request.form['LikesToUnknown']),
            "CommentsPerDay": float(request.form['CommentsPerDay'])
        }

        # Convert to DataFrame and normalize
        df = pd.DataFrame([form_data])
        df_scaled = scaler.transform(df)

        # Predict using ANN
        prediction = ann_model.predict(df_scaled)

        # Get the predicted class and confidence
        predicted_class = np.argmax(prediction)
        confidence = float(np.max(prediction)) * 100  # Convert to percentage

        result = "Fake" if predicted_class == 1 else "Real"

        return render_template('result.html', result=result, confidence=confidence)

    except Exception as e:
        return render_template('result.html', result=f"Error: {str(e)}", confidence=None)

if __name__ == '__main__':
    app.run(debug=True)