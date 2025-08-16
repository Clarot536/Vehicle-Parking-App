from app import create_app, db
from app.models import User

app = create_app()
app.app_context().push()

db.create_all()

if not User.query.filter_by(username='admin').first():
    admin = User(username='admin', password='admin', role='admin')
    db.session.add(admin)
    db.session.commit()
    print("Create DB done")