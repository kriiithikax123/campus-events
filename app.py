from datetime import datetime
from flask import Flask, jsonify, request, session, render_template
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///campus_events.db'
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'

db = SQLAlchemy(app)

# ---------- Models ----------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    events = db.relationship('Event', backref='creator', lazy=True)
    rsvps = db.relationship('RSVP', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default='')
    location = db.Column(db.String(120), default='')
    event_date = db.Column(db.String(20), nullable=False)   # YYYY-MM-DD
    event_time = db.Column(db.String(10), nullable=False)   # HH:MM
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    rsvps = db.relationship('RSVP', backref='event', lazy=True, cascade='all, delete-orphan')

    def to_dict(self, current_user_id=None):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'location': self.location,
            'date': self.event_date,
            'time': self.event_time,
            'creator': self.creator.username,
            'created_by': self.created_by,
            'rsvp_count': len(self.rsvps),
            'is_rsvped': any(r.user_id == current_user_id for r in self.rsvps) if current_user_id else False,
        }


class RSVP(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    __table_args__ = (db.UniqueConstraint('event_id', 'user_id', name='unique_rsvp'),)


# ---------- Auth helpers ----------

def current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return User.query.get(user_id)


def login_required(fn):
    from functools import wraps
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return jsonify({'error': 'Login required'}), 401
        return fn(*args, **kwargs)
    return wrapper


# ---------- Page route ----------

@app.route('/')
def index():
    return render_template('index.html')


# ---------- Auth API ----------

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''

    if len(username) < 3:
        return jsonify({'error': 'Username must be at least 3 characters'}), 400
    if len(password) < 4:
        return jsonify({'error': 'Password must be at least 4 characters'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Username already taken'}), 409

    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    session['user_id'] = user.id
    return jsonify({'id': user.id, 'username': user.username}), 201


@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid username or password'}), 401

    session['user_id'] = user.id
    return jsonify({'id': user.id, 'username': user.username})


@app.route('/api/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({'ok': True})


@app.route('/api/me')
def me():
    user = current_user()
    if not user:
        return jsonify({'error': 'Not logged in'}), 401
    return jsonify({'id': user.id, 'username': user.username})


# ---------- Events API ----------

@app.route('/api/events', methods=['GET'])
def list_events():
    user = current_user()
    events = Event.query.order_by(Event.event_date, Event.event_time).all()
    return jsonify([e.to_dict(user.id if user else None) for e in events])


@app.route('/api/events', methods=['POST'])
@login_required
def create_event():
    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    event_date = (data.get('date') or '').strip()
    event_time = (data.get('time') or '').strip()

    if not title or not event_date or not event_time:
        return jsonify({'error': 'Title, date, and time are required'}), 400

    event = Event(
        title=title,
        description=(data.get('description') or '').strip(),
        location=(data.get('location') or '').strip(),
        event_date=event_date,
        event_time=event_time,
        created_by=current_user().id,
    )
    db.session.add(event)
    db.session.commit()
    return jsonify(event.to_dict(current_user().id)), 201


@app.route('/api/events/<int:event_id>', methods=['DELETE'])
@login_required
def delete_event(event_id):
    event = Event.query.get_or_404(event_id)
    if event.created_by != current_user().id:
        return jsonify({'error': 'Only the creator can delete this event'}), 403
    db.session.delete(event)
    db.session.commit()
    return jsonify({'ok': True})


@app.route('/api/events/<int:event_id>/rsvp', methods=['POST'])
@login_required
def toggle_rsvp(event_id):
    user = current_user()
    event = Event.query.get_or_404(event_id)
    existing = RSVP.query.filter_by(event_id=event_id, user_id=user.id).first()

    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify(event.to_dict(user.id))

    rsvp = RSVP(event_id=event_id, user_id=user.id)
    db.session.add(rsvp)
    db.session.commit()
    return jsonify(event.to_dict(user.id))


# ---------- Entry point ----------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
