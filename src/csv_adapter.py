"""
CSV Schema Adapter
Converts user's custom CSV schema to the expected optimizer schema
"""

import pandas as pd
from datetime import datetime, timedelta


def adapt_surgeries_csv(df):
    """
    Adapt surgeries CSV from user schema to optimizer schema
    
    User schema:
        case_id, priority, procedure_code, specialty, surgeon_id, 
        estimated_duration_min, preferred_date, window_start, window_end, 
        room_required, notes
    
    Expected schema:
        surgery_id, patient_id, surgery_type, surgeon, expected_duration,
        total_time, priority, requested_date
    """
    
    adapted = pd.DataFrame()
    
    # Map columns
    adapted['surgery_id'] = df['case_id']
    adapted['patient_id'] = df['case_id']  # Use case_id as patient_id
    adapted['surgery_type'] = df['specialty']
    adapted['surgeon'] = df['surgeon_id']
    adapted['expected_duration'] = df['estimated_duration_min']
    
    # Calculate total_time (add 20-30% for setup/cleanup)
    adapted['total_time'] = (df['estimated_duration_min'] * 1.25).astype(int)
    
    adapted['priority'] = df['priority']
    adapted['requested_date'] = df['preferred_date']
    
    return adapted


def adapt_or_availability_csv(df):
    """
    Adapt OR availability CSV from user schema to optimizer schema
    
    User schema:
        room_id, date, shift_start, shift_end
    
    Expected schema:
        room_id, date, start_time, end_time, available_minutes
    """
    
    adapted = pd.DataFrame()
    
    adapted['room_id'] = df['room_id']
    adapted['date'] = df['date']
    adapted['start_time'] = df['shift_start']
    adapted['end_time'] = df['shift_end']
    
    # Calculate available minutes
    def calc_minutes(row):
        try:
            start = datetime.strptime(row['shift_start'], '%H:%M')
            end = datetime.strptime(row['shift_end'], '%H:%M')
            delta = end - start
            return int(delta.total_seconds() / 60)
        except:
            # Default to 10 hours if parsing fails
            return 600
    
    adapted['available_minutes'] = df.apply(calc_minutes, axis=1)
    
    return adapted


def adapt_surgeon_availability_csv(df):
    """
    Adapt surgeon availability CSV from user schema to optimizer schema
    
    User schema:
        surgeon_id, specialties, availability_windows
        (Windows: "2025-11-12 07:00-17:00;2025-11-13 07:00-17:00")
    
    Expected schema:
        surgeon, date, available_hours
    """
    
    records = []
    
    for _, row in df.iterrows():
        surgeon_id = row['surgeon_id']
        windows = row['availability_windows']
        
        # Parse windows (semicolon-separated)
        window_list = windows.split(';')
        
        for window in window_list:
            window = window.strip()
            if not window:
                continue
            
            try:
                # Parse "2025-11-12 07:00-17:00"
                parts = window.split()
                if len(parts) != 2:
                    continue
                
                date = parts[0]
                time_range = parts[1]
                
                start_time, end_time = time_range.split('-')
                
                # Calculate hours
                start = datetime.strptime(start_time, '%H:%M')
                end = datetime.strptime(end_time, '%H:%M')
                delta = end - start
                hours = delta.total_seconds() / 3600
                
                records.append({
                    'surgeon': surgeon_id,
                    'date': date,
                    'available_hours': hours
                })
            except Exception as e:
                print(f"Warning: Could not parse window '{window}': {e}")
                continue
    
    return pd.DataFrame(records)


def validate_and_adapt_csvs(surgeries_df, or_availability_df, surgeon_availability_df):
    """
    Validate and adapt all CSV files
    
    Returns:
        tuple: (adapted_surgeries, adapted_or_availability, adapted_surgeon_availability, errors)
    """
    
    errors = []
    
    # Check surgeries CSV
    required_surgeries_cols = ['case_id', 'priority', 'specialty', 'surgeon_id', 
                               'estimated_duration_min', 'preferred_date']
    missing_surgeries = [col for col in required_surgeries_cols if col not in surgeries_df.columns]
    if missing_surgeries:
        errors.append(f"Surgeries CSV missing columns: {missing_surgeries}")
    
    # Check OR availability CSV
    required_or_cols = ['room_id', 'date', 'shift_start', 'shift_end']
    missing_or = [col for col in required_or_cols if col not in or_availability_df.columns]
    if missing_or:
        errors.append(f"OR Availability CSV missing columns: {missing_or}")
    
    # Check surgeon availability CSV
    required_surgeon_cols = ['surgeon_id', 'availability_windows']
    missing_surgeon = [col for col in required_surgeon_cols if col not in surgeon_availability_df.columns]
    if missing_surgeon:
        errors.append(f"Surgeon Availability CSV missing columns: {missing_surgeon}")
    
    if errors:
        return None, None, None, errors
    
    # Adapt CSVs
    try:
        adapted_surgeries = adapt_surgeries_csv(surgeries_df)
        adapted_or = adapt_or_availability_csv(or_availability_df)
        adapted_surgeon = adapt_surgeon_availability_csv(surgeon_availability_df)
        
        return adapted_surgeries, adapted_or, adapted_surgeon, []
    except Exception as e:
        errors.append(f"Error adapting CSVs: {str(e)}")
        return None, None, None, errors
