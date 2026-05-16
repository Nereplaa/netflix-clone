from datetime import date
from flask import Flask, session
from controllers.auth import auth_bp
from controllers.user import user_bp
from controllers.admin import admin_bp
from config import SECRET_KEY

app = Flask(__name__)
app.secret_key = SECRET_KEY


@app.context_processor
def inject_globals():
    return {
        'current_user_id':   session.get('user_id'),
        'current_user_name': session.get('user_name', ''),
        'is_admin':          session.get('is_admin', False),
        'is_logged_in':      'user_id' in session,
        'now':               date.today().isoformat(),
        'enumerate':         enumerate,
    }


app.register_blueprint(auth_bp)
app.register_blueprint(user_bp)
app.register_blueprint(admin_bp, url_prefix='/admin')


if __name__ == '__main__':
    print("Netflix Clone — http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
