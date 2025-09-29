import csv
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, flash

app = Flask(__name__)
app.secret_key = 'daimler_fleet_secret_key'

# CSV Files
VEHICLES_CSV = 'vehicles.csv'
MAINTENANCE_CSV = 'maintenance.csv'

def load_vehicles():
    vehicles = []
    try:
        with open(VEHICLES_CSV, mode='r') as file:
            reader = csv.DictReader(file)
            for row in reader:
                # Handle both old and new CSV formats
                if 'capacity' in row:
                    row['capacity'] = int(row['capacity'])
                if 'mileage' in row:
                    row['mileage'] = float(row['mileage'])
                if 'year' in row:
                    row['year'] = int(row['year']) if row['year'] else 2023
                vehicles.append(row)
    except FileNotFoundError:
        pass
    return vehicles

def save_vehicles(vehicles):
    if not vehicles:
        return

    # Determine fieldnames based on first vehicle
    sample_vehicle = vehicles[0]
    if 'model' in sample_vehicle:
        # New format with realistic data
        fieldnames = ['vid', 'model', 'vtype', 'year', 'capacity', 'mileage', 
                     'engine_type', 'fuel_type', 'license_plate', 'status']
    else:
        # Old format
        fieldnames = ['vid', 'vtype', 'capacity', 'mileage']

    with open(VEHICLES_CSV, mode='w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(vehicles)

def load_maintenance():
    maintenance_records = []
    try:
        with open(MAINTENANCE_CSV, mode='r') as file:
            reader = csv.DictReader(file)
            for row in reader:
                row['cost'] = float(row['cost'])
                maintenance_records.append(row)
    except FileNotFoundError:
        # Create the file with headers if it doesn't exist
        with open(MAINTENANCE_CSV, mode='w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=['mid', 'vid', 'date', 'type', 'description', 'cost', 'mechanic'])
            writer.writeheader()
    return maintenance_records

def save_maintenance(maintenance_records):
    with open(MAINTENANCE_CSV, mode='w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['mid', 'vid', 'date', 'type', 'description', 'cost', 'mechanic'])
        writer.writeheader()
        writer.writerows(maintenance_records)

@app.route('/')
def index():
    vehicles = load_vehicles()
    return render_template('index.html', vehicles=vehicles)

@app.route('/add', methods=['POST'])
def add_vehicle():
    vehicles = load_vehicles()

    # Generate new vehicle ID
    existing_ids = [v['vid'] for v in vehicles]
    next_num = len(vehicles) + 1
    vid = f"V{next_num:03d}"

    # Check if we have existing vehicles to determine format
    if vehicles and 'model' in vehicles[0]:
        # New format with realistic data
        model = request.form['model']
        vtype = request.form['vtype']
        year = int(request.form['year'])
        capacity = int(request.form['capacity'])
        mileage = float(request.form['mileage'])
        engine_type = request.form['engine_type']
        fuel_type = request.form['fuel_type']
        license_plate = request.form['license_plate']
        status = request.form.get('status', 'Active')

        vehicles.append({
            'vid': vid,
            'model': model,
            'vtype': vtype,
            'year': year,
            'capacity': capacity,
            'mileage': mileage,
            'engine_type': engine_type,
            'fuel_type': fuel_type,
            'license_plate': license_plate,
            'status': status
        })
    else:
        # Old format (backwards compatibility)
        vtype = request.form['vtype']
        capacity = int(request.form['capacity'])
        mileage = float(request.form['mileage'])

        vehicles.append({
            'vid': vid,
            'vtype': vtype,
            'capacity': capacity,
            'mileage': mileage
        })

    save_vehicles(vehicles)
    flash(f'Vehicle {vid} added successfully!', 'success')
    return redirect('/view')

@app.route('/view')
def view_fleet():
    vehicles = load_vehicles()
    return render_template('view.html', vehicles=vehicles)

@app.route('/summary')
def fleet_summary():
    vehicles = load_vehicles()
    maintenance_records = load_maintenance()

    trucks = sum(1 for v in vehicles if v['vtype'].lower() == 'truck')
    buses = sum(1 for v in vehicles if v['vtype'].lower() == 'bus')
    total_capacity = sum(int(v['capacity']) for v in vehicles if 'capacity' in v)
    total_maintenance_cost = sum(m['cost'] for m in maintenance_records)

    # Calculate average year if available
    years = [int(v['year']) for v in vehicles if 'year' in v and v['year']]
    avg_year = sum(years) / len(years) if years else 2023

    return render_template('summary.html', 
                         trucks=trucks, 
                         buses=buses, 
                         total_capacity=total_capacity,
                         total_maintenance_cost=total_maintenance_cost,
                         avg_year=round(avg_year, 1))

@app.route('/dashboard')
def dashboard():
    vehicles = load_vehicles()
    maintenance_records = load_maintenance()

    # Vehicle stats for charts
    trucks = sum(1 for v in vehicles if v['vtype'].lower() == 'truck')
    buses = sum(1 for v in vehicles if v['vtype'].lower() == 'bus')
    vehicle_ids = [str(v['vid']) for v in vehicles]
    mileage_values = [float(v['mileage']) for v in vehicles if 'mileage' in v]

    # Vehicle models for new chart
    vehicle_models = []
    if vehicles and 'model' in vehicles[0]:
        vehicle_models = [v['model'].split(' ')[0] + ' ' + v['model'].split(' ')[1] if len(v['model'].split(' ')) > 1 
                         else v['model'] for v in vehicles]

    # Maintenance stats
    maintenance_by_type = {}
    for record in maintenance_records:
        mtype = record['type']
        maintenance_by_type[mtype] = maintenance_by_type.get(mtype, 0) + 1

    maintenance_costs = []
    maintenance_months = []
    monthly_costs = {}
    for record in maintenance_records:
        try:
            date_obj = datetime.strptime(record['date'], '%Y-%m-%d')
            month = date_obj.strftime('%Y-%m')
            monthly_costs[month] = monthly_costs.get(month, 0) + record['cost']
        except:
            pass

    # Sort by date and prepare for chart
    sorted_months = sorted(monthly_costs.items())
    maintenance_months = [item[0] for item in sorted_months]
    maintenance_costs = [item[1] for item in sorted_months]

    return render_template('dashboard.html',
                         trucks=trucks,
                         buses=buses,
                         vehicle_ids=vehicle_ids,
                         mileage_values=mileage_values,
                         vehicle_models=vehicle_models,
                         maintenance_by_type=maintenance_by_type,
                         maintenance_months=maintenance_months,
                         maintenance_costs=maintenance_costs)

@app.route('/maintenance')
def view_maintenance():
    maintenance_records = load_maintenance()
    vehicles = load_vehicles()
    vehicle_dict = {v['vid']: v for v in vehicles}

    # Add vehicle info to maintenance records
    for record in maintenance_records:
        if record['vid'] in vehicle_dict:
            vehicle = vehicle_dict[record['vid']]
            record['vehicle_type'] = vehicle['vtype']
            if 'model' in vehicle:
                record['vehicle_model'] = vehicle['model']
            else:
                record['vehicle_model'] = vehicle['vtype']
        else:
            record['vehicle_type'] = 'Unknown'
            record['vehicle_model'] = 'Unknown'

    return render_template('maintenance.html', 
                         maintenance_records=maintenance_records,
                         vehicles=vehicles)

@app.route('/maintenance/add')
def add_maintenance_form():
    vehicles = load_vehicles()
    return render_template('add_maintenance.html', vehicles=vehicles)

@app.route('/maintenance/add', methods=['POST'])
def add_maintenance():
    maintenance_records = load_maintenance()

    # Generate maintenance ID
    mid = str(len(maintenance_records) + 1).zfill(3)

    vid = request.form['vid']
    date = request.form['date']
    mtype = request.form['type']
    description = request.form['description']
    cost = float(request.form['cost'])
    mechanic = request.form['mechanic']

    maintenance_records.append({
        'mid': mid,
        'vid': vid,
        'date': date,
        'type': mtype,
        'description': description,
        'cost': cost,
        'mechanic': mechanic
    })

    save_maintenance(maintenance_records)
    flash(f'Maintenance record {mid} added successfully!', 'success')
    return redirect('/maintenance')

@app.route('/maintenance/delete/<mid>', methods=['POST'])
def delete_maintenance(mid):
    maintenance_records = load_maintenance()
    maintenance_records = [m for m in maintenance_records if m['mid'] != mid]
    save_maintenance(maintenance_records)
    flash(f'Maintenance record {mid} deleted successfully!', 'success')
    return redirect('/maintenance')

@app.route('/delete/<vid>', methods=['POST'])
def delete_vehicle(vid):
    vehicles = load_vehicles()
    vehicles = [v for v in vehicles if v['vid'] != vid]
    save_vehicles(vehicles)
    flash(f'Vehicle {vid} deleted successfully!', 'success')
    return redirect('/view')

if __name__ == '__main__':
    app.run(debug=True)
