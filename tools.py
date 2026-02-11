from datetime import datetime

def get_current_datetime():
    # Native Python tool for time awareness
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")