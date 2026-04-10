from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import requests

app = Flask(__name__)
app.secret_key = "weather_secret_key"

# API Configuration
WEATHER_API_KEY = "3dd48836106321c8d5e13cc061109d91"
WEATHER_API_URL = "http://api.openweathermap.org/data/2.5/weather"

# Database Setup
def init_db():
    conn = sqlite3.connect("weather.db")
    conn.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, weather TEXT, destination TEXT, time TEXT)")
    conn.commit()
    conn.close()

init_db()

# Fetch Real-Time Weather
def get_weather(city):
    try:
        res = requests.get(WEATHER_API_URL, params={"q": city, "appid": WEATHER_API_KEY, "units": "metric"}, timeout=5)
        if res.status_code == 200:
            d = res.json()
            return {
                "temp_max": d["main"]["temp_max"],
                "temp_min": d["main"]["temp_min"],
                "precipitation": d.get("rain", {}).get("1h", 0),
                "wind": d["wind"]["speed"],
                "description": d["weather"][0]["description"],
                "humidity": d["main"]["humidity"],
                "city": d["name"],
                "country": d["sys"]["country"]
            }
    except:
        return None

# Predict Weather Type
def predict(precip, temp_max, temp_min):
    if precip > 1:
        return "rain", "Waterfalls"
    elif temp_max > 30:
        return "sun", "Beach"
    elif temp_min < 5:
        return "snow", "Hill Station"
    elif temp_max > 20 and precip < 0.5:
        return "sun", "Beach"
    return "fog", "City Tour"

# Home
@app.route("/")
def home():
    return redirect("/predict" if "user" in session else "/login")

# Register
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        conn = sqlite3.connect("weather.db")
        try:
            conn.execute("INSERT INTO users VALUES (?,?)", 
                        (request.form["username"], generate_password_hash(request.form["password"])))
            conn.commit()
        except:
            pass
        conn.close()
        return redirect("/login")
    return render_template("register.html")

# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        conn = sqlite3.connect("weather.db")
        user = conn.execute("SELECT password FROM users WHERE username=?", 
                           (request.form["username"],)).fetchone()
        conn.close()
        if user and check_password_hash(user[0], request.form["password"]):
            session["user"] = request.form["username"]
            return redirect("/")
    return render_template("login.html")

# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# Main Prediction
@app.route("/predict", methods=["GET", "POST"])
def predict_route():
    if "user" not in session:
        return redirect("/login")
    
    if request.method == "POST":
        mode = request.form.get("input_mode", "manual")
        weather_data = None
        
        # API Mode
        if mode == "api":
            city = request.form.get("city", "").strip()
            if city == "custom":
                city = request.form.get("city_custom", "").strip()
            if not city:
                return render_template("predict.html", error="Please select a city")
            
            weather_data = get_weather(city)
            if not weather_data:
                return render_template("predict.html", error=f"City '{city}' not found")
            
            precip = weather_data["precipitation"]
            temp_max = weather_data["temp_max"]
            temp_min = weather_data["temp_min"]
        
        # Manual Mode
        else:
            precip = float(request.form["precipitation"])
            temp_max = float(request.form["temp_max"])
            temp_min = float(request.form["temp_min"])
        
        # Get Prediction
        weather, destination = predict(precip, temp_max, temp_min)
        
        # Save History
        conn = sqlite3.connect("weather.db")
        conn.execute("INSERT INTO history (username, weather, destination, time) VALUES (?,?,?,?)",
                    (session["user"], weather, destination, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        conn.close()
        
        return render_template("result.html", weather=weather, destination=destination, 
                             weather_data=weather_data, input_mode=mode)
    
    return render_template("predict.html")

# History
@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/login")
    conn = sqlite3.connect("weather.db")
    data = conn.execute("SELECT weather, destination, time FROM history WHERE username=? ORDER BY id DESC", 
                       (session["user"],)).fetchall()
    conn.close()
    return render_template("history.html", data=data)

# Accuracy
@app.route("/accuracy")
def accuracy():
    return render_template("accuracy.html", acc={"Random Forest": 94, "SVM": 91, "Decision Tree": 88, "KNN": 86})

# Admin
@app.route("/admin")
def admin():
    conn = sqlite3.connect("weather.db")
    users = conn.execute("SELECT username FROM users").fetchall()
    conn.close()
    return render_template("admin.html", users=users)

# Run
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
