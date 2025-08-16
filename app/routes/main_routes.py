
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User, ParkingLot, ParkingSpot, Reservation
from app import db
import random
from datetime import datetime

app = Blueprint('app', __name__)

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.password == request.form['password']:
            login_user(user)
            return redirect(url_for('app.dashboard'))
        else:
            flash('Invalid credentials')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        new_user = User(
            username=request.form['username'],
            password=request.form['password'],
            role=request.form['role']
        )
        db.session.add(new_user)
        db.session.commit()
        flash('User registered. Please log in.')
        return redirect(url_for('app.login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('app.login'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        lots = ParkingLot.query.all()
        users = User.query.all()
        return render_template('admin_dashboard.html', user=current_user, lots=lots, users=users)
    else:
        lots = ParkingLot.query.all()
        user_reservations = Reservation.query.filter_by(user_id=current_user.id).all()
        return render_template('user_dashboard.html', user=current_user, lots=lots, reservations=user_reservations)


@app.route('/admin/add_lot', methods=['GET', 'POST'])
@login_required
def add_lot():
    if current_user.role != 'admin':
        return "Access Denied", 403

    if request.method == 'POST':
        name = request.form['name']
        location = request.form['location']
        try:
            num_spots = int(request.form['number_of_spots'])
            if num_spots < 1:
                flash("Number of spots must be at least 1.")
                return redirect(url_for('app.add_lot'))
        except ValueError:
            flash("Invalid number of spots.")
            return redirect(url_for('app.add_lot'))

        new_lot = ParkingLot(name=name, location=location)
        db.session.add(new_lot)
        db.session.commit()
        for i in range(1, num_spots + 1):
            spot = ParkingSpot(
                spot_number=str(i),
                lot_id=new_lot.id,
                is_occupied=False
            )
            db.session.add(spot)

        db.session.commit()
        flash(f"Parking Lot '{name}' added with {num_spots} spot(s).")
        return redirect(url_for('app.dashboard'))

    return render_template('add_lot.html')

@app.route('/reserve_random/<int:lot_id>', methods=['POST'])
@login_required
def reserve_random(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)
    free_spots = [spot for spot in lot.spots if not spot.is_occupied]

    if not free_spots:
        flash("No available spots in this lot.")
        return redirect(url_for('app.dashboard'))

    spot = random.choice(free_spots)
    spot.is_occupied = True

    reservation = Reservation(
        user_id=current_user.id,
        spot_id=spot.id,
        spot_number=spot.spot_number,
        entry_time=datetime.utcnow()
    )

    db.session.add(reservation)
    db.session.commit()
    flash(f"Spot {spot.spot_number} reserved successfully in {lot.name}.")
    return redirect(url_for('app.dashboard'))

@app.route('/cancel_reservation/<int:reservation_id>', methods=['POST'])
@login_required
def cancel_reservation(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    if reservation.user_id != current_user.id and current_user.role != 'admin':
        flash("You are not authorized to cancel this reservation.", "danger")
        return redirect(url_for('app.dashboard'))

    reservation.spot.is_occupied = False
    db.session.delete(reservation)
    db.session.commit()
    flash("Reservation cancelled successfully.", "success")

    if current_user.role == 'admin':
        return redirect(url_for('app.view_all_reservations'))
    else:
        return redirect(url_for('app.dashboard'))

@app.route('/admin/reservations')
@login_required
def view_all_reservations():
    if current_user.role != 'admin':
        return "Access Denied", 403

    reservations = Reservation.query.all()
    return render_template('admin_reservations.html', reservations=reservations, user=current_user)
