from flask import Flask, redirect, url_for
from config import Config
from routes.auth import auth_bp

app = Flask(__name__)
app.config.from_object(Config)

app.register_blueprint(auth_bp)

@app.route('/')
def index():
    return redirect(url_for('auth.login'))

if __name__ == '__main__':
    app.run(debug=True)
