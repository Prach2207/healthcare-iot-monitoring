import matplotlib.pyplot as plt
import matplotlib.animation as animation
import sqlite3
import pandas as pd
import time
import os # Included for robustness, though mostly unused here

# --- Configuration ---
DB_NAME = 'health_data.db'
REFRESH_INTERVAL_MS = 3000 # Update the graph every 3 seconds
MAX_DATA_POINTS = 50       # Display the last 50 data points

# Setup the figure and axes for 2 subplots (Heart Rate and SpO2)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8))


def get_data():
    """Connects to the database and retrieves the last MAX_DATA_POINTS."""
    try:
        # Use isolation_level=None for reading to avoid locking issues
        conn = sqlite3.connect(DB_NAME, isolation_level=None) 
        
        # Pull the last N data points from the vitals table
        df = pd.read_sql_query(
            f"SELECT heart_rate, spo2, timestamp FROM vitals ORDER BY timestamp DESC LIMIT {MAX_DATA_POINTS}", 
            conn
        )
        conn.close()
        
        # Sort by timestamp ascending for correct plotting order
        df = df.sort_values(by='timestamp')
        return df
    
    except sqlite3.OperationalError:
        # Returns empty DataFrame if the database file is locked or doesn't exist yet
        return pd.DataFrame() 


def is_alert_active():
    """Checks the alerts table for the most recent status."""
    try:
        conn = sqlite3.connect(DB_NAME, isolation_level=None)
        cursor = conn.cursor()
        # Get the status of the most recent alert for patient PT001
        cursor.execute("""
            SELECT status FROM alerts 
            WHERE patient_id = 'PT001' 
            ORDER BY timestamp DESC 
            LIMIT 1
        """)
        result = cursor.fetchone()
        conn.close()
        
        # Return True only if the last status logged was 'ACTIVE'
        return result and result[0] == 'ACTIVE'
    except Exception:
        # If the alerts table doesn't exist yet, return False
        return False


def animate(i):
    """The function called repeatedly by FuncAnimation to update the plot."""
    df = get_data()
    
    # --- Dynamic Title Change Logic ---
    if is_alert_active():
        # Option 2 Enhancement: Change title to a dramatic red warning
        fig.suptitle('🚨🚨 CRITICAL ALERT ACTIVE! REVIEW VITALS! 🚨🚨', color='red', fontsize=16, fontweight='bold')
    else:
        # Normal title
        fig.suptitle('Real-Time Healthcare IoT Vitals Monitoring', color='black', fontsize=12)


    if df.empty:
        # Clear the plots and show a message if no data is available
        ax1.clear()
        ax2.clear()
        ax1.text(0.5, 0.5, 'Waiting for data...', transform=ax1.transAxes, ha='center')
        ax2.text(0.5, 0.5, 'Waiting for data...', transform=ax2.transAxes, ha='center')
        ax1.set_title('Heart Rate (BPM)', fontsize=10)
        ax2.set_title('Oxygen Saturation (SpO2 %)', fontsize=10)
        return

    # Convert Unix timestamps to readable time strings (H:M:S) for the X-axis
    timestamps = [time.strftime('%H:%M:%S', time.localtime(ts)) for ts in df['timestamp']]
    
    # --- Plot 1: Heart Rate ---
    ax1.clear()
    ax1.plot(timestamps, df['heart_rate'], color='red', marker='o', linestyle='-')
    ax1.set_title('Heart Rate (BPM)', fontsize=10)
    ax1.set_ylabel('BPM')
    
    # Add critical alert lines
    ax1.axhline(y=100, color='r', linestyle='--', linewidth=0.5, label='High HR Alert')
    ax1.axhline(y=50, color='r', linestyle='--', linewidth=0.5, label='Low HR Alert')
    
    # --- Plot 2: SpO2 Oxygen Level ---
    ax2.clear()
    ax2.plot(timestamps, df['spo2'], color='blue', marker='o', linestyle='-')
    ax2.set_title('Oxygen Saturation (SpO2 %)', fontsize=10)
    ax2.set_ylabel('%')
    
    # Add critical alert line (SpO2 below 93% is often critical)
    ax2.axhline(y=93, color='r', linestyle='--', linewidth=0.5, label='Low SpO2 Alert')

    # General plot formatting for readability
    for ax in [ax1, ax2]:
        ax.tick_params(axis='x', rotation=45, labelsize=8)
        # Only show a subset of the labels to keep the graph clean
        n = len(timestamps)
        step = max(1, n // 10) # Show about 10 ticks total
        ax.set_xticks(timestamps[::step])
        ax.grid(True, linestyle=':', alpha=0.6)

    # Adjust layout
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])


# Start the animation loop (calls 'animate' every 3000ms)
ani = animation.FuncAnimation(fig, animate, interval=REFRESH_INTERVAL_MS)

# Show the plot window
plt.show()
