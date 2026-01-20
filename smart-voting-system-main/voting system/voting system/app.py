from flask import Flask, render_template, Response, request, redirect, url_for, session, flash, send_file
import cv2
import os
import face_recognition
import sqlite3
import csv
import io
import threading
import tkinter as tk
from tkinter import messagebox

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change this to a strong secret key

DATABASE = 'voting.db'

# Ensure face_data folder exists
os.makedirs(os.path.join('assets', 'face_data'), exist_ok=True)

# Initialize webcam
camera = cv2.VideoCapture(0)

# Load Haar cascade for face detection
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
)

# Initialize database and create tables if they don't exist
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS votes_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        candidate_id TEXT NOT NULL,
        vote_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS voters (
        user_id TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'voter'
    );
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS candidates (
        candidate_id TEXT PRIMARY KEY,
        name TEXT NOT NULL
    );
    ''')

    # Add 'locked' column to 'candidates' if not exists
    try:
        cursor.execute("ALTER TABLE candidates ADD COLUMN locked INTEGER DEFAULT 0;")
    except sqlite3.OperationalError:
        # Column already exists
        pass

    # Insert default candidates if table is empty
    cursor.execute('SELECT COUNT(*) FROM candidates')
    if cursor.fetchone()[0] == 0:
        candidates = [('CPM', 'CPM', 0), ('BJP', 'BJP', 0), ('CPI', 'CPI', 0)]
        cursor.executemany('INSERT INTO candidates(candidate_id, name, locked) VALUES (?, ?, ?)', candidates)

    
    conn.commit()
    conn.close()


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Root route redirects to login or dashboard
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_id = request.form['user_id'].strip()
        password = request.form['password'].strip()

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM voters WHERE user_id = ? AND password = ?', (user_id, password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user_id
            session['is_admin'] = (user['role'] == 'admin')

            # ✅ Safely get 'voted' status
            voted_status = user['voted'] if 'voted' in user.keys() else 0

            # ✅ Reset face verification unless already voted
            if not voted_status:
                session['face_verified'] = False

            flash('Logged in successfully', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'danger')

    return render_template('login.html')



# Logout route
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    if session.get('is_admin'):
        candidates = conn.execute('SELECT * FROM candidates').fetchall()
        total_voters = conn.execute('SELECT COUNT(*) FROM voters').fetchone()[0]
        votes_count = conn.execute('SELECT COUNT(*) FROM votes_log').fetchone()[0]

        history = conn.execute('''
    SELECT v.user_id, c.name AS candidate_name, c.locked, v.vote_time
    FROM votes_log v
    JOIN candidates c ON v.candidate_id = c.name
    ORDER BY v.vote_time DESC
        ''').fetchall()


        conn.close()
        return render_template('admin_dashboard.html',
                               candidates=candidates,
                               total_voters=total_voters,
                               votes_count=votes_count,
                               history=history)

    else:
        user_id = session['user_id']
        vote = conn.execute('SELECT * FROM votes_log WHERE user_id = ?', (user_id,)).fetchone()
        conn.close()
        return render_template('voter_dashboard.html', user_id=user_id, vote=vote)



# Webcam video feed for live camera
def gen_frames():
    camera = cv2.VideoCapture(0)
    while True:
        success, frame = camera.read()
        if not success:
            break
        else:
            ret, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    camera.release()


@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# Register page with face capture, verify face, enroll fingerprint options
@app.route('/register')
def register():
    return render_template('index.html')  # Adjust if your registration options page is named differently

# Face capture route with password reading and saving
@app.route('/capture_face', methods=['GET', 'POST'])
def capture_face():
    if request.method == 'POST':
        user_id = request.form.get('user_id', '').strip()
        password = request.form.get('password', '').strip()

        if not user_id or not password:
            flash("User ID and Password are required to register", "danger")
            return redirect(url_for('capture_face'))

        # Save user credentials including password
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO voters(user_id, password) VALUES (?, ?)', (user_id, password))
            conn.commit()
        except sqlite3.IntegrityError:
            flash("User ID already exists. Please choose another.", "danger")
            conn.close()
            return redirect(url_for('capture_face'))
        conn.close()

        save_path = os.path.join('assets', 'face_data', user_id)
        os.makedirs(save_path, exist_ok=True)

        count = 0
        while count < 20:
            success, frame = camera.read()
            if not success:
                flash("Failed to access camera for face capture.", "danger")
                return redirect(url_for('capture_face'))

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)

            for (x, y, w, h) in faces:
                face_img = frame[y:y+h, x:x+w]
                face_img = cv2.resize(face_img, (200, 200))
                file_path = os.path.join(save_path, f"{count+1}.jpg")
                cv2.imwrite(file_path, face_img)
                count += 1
                if count >= 20:
                    break

        flash("Face registration completed successfully!", "success")
        return redirect(url_for('login'))

    return render_template('capture_face.html')

@app.route('/verify_face', methods=['GET', 'POST'])
def verify_face():
    if 'user_id' not in session:
        flash("Please login first.", "danger")
        return redirect(url_for('login'))

    user_id = session['user_id']
    user_folder = os.path.join('assets', 'face_data', user_id)

    if request.method == 'POST':
        if not os.path.exists(user_folder):
            flash("Face data not found. Please register first.", "danger")
            return redirect(url_for('verify_face'))

        success, frame = camera.read()
        if not success:
            flash("Failed to access webcam.", "danger")
            return redirect(url_for('verify_face'))

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        current_encodings = face_recognition.face_encodings(rgb_frame)
        if not current_encodings:
            flash("No face detected. Try again.", "danger")
            return redirect(url_for('verify_face'))

        current_encoding = current_encodings[0]
        matched = False

        for img_name in os.listdir(user_folder):
            img_path = os.path.join(user_folder, img_name)
            stored_img = face_recognition.load_image_file(img_path)
            stored_encodings = face_recognition.face_encodings(stored_img)

            if stored_encodings and face_recognition.compare_faces([stored_encodings[0]], current_encoding)[0]:
                matched = True
                break

        if matched:
            session['face_verified'] = True  # Mark face verification as done

            if has_already_voted(user_id):
                return render_template('already_voted.html', user_id=user_id)
            else:
                return redirect(url_for('vote_page', user_id=user_id))
        else:
            flash("Face not matched. Try again or re-register.", "danger")
            return redirect(url_for('verify_face'))

    return render_template('verify_face.html', user_id=user_id)


@app.route('/vote/<user_id>', methods=['GET', 'POST'])
def vote_page(user_id):
    # Ensure the user is logged in and face is verified
    if 'user_id' not in session or session['user_id'] != user_id:
        flash("Please login first.", "danger")
        return redirect(url_for('login'))

    if not session.get('face_verified'):
        flash("Please complete face verification before voting.", "warning")
        return redirect(url_for('verify_face'))

    if has_already_voted(user_id):
        return render_template('already_voted.html', user_id=user_id)

    # Load candidates
    conn = get_db_connection()
    candidates = conn.execute('SELECT * FROM candidates').fetchall()
    conn.close()

    if request.method == 'POST':
        selected_candidate = request.form.get('candidate')
        if not selected_candidate:
            return render_template('vote.html', user_id=user_id, candidates=candidates, error="Please select a candidate.")

        try:
            conn = sqlite3.connect(DATABASE)
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO votes_log (user_id, candidate_id) VALUES (?, ?)',
                (user_id, selected_candidate)
            )
            conn.commit()
        except Exception as e:
            return f"Database error: {e}", 500
        finally:
            conn.close()

        return render_template('vote_success.html', user_id=user_id, candidate=selected_candidate)

    return render_template('vote.html', user_id=user_id, candidates=candidates)


def has_already_voted(user_id):
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM votes_log WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        if result and result[0] > 0:
            return True
    except:
        return False
    finally:
        conn.close()
    return False

# Function to run Tkinter GUI in a separate thread (to avoid blocking Flask)
def run_tkinter_gui(window_function):
    threading.Thread(target=window_function).start()

# Tkinter window for fingerprint enrollment (placeholder)
def fingerprint_enroll_gui():
    root = tk.Tk()
    root.title("Fingerprint Enrollment")
    root.geometry("300x150")

    label = tk.Label(root, text="Place your finger on the scanner to enroll.", pady=20)
    label.pack()

    def on_enroll():
        messagebox.showinfo("Enrollment", "Fingerprint enrolled successfully (placeholder).")
        root.destroy()

    enroll_btn = tk.Button(root, text="Enroll Fingerprint", command=on_enroll)
    enroll_btn.pack(pady=10)

    root.mainloop()

# Tkinter window for fingerprint verification (placeholder)
def fingerprint_verify_gui():
    root = tk.Tk()
    root.title("Fingerprint Verification")
    root.geometry("300x150")

    label = tk.Label(root, text="Place your finger on the scanner to verify.", pady=20)
    label.pack()

    def on_verify():
        messagebox.showinfo("Verification", "Fingerprint verified successfully (placeholder).")
        root.destroy()

    verify_btn = tk.Button(root, text="Verify Fingerprint", command=on_verify)
    verify_btn.pack(pady=10)

    root.mainloop()

# Fingerprint enrollment route launches Tkinter window
@app.route('/enroll_fingerprint')
def enroll_fingerprint():
    run_tkinter_gui(fingerprint_enroll_gui)
    # flash('Fingerprint enrollment window launched (desktop GUI).', 'info')  # Remove or comment out this line
    return render_template('enroll_fingerprint.html')

@app.route('/verify_fingerprint')
def verify_fingerprint():
    run_tkinter_gui(fingerprint_verify_gui)
    # flash('Fingerprint verification window launched (desktop GUI).', 'info')  # Remove or comment out this line
    return render_template('verify_fingerprint.html')


# Voting Results Summary for Admin
@app.route('/results')
def results():
    if 'user_id' not in session or not session.get('is_admin'):
        flash('Access denied. Admins only.', 'danger')
        return redirect(url_for('login'))

    conn = get_db_connection()
    # Query vote counts grouped by candidate
    votes = conn.execute('SELECT candidate_id, COUNT(*) as vote_count FROM votes_log GROUP BY candidate_id').fetchall()
    # Get all candidates
    candidates = conn.execute('SELECT candidate_id, name FROM candidates').fetchall()
    conn.close()

    # Map candidate_id to name
    candidate_names = {c['candidate_id']: c['name'] for c in candidates}
    # Initialize vote counts with zero
    vote_counts = {c['name']: 0 for c in candidates}
    # Fill vote counts from DB results
    for row in votes:
        candidate_name = candidate_names.get(row['candidate_id'], 'Unknown')
        vote_counts[candidate_name] = row['vote_count']

    return render_template('results.html', vote_counts=vote_counts)

@app.route('/export_votes')
def export_votes():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    votes = conn.execute('''
        SELECT v.user_id, v.vote_time
        FROM votes_log v
        ORDER BY v.vote_time DESC
    ''').fetchall()
    conn.close()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['User ID', 'Candidate', 'Vote Time'])  # Header

    for vote in votes:
        writer.writerow([vote['user_id'], '###', vote['vote_time']])

    output.seek(0)

    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype='text/csv',
        as_attachment=True,
        download_name='voting_results.csv'
    )


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
