# RFID Attendance System

A complete RFID-based attendance tracking system using ESP32, RC522 RFID reader, buzzer, and a beautiful Flask web interface.

## 🔧 Hardware Components

- **ESP32 DevKit V1**: Main microcontroller
- **RC522 RFID Reader Module**: Reads MIFARE Classic cards
- **Buzzer**: Audio feedback for successful scans
- **RFID Cards**: MIFARE Classic 1K cards (13.56MHz)
- **Jumper Wires**: For connections
- **Breadboard/PCB**: For circuit assembly

## 🔌 Wiring Diagram

### RC522 to ESP32 Connections:
| RC522 Pin | ESP32 Pin | Function |
|-----------|-----------|----------|
| SDA       | GPIO 5    | SPI SS   |
| SCK       | GPIO 18   | SPI SCK  |
| MOSI      | GPIO 23   | SPI MOSI |
| MISO      | GPIO 19   | SPI MISO |
| RST       | GPIO 22   | Reset    |
| VCC       | 3.3V      | Power    |
| GND       | GND       | Ground   |

### Additional Components:
| Component | ESP32 Pin |
|-----------|-----------|
| Buzzer    | GPIO 21   |
| Status LED (optional) | GPIO 2, 4, 5 |

## 💳 RFID Card Management

The system uses UID-based identification. Each RFID card has a unique identifier (UID) that's mapped to a student in the Flask server.

### Current Card Assignments:
- **Card UID AC49F905** → Student 1
- **Card UID 62A3AE5C** → Student 2
- **PLACEHOLDER3-12** → Students 3-12 (awaiting real UIDs)

### How It Works:
1. **Scan Card**: ESP32 reads the card's unique UID
2. **Send UID**: ESP32 sends UID to Flask server via HTTP POST
3. **Lookup Student**: Server matches UID to student name
4. **Mark Attendance**: If UID is registered, attendance is recorded
5. **Audio Feedback**: Buzzer confirms successful scan

## 🎯 Features

- **Instant Recognition**: No programming cards needed - uses built-in UID
- **Beautiful Web Interface**: Modern, responsive dashboard with live updates
- **Student Management**: Editable student names via web interface
- **Attendance History**: Comprehensive tracking and reports
- **Clear History**: Admin option to clear all attendance records
- **Auto-refresh Dashboard**: Real-time updates
- **REST API**: Easy integration with other systems
- **WiFi Connectivity**: ESP32 connects to your network
- **Audio Feedback**: Buzzer confirms successful scans
- **Serial Debugging**: Comprehensive logging and debug commands

## 🚀 Quick Start

### 1. Hardware Setup
1. Connect RC522 to ESP32 as per wiring diagram
2. Connect buzzer to GPIO 21
3. Power the ESP32 via USB

### 2. Arduino Code Setup
1. Install required libraries:
   - `MFRC522` by GithubCommunity
   - `ArduinoJson` by Benoit Blanchon
2. Update WiFi credentials in `rfid_attendance_esp32.ino`
3. Update Flask server IP address
4. Upload code to ESP32

### 3. Flask Server Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python app.py
```

### 4. Access Web Interface
- Open browser to `http://localhost:5000`
- View dashboard and manage students
- Test RFID card scanning

## 🔧 Configuration

### Adding New RFID Cards
1. **Scan Card**: Use ESP32 to read card UID (check serial monitor)
2. **Edit Student**: In web interface, click "Edit" next to placeholder
3. **Update Name**: Change from "Student X" to actual name
4. **Update Code**: Replace placeholder UID in `app.py` with real UID:
   ```python
   RFID_STUDENTS = {
       "AC49F905": {"name": "John Doe", "roll_number": 1},
       "YOUR_CARD_UID": {"name": "Jane Smith", "roll_number": 3},
       # ... more cards
   }
   ```
5. **Restart Server**: Apply changes

### WiFi Configuration
Update these lines in `rfid_attendance_esp32.ino`:
```cpp
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* flask_server = "192.168.1.100";  // Your server IP
```

## 📱 Web Interface

### Dashboard (`/`)
- View all students and their attendance status
- Real-time ESP32 connection status
- Today's attendance overview
- Auto-refresh every 30 seconds

### Students Management (`/students_list`)
- View all RFID card mappings
- Edit student names
- See registered vs placeholder cards
- Clear attendance history

### Attendance History (`/attendance_history`)
- View historical attendance data
- Filter by student or date
- Export capabilities

### Individual Student History (`/student_history/<roll_number>`)
- Detailed attendance records for specific student
- Statistics and patterns

## 🛠️ Troubleshooting

### ESP32 Issues
```cpp
// Debug commands via Serial Monitor:
help        // Show all commands
wifi        // Check WiFi status
server      // Test server connection
rc522       // Check RC522 status
beep        // Test buzzer
reset       // Restart ESP32
```

### Common Problems

1. **Card Not Recognized**
   - Check if card UID is in `RFID_STUDENTS` mapping
   - Ensure card is MIFARE Classic compatible
   - Verify RC522 wiring connections

2. **WiFi Connection Issues**
   - Verify SSID and password
   - Check network coverage
   - Restart ESP32

3. **Server Communication Problems**
   - Verify Flask server is running
   - Check IP address configuration
   - Ensure firewall allows port 5000

4. **RC522 Not Working**
   - Check SPI wiring connections
   - Verify 3.3V power supply
   - Test with different cards

## 🔧 Advanced Features

### Serial Debug Commands
The ESP32 supports various debug commands:
- `wifi` - Show WiFi status and IP
- `test` - Test server connectivity  
- `server` - Show server config and ping
- `rc522` - Check RC522 communication
- `beep` - Test buzzer functionality
- `reset` - Restart ESP32
- `help` - Show all available commands

### API Endpoints
- `POST /mark_attendance` - Mark attendance via RFID UID
- `GET /api/students` - Get student list
- `GET /api/rfid_students` - Get RFID UID mappings
- `GET /api/esp_status` - Check ESP32 connection status
- `GET /api/attendance_stats` - Get attendance statistics

### File Structure
```
nfc_attendance/
├── app.py                          # Flask server
├── rfid_attendance_esp32.ino       # ESP32 RFID code
├── requirements.txt                # Python dependencies
├── attendance.json                 # Attendance data storage
├── templates/
│   ├── index.html                 # Main dashboard
│   ├── students_list.html         # Student management
│   ├── edit_student.html          # Edit student form
│   ├── clear_history.html         # Clear history confirmation
│   └── ...                       # Other templates
└── README.md                      # This file
```

## 🔒 Security Notes

- Change default secret key in Flask app
- Consider using HTTPS in production
- Implement proper authentication if needed
- Regular backups of attendance data

## 📝 License

This project is open source. Feel free to modify and distribute.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review serial monitor output
3. Verify hardware connections
4. Test individual components

---

**Happy Attendance Tracking! 📋✅**