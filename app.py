from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from datetime import datetime, timedelta
import json
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change this to a random secret key

# ============================================================================
# CONFIGURATION SECTION - EDIT YOUR RFID CARDS AND STUDENT NAMES HERE
# ============================================================================

# RFID UID to Student mapping - ADD YOUR CARD UIDs HERE
# To add a new card: Scan it with ESP32, get UID from serial monitor, replace PLACEHOLDER
RFID_STUDENTS = {
    # Active RFID Cards (Replace with your actual card UIDs)
    "AC49F905": {"name": "Student 1", "roll_number": 1},
    "62A3AE5C": {"name": "Student 2", "roll_number": 2},
    
    # Placeholder entries - Replace these with actual card UIDs when you get them
    "PLACEHOLDER3": {"name": "Student 3", "roll_number": 3},
    "PLACEHOLDER4": {"name": "Student 4", "roll_number": 4},
    "PLACEHOLDER5": {"name": "Student 5", "roll_number": 5},
    "PLACEHOLDER6": {"name": "Student 6", "roll_number": 6},
    "PLACEHOLDER7": {"name": "Student 7", "roll_number": 7},
    "PLACEHOLDER8": {"name": "Student 8", "roll_number": 8},
    "PLACEHOLDER9": {"name": "Student 9", "roll_number": 9},
    "PLACEHOLDER10": {"name": "Student 10", "roll_number": 10},
    "PLACEHOLDER11": {"name": "Student 11", "roll_number": 11},
    "PLACEHOLDER12": {"name": "Student 12", "roll_number": 12}
}

# HOW TO ADD NEW CARDS:
# 1. Scan your RFID card with the ESP32
# 2. Check the Serial Monitor for the UID (e.g., "A1B2C3D4")
# 3. Replace a PLACEHOLDER above with your actual UID
# 4. Change the student name from "Student X" to the actual name
# 5. Restart this Flask server

# HOW TO CHANGE STUDENT NAMES:
# 1. Find the entry above with the UID you want to change
# 2. Modify the "name" field 
# 3. Restart this Flask server
# OR use the web interface: /students_list -> Edit button

# ============================================================================
# END CONFIGURATION SECTION
# ============================================================================

# Generate STUDENTS dict from RFID mapping for compatibility
STUDENTS = {student_data['roll_number']: student_data for student_data in RFID_STUDENTS.values()}

# File to store attendance data
ATTENDANCE_FILE = 'attendance.json'

# ESP connection tracking
last_esp_communication = None
ESP_TIMEOUT_MINUTES = 5  # Consider ESP offline after 5 minutes of no communication

def load_attendance():
    """Load attendance data from file"""
    if os.path.exists(ATTENDANCE_FILE):
        try:
            with open(ATTENDANCE_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_attendance(attendance_data):
    """Save attendance data to file"""
    with open(ATTENDANCE_FILE, 'w') as f:
        json.dump(attendance_data, f, indent=2)

@app.route('/')
def index():
    """Main dashboard showing all students and their attendance status"""
    attendance_data = load_attendance()
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Prepare student data with today's attendance status
    students_with_status = []
    for roll_number, student_info in STUDENTS.items():
        student = student_info.copy()
        student_key = f"{student['name']}-{roll_number}"
        
        # Check if student has attended today
        if (student_key in attendance_data and 
            today in attendance_data[student_key] and 
            attendance_data[student_key][today].get('present', False)):
            
            today_data = attendance_data[student_key][today]
            student['present'] = True
            student['check_in_time'] = today_data.get('first_entry')
            student['total_movements'] = len(today_data.get('movements', []))
            
            # Determine current status (in/out)
            movements = today_data.get('movements', [])
            if movements:
                last_movement = movements[-1]
                student['current_status'] = 'Inside' if last_movement['action'] == 'walk-in' else 'Outside'
            else:
                student['current_status'] = 'Unknown'
        else:
            student['present'] = False
            student['check_in_time'] = None
            student['total_movements'] = 0
            student['current_status'] = 'Absent'
            
        students_with_status.append(student)
    
    # Get ESP status
    global last_esp_communication
    esp_online = False
    esp_last_seen = "Never"
    
    if last_esp_communication:
        time_diff = datetime.now() - last_esp_communication
        esp_online = time_diff < timedelta(minutes=ESP_TIMEOUT_MINUTES)
        if esp_online:
            esp_last_seen = "Connected"
        else:
            minutes_ago = int(time_diff.total_seconds() / 60)
            esp_last_seen = f"{minutes_ago} min ago"
    
    return render_template('index.html', 
                         students=students_with_status, 
                         date=today,
                         esp_online=esp_online,
                         esp_last_seen=esp_last_seen)

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    """API endpoint to mark attendance from ESP32 using RFID UID with walk-in/walk-out tracking"""
    global last_esp_communication
    last_esp_communication = datetime.now()
    
    try:
        data = request.get_json()
        
        if not data or 'rfid_uid' not in data:
            return jsonify({'success': False, 'message': 'Missing RFID UID'}), 400
        
        rfid_uid = data['rfid_uid'].strip().upper()
        
        # Check if RFID UID is registered
        if rfid_uid not in RFID_STUDENTS:
            return jsonify({'success': False, 'message': f'RFID UID {rfid_uid} is not registered'}), 400
        
        student_info = RFID_STUDENTS[rfid_uid]
        name = student_info['name']
        roll_number = student_info['roll_number']
        
        # Load current attendance data
        attendance_data = load_attendance()
        
        # Create unique key for student
        student_key = f"{name}-{roll_number}"
        today = datetime.now().strftime('%Y-%m-%d')
        current_time = datetime.now().strftime('%H:%M:%S')
        current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Initialize student record if doesn't exist
        if student_key not in attendance_data:
            attendance_data[student_key] = {}
        
        # Initialize today's record if doesn't exist
        if today not in attendance_data[student_key]:
            attendance_data[student_key][today] = {
                'present': False,
                'first_entry': None,
                'movements': [],
                'entry_order': None
            }
        
        today_data = attendance_data[student_key][today]
        movement_count = len(today_data['movements'])
        
        # Determine if this is walk-in or walk-out
        is_walk_in = movement_count % 2 == 0  # Even count = walk-in, Odd count = walk-out
        action = 'walk-in' if is_walk_in else 'walk-out'
        
        # Add movement record
        movement = {
            'time': current_time,
            'datetime': current_datetime,
            'action': action,
            'sequence': movement_count + 1
        }
        today_data['movements'].append(movement)
        
        # Mark attendance as present only on first tap (first walk-in)
        if movement_count == 0:
            today_data['present'] = True
            today_data['first_entry'] = current_time
            # Set entry order for the day (for chronological display)
            if 'daily_order' not in attendance_data:
                attendance_data['daily_order'] = {}
            if today not in attendance_data['daily_order']:
                attendance_data['daily_order'][today] = []
            attendance_data['daily_order'][today].append({
                'student_key': student_key,
                'name': name,
                'roll_number': roll_number,
                'time': current_time
            })
        
        save_attendance(attendance_data)
        
        # Create response message
        if movement_count == 0:
            message = f'Attendance marked! {name} walked in at {current_time} (Present for today)'
        else:
            message = f'{name} {action} at {current_time} (Movement #{movement_count + 1})'
        
        return jsonify({
            'success': True, 
            'message': message,
            'action': action,
            'movement_count': movement_count + 1,
            'present': today_data['present']
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/attendance_history')
def attendance_history():
    """Show attendance history with daily entries and movement tracking"""
    attendance_data = load_attendance()
    daily_order = attendance_data.get('daily_order', {})
    
    # Organize data by date
    history_by_date = {}
    for student_key, dates in attendance_data.items():
        if student_key == 'daily_order':  # Skip the daily_order key
            continue
            
        for date, date_data in dates.items():
            if date not in history_by_date:
                history_by_date[date] = []
                
            # Get student info
            name_roll = student_key.split('-')
            roll_number = int(name_roll[1])
            name = name_roll[0]
            
            if isinstance(date_data, dict) and 'present' in date_data:
                # New format with movements
                entry = {
                    'student_key': student_key,
                    'name': name,
                    'roll_number': roll_number,
                    'present': date_data.get('present', False),
                    'first_entry': date_data.get('first_entry'),
                    'movements': date_data.get('movements', []),
                    'total_movements': len(date_data.get('movements', []))
                }
            else:
                # Old format - convert to new format
                entry = {
                    'student_key': student_key,
                    'name': name,
                    'roll_number': roll_number,
                    'present': True,
                    'first_entry': date_data,
                    'movements': [{'time': date_data, 'action': 'walk-in', 'sequence': 1}],
                    'total_movements': 1
                }
            
            history_by_date[date].append(entry)
    
    # Sort entries within each date by original entry order
    for date in history_by_date:
        if date in daily_order:
            # Use the original order from daily_order
            ordered_entries = []
            daily_students = {item['student_key']: item for item in daily_order[date]}
            
            # Add students in order they first entered
            for student_key in [item['student_key'] for item in daily_order[date]]:
                for entry in history_by_date[date]:
                    if entry['student_key'] == student_key:
                        ordered_entries.append(entry)
                        break
            
            # Add any remaining students not in daily_order (shouldn't happen with new system)
            for entry in history_by_date[date]:
                if entry not in ordered_entries:
                    ordered_entries.append(entry)
                    
            history_by_date[date] = ordered_entries
        else:
            # Fallback: sort by first_entry time
            history_by_date[date].sort(key=lambda x: x['first_entry'] or '00:00:00')
    
    # Sort dates in descending order (newest first)
    sorted_dates = sorted(history_by_date.keys(), reverse=True)
    
    return render_template('history.html', 
                         history_by_date=history_by_date,
                         sorted_dates=sorted_dates,
                         students=STUDENTS)

@app.route('/student_movements/<date>/<student_key>')
def student_movements(date, student_key):
    """Show detailed movement history for a student on a specific date"""
    attendance_data = load_attendance()
    
    if student_key not in attendance_data or date not in attendance_data[student_key]:
        return "No data found", 404
    
    date_data = attendance_data[student_key][date]
    name_roll = student_key.split('-')
    roll_number = int(name_roll[1])
    name = name_roll[0]
    
    student_info = {
        'name': name,
        'roll_number': roll_number,
        'student_key': student_key
    }
    
    # Handle both old and new data formats
    if isinstance(date_data, dict) and 'movements' in date_data:
        movements = date_data['movements']
        present = date_data.get('present', False)
        first_entry = date_data.get('first_entry')
    else:
        # Old format - convert
        movements = [{'time': date_data, 'action': 'walk-in', 'sequence': 1}]
        present = True
        first_entry = date_data
    
    return render_template('student_movements.html',
                         student=student_info,
                         date=date,
                         movements=movements,
                         present=present,
                         first_entry=first_entry,
                         total_movements=len(movements))

@app.route('/student_history/<int:roll_number>')
def student_history(roll_number):
    """Show attendance history for a specific student"""
    if roll_number not in STUDENTS:
        return "Student not found", 404
    
    attendance_data = load_attendance()
    student_info = STUDENTS[roll_number]
    student_key = f"{student_info['name']}-{roll_number}"
    
    student_attendance = attendance_data.get(student_key, {})
    
    # Process attendance data for display
    attendance_records = {}
    total_days = 0
    total_movements = 0
    
    for date, date_data in student_attendance.items():
        if isinstance(date_data, dict) and 'present' in date_data:
            # New format with movements
            if date_data.get('present', False):
                total_days += 1
                movements = date_data.get('movements', [])
                total_movements += len(movements)
                
                attendance_records[date] = {
                    'present': True,
                    'first_entry': date_data.get('first_entry'),
                    'movements': movements,
                    'total_movements': len(movements),
                    'last_action': movements[-1]['action'] if movements else 'unknown'
                }
        else:
            # Old format - convert for display
            total_days += 1
            total_movements += 1
            attendance_records[date] = {
                'present': True,
                'first_entry': date_data,
                'movements': [{'time': date_data, 'action': 'walk-in', 'sequence': 1}],
                'total_movements': 1,
                'last_action': 'walk-in'
            }
    
    dates_present = sorted(attendance_records.keys(), reverse=True)
    
    return render_template('student_history.html', 
                         student=student_info,
                         attendance_records=attendance_records,
                         dates_present=dates_present,
                         total_days=total_days,
                         total_movements=total_movements)

@app.route('/api/attendance_stats')
def attendance_stats():
    """API endpoint for attendance statistics"""
    attendance_data = load_attendance()
    
    # Calculate overall statistics
    stats = {
        'total_records': 0,
        'students_with_attendance': 0,
        'average_daily_attendance': 0,
        'dates_with_attendance': set(),
        'student_stats': {}
    }
    
    for student_key, dates in attendance_data.items():
        if dates:  # Student has attendance records
            stats['students_with_attendance'] += 1
            stats['total_records'] += len(dates)
            stats['dates_with_attendance'].update(dates.keys())
            
            # Individual student stats
            name_roll = student_key.split('-')
            roll = int(name_roll[1])
            stats['student_stats'][roll] = {
                'name': name_roll[0],
                'days_attended': len(dates),
                'last_attendance': max(dates.keys()) if dates else None
            }
    
    stats['total_days_with_attendance'] = len(stats['dates_with_attendance'])
    stats['dates_with_attendance'] = sorted(list(stats['dates_with_attendance']), reverse=True)
    
    if stats['total_days_with_attendance'] > 0:
        stats['average_daily_attendance'] = round(stats['total_records'] / stats['total_days_with_attendance'], 1)
    
    return jsonify(stats)

@app.route('/api/students')
def api_students():
    """API endpoint to get list of students"""
    return jsonify(STUDENTS)

@app.route('/students_list')
def students_list():
    """Display current students and their RFID UIDs for reference"""
    return render_template('students_list.html', students=STUDENTS, rfid_students=RFID_STUDENTS)

@app.route('/api/esp_status')
def esp_status():
    """API endpoint to get ESP connection status"""
    global last_esp_communication
    
    if last_esp_communication is None:
        return jsonify({
            'status': 'never_connected',
            'message': 'ESP32 has never connected',
            'last_seen': None,
            'online': False
        })
    
    time_diff = datetime.now() - last_esp_communication
    is_online = time_diff < timedelta(minutes=ESP_TIMEOUT_MINUTES)
    
    return jsonify({
        'status': 'online' if is_online else 'offline',
        'message': f'Last seen {time_diff.total_seconds():.0f} seconds ago' if not is_online else 'Connected',
        'last_seen': last_esp_communication.strftime('%Y-%m-%d %H:%M:%S'),
        'online': is_online,
        'timeout_minutes': ESP_TIMEOUT_MINUTES
    })

@app.route('/edit_student/<rfid_uid>', methods=['GET', 'POST'])
def edit_student(rfid_uid):
    """Edit student name for a given RFID UID"""
    rfid_uid = rfid_uid.upper()
    
    if rfid_uid not in RFID_STUDENTS:
        flash(f'RFID UID {rfid_uid} not found', 'error')
        return redirect(url_for('students_list'))
    
    if request.method == 'POST':
        new_name = request.form.get('name', '').strip()
        if new_name:
            # Update the name in RFID_STUDENTS
            old_name = RFID_STUDENTS[rfid_uid]['name']
            roll_number = RFID_STUDENTS[rfid_uid]['roll_number']
            
            RFID_STUDENTS[rfid_uid]['name'] = new_name
            STUDENTS[roll_number]['name'] = new_name
            
            # Update attendance records to reflect name change
            attendance_data = load_attendance()
            old_key = f"{old_name}-{roll_number}"
            new_key = f"{new_name}-{roll_number}"
            
            if old_key in attendance_data and old_key != new_key:
                attendance_data[new_key] = attendance_data.pop(old_key)
                save_attendance(attendance_data)
            
            flash(f'Student name updated from "{old_name}" to "{new_name}"', 'success')
            return redirect(url_for('students_list'))
        else:
            flash('Please enter a valid name', 'error')
    
    return render_template('edit_student.html', 
                         rfid_uid=rfid_uid, 
                         student=RFID_STUDENTS[rfid_uid])

@app.route('/clear_history', methods=['GET', 'POST'])
def clear_history():
    """Clear all attendance history"""
    if request.method == 'POST':
        confirm = request.form.get('confirm')
        if confirm == 'yes':
            try:
                # Clear the attendance file
                if os.path.exists(ATTENDANCE_FILE):
                    os.remove(ATTENDANCE_FILE)
                flash('All attendance history has been cleared successfully!', 'success')
            except Exception as e:
                flash(f'Error clearing history: {str(e)}', 'error')
        else:
            flash('History clear cancelled', 'info')
        return redirect(url_for('index'))
    
    return render_template('clear_history.html')

@app.route('/api/rfid_students')
def api_rfid_students():
    """API endpoint to get RFID UID to student mapping"""
    return jsonify(RFID_STUDENTS)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)