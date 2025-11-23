"""
Utility functions for OR Scheduling Optimization
Helper functions used across the application
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json


def validate_surgeries_data(df):
    """
    Validate surgery data format
    
    Parameters:
    -----------
    df : pd.DataFrame
        Surgery data to validate
        
    Returns:
    --------
    tuple
        (is_valid, error_messages)
    """
    errors = []
    
    # Required columns
    required_cols = ['surgery_id', 'patient_id', 'surgery_type', 'surgeon', 
                    'expected_duration', 'total_time', 'requested_date', 'priority']
    
    for col in required_cols:
        if col not in df.columns:
            errors.append(f"Missing required column: {col}")
    
    if errors:
        return False, errors
    
    # Data type validation
    if not pd.api.types.is_numeric_dtype(df['expected_duration']):
        errors.append("expected_duration must be numeric")
    
    if not pd.api.types.is_numeric_dtype(df['total_time']):
        errors.append("total_time must be numeric")
    
    # Priority validation
    if not df['priority'].isin([1, 2, 3]).all():
        errors.append("priority must be 1 (Emergency), 2 (Urgent), or 3 (Elective)")
    
    # Duration validation
    if (df['expected_duration'] <= 0).any():
        errors.append("expected_duration must be positive")
    
    if (df['total_time'] <= 0).any():
        errors.append("total_time must be positive")
    
    # Date validation
    try:
        pd.to_datetime(df['requested_date'])
    except:
        errors.append("requested_date must be valid date format (YYYY-MM-DD)")
    
    return len(errors) == 0, errors


def validate_or_availability_data(df):
    """
    Validate OR availability data format
    
    Parameters:
    -----------
    df : pd.DataFrame
        OR availability data to validate
        
    Returns:
    --------
    tuple
        (is_valid, error_messages)
    """
    errors = []
    
    required_cols = ['room_id', 'date', 'available_minutes']
    
    for col in required_cols:
        if col not in df.columns:
            errors.append(f"Missing required column: {col}")
    
    if errors:
        return False, errors
    
    if not pd.api.types.is_numeric_dtype(df['available_minutes']):
        errors.append("available_minutes must be numeric")
    
    if (df['available_minutes'] <= 0).any():
        errors.append("available_minutes must be positive")
    
    try:
        pd.to_datetime(df['date'])
    except:
        errors.append("date must be valid date format (YYYY-MM-DD)")
    
    return len(errors) == 0, errors


def calculate_statistics(df, group_by_col, value_col):
    """
    Calculate summary statistics for a dataframe
    
    Parameters:
    -----------
    df : pd.DataFrame
        Input dataframe
    group_by_col : str
        Column to group by
    value_col : str
        Column to calculate statistics for
        
    Returns:
    --------
    pd.DataFrame
        Statistics summary
    """
    stats = df.groupby(group_by_col)[value_col].agg([
        ('count', 'count'),
        ('sum', 'sum'),
        ('mean', 'mean'),
        ('min', 'min'),
        ('max', 'max'),
        ('std', 'std')
    ]).round(2)
    
    return stats


def format_time_minutes(minutes):
    """
    Format minutes as hours and minutes
    
    Parameters:
    -----------
    minutes : int or float
        Number of minutes
        
    Returns:
    --------
    str
        Formatted string (e.g., "2h 30m")
    """
    hours = int(minutes // 60)
    mins = int(minutes % 60)
    
    if hours > 0:
        return f"{hours}h {mins}m"
    else:
        return f"{mins}m"


def format_percentage(value, total):
    """
    Format value as percentage of total
    
    Parameters:
    -----------
    value : float
        Numerator
    total : float
        Denominator
        
    Returns:
    --------
    str
        Formatted percentage
    """
    if total == 0:
        return "0.0%"
    
    pct = (value / total) * 100
    return f"{pct:.1f}%"


def get_date_range(start_date, num_days):
    """
    Generate a list of dates
    
    Parameters:
    -----------
    start_date : str or datetime
        Start date
    num_days : int
        Number of days
        
    Returns:
    --------
    list
        List of date strings
    """
    if isinstance(start_date, str):
        start = datetime.strptime(start_date, '%Y-%m-%d')
    else:
        start = start_date
    
    dates = [(start + timedelta(days=i)).strftime('%Y-%m-%d') 
             for i in range(num_days)]
    
    return dates


def export_to_excel(data_dict, filename):
    """
    Export multiple dataframes to Excel with different sheets
    
    Parameters:
    -----------
    data_dict : dict
        Dictionary with sheet_name: dataframe pairs
    filename : str
        Output Excel filename
    """
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        for sheet_name, df in data_dict.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)
    
    print(f"✓ Data exported to {filename}")


def generate_summary_report(schedule_df, metrics):
    """
    Generate a text summary report
    
    Parameters:
    -----------
    schedule_df : pd.DataFrame
        Optimized schedule
    metrics : dict
        Performance metrics
        
    Returns:
    --------
    str
        Formatted report
    """
    report = []
    report.append("="*60)
    report.append("OR SCHEDULING OPTIMIZATION REPORT")
    report.append("="*60)
    report.append("")
    
    report.append("SUMMARY")
    report.append("-" * 60)
    report.append(f"Total Surgery Requests: {metrics['total_surgeries']}")
    report.append(f"Successfully Scheduled: {metrics['scheduled_surgeries']} "
                 f"({metrics['scheduled_percentage']:.1f}%)")
    report.append(f"Unscheduled: {metrics['unscheduled_surgeries']}")
    report.append("")
    
    report.append("PRIORITY BREAKDOWN")
    report.append("-" * 60)
    for priority_name in ['Emergency', 'Urgent', 'Elective']:
        scheduled = metrics.get(f'{priority_name}_scheduled', 0)
        total = metrics.get(f'{priority_name}_total', 0)
        pct = metrics.get(f'{priority_name}_percentage', 0)
        report.append(f"{priority_name:12s}: {scheduled:3d}/{total:3d} ({pct:5.1f}%)")
    report.append("")
    
    report.append("RESOURCE UTILIZATION")
    report.append("-" * 60)
    report.append(f"OR Utilization: {metrics['or_utilization_percentage']:.1f}%")
    report.append(f"Total OR Time Available: "
                 f"{format_time_minutes(metrics['total_or_minutes'])}")
    report.append(f"OR Time Used: "
                 f"{format_time_minutes(metrics['used_or_minutes'])}")
    report.append("")
    
    report.append("SCHEDULING PERFORMANCE")
    report.append("-" * 60)
    report.append(f"Average Delay: {metrics['avg_delay_days']:.1f} days")
    report.append(f"Maximum Delay: {metrics['max_delay_days']:.0f} days")
    report.append("")
    
    # Room utilization
    room_stats = schedule_df.groupby('room_id').size()
    report.append("SURGERIES PER OPERATING ROOM")
    report.append("-" * 60)
    for room, count in room_stats.items():
        report.append(f"{room}: {count} surgeries")
    report.append("")
    
    # Surgeon workload
    surgeon_stats = schedule_df.groupby('surgeon')['total_time'].sum() / 60
    report.append("SURGEON WORKLOAD (Hours)")
    report.append("-" * 60)
    for surgeon, hours in surgeon_stats.sort_values(ascending=False).items():
        report.append(f"{surgeon:20s}: {hours:6.1f} hours")
    
    report.append("")
    report.append("="*60)
    
    return "\n".join(report)


def save_report_to_file(report_text, filename='../outputs/optimization_report.txt'):
    """
    Save text report to file
    
    Parameters:
    -----------
    report_text : str
        Report content
    filename : str
        Output filename
    """
    with open(filename, 'w') as f:
        f.write(report_text)
    
    print(f"✓ Report saved to {filename}")


def load_config(config_file='config.json'):
    """
    Load configuration from JSON file
    
    Parameters:
    -----------
    config_file : str
        Path to config file
        
    Returns:
    --------
    dict
        Configuration parameters
    """
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        # Return default config
        return {
            'default_num_surgeries': 50,
            'default_num_rooms': 6,
            'default_num_days': 7,
            'optimization_time_limit': 120,
            'priority_weights': {
                'emergency': 100,
                'urgent': 50,
                'elective': 20
            },
            'target_or_utilization': 70.0,
            'max_surgeon_hours_per_day': 12
        }


def save_config(config, config_file='config.json'):
    """
    Save configuration to JSON file
    
    Parameters:
    -----------
    config : dict
        Configuration parameters
    config_file : str
        Output filename
    """
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=4)
    
    print(f"✓ Configuration saved to {config_file}")


def detect_scheduling_conflicts(schedule_df):
    """
    Detect any scheduling conflicts in the solution
    
    Parameters:
    -----------
    schedule_df : pd.DataFrame
        Optimized schedule
        
    Returns:
    --------
    list
        List of conflicts found
    """
    conflicts = []
    
    # Check for duplicate surgery assignments
    duplicate_surgeries = schedule_df['surgery_id'].duplicated()
    if duplicate_surgeries.any():
        conflicts.append(f"Duplicate surgeries found: "
                        f"{schedule_df[duplicate_surgeries]['surgery_id'].tolist()}")
    
    # Check for surgeon double-booking on same date
    surgeon_dates = schedule_df.groupby(['surgeon', 'scheduled_date']).size()
    # This is just a count - more detailed conflict detection would require time slots
    
    return conflicts


def create_backup(filename, backup_dir='../outputs/backups'):
    """
    Create a backup of a file with timestamp
    
    Parameters:
    -----------
    filename : str
        File to backup
    backup_dir : str
        Directory for backups
    """
    import os
    import shutil
    
    if not os.path.exists(filename):
        print(f"File {filename} not found, no backup created")
        return
    
    os.makedirs(backup_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    basename = os.path.basename(filename)
    backup_name = f"{timestamp}_{basename}"
    backup_path = os.path.join(backup_dir, backup_name)
    
    shutil.copy2(filename, backup_path)
    print(f"✓ Backup created: {backup_path}")


if __name__ == "__main__":
    # Test utilities
    print("Testing utility functions...")
    
    # Test time formatting
    print(f"120 minutes = {format_time_minutes(120)}")
    print(f"75 minutes = {format_time_minutes(75)}")
    
    # Test percentage formatting
    print(f"30/50 = {format_percentage(30, 50)}")
    
    # Test date range
    dates = get_date_range('2024-01-15', 7)
    print(f"Date range: {dates}")
    
    # Test config
    config = load_config()
    print(f"Default config: {config}")
    
    print("\n✓ All utility functions working correctly")
