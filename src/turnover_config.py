"""
Turnover Configuration
Sequence-dependent turnover times between surgery specialties
"""

import json

# Turnover times in minutes between surgery specialties
# Format: turnover[previous_specialty][next_specialty] = minutes

TURNOVER_MATRIX = {
    'Cardiac': {
        'Cardiac': 20,           # Same specialty: minimal turnover
        'Orthopedic': 40,
        'General': 35,
        'Neurosurgery': 50,      # High complexity: longer turnover
        'Plastic': 35,
        'Vascular': 30,          # Related specialty: moderate
        'Thoracic': 45,
        'ENT': 40,
        'Ophthalmology': 45,
        'Urology': 40
    },
    'Orthopedic': {
        'Cardiac': 40,
        'Orthopedic': 15,        # Same specialty: quick turnover
        'General': 25,
        'Neurosurgery': 40,
        'Plastic': 25,
        'Vascular': 35,
        'Thoracic': 40,
        'ENT': 30,
        'Ophthalmology': 35,
        'Urology': 30
    },
    'General': {
        'Cardiac': 35,
        'Orthopedic': 25,
        'General': 15,           # Same specialty
        'Neurosurgery': 40,
        'Plastic': 20,
        'Vascular': 30,
        'Thoracic': 35,
        'ENT': 25,
        'Ophthalmology': 30,
        'Urology': 25
    },
    'Neurosurgery': {
        'Cardiac': 50,
        'Orthopedic': 40,
        'General': 40,
        'Neurosurgery': 25,      # Same specialty but complex equipment
        'Plastic': 40,
        'Vascular': 45,
        'Thoracic': 50,
        'ENT': 40,
        'Ophthalmology': 45,
        'Urology': 40
    },
    'Plastic': {
        'Cardiac': 35,
        'Orthopedic': 25,
        'General': 20,
        'Neurosurgery': 40,
        'Plastic': 15,           # Same specialty
        'Vascular': 30,
        'Thoracic': 35,
        'ENT': 25,
        'Ophthalmology': 30,
        'Urology': 25
    },
    'Vascular': {
        'Cardiac': 30,           # Related specialty
        'Orthopedic': 35,
        'General': 30,
        'Neurosurgery': 45,
        'Plastic': 30,
        'Vascular': 20,          # Same specialty
        'Thoracic': 35,
        'ENT': 35,
        'Ophthalmology': 40,
        'Urology': 30
    },
    'Thoracic': {
        'Cardiac': 45,
        'Orthopedic': 40,
        'General': 35,
        'Neurosurgery': 50,
        'Plastic': 35,
        'Vascular': 35,
        'Thoracic': 25,          # Same specialty
        'ENT': 40,
        'Ophthalmology': 45,
        'Urology': 40
    },
    'ENT': {
        'Cardiac': 40,
        'Orthopedic': 30,
        'General': 25,
        'Neurosurgery': 40,
        'Plastic': 25,
        'Vascular': 35,
        'Thoracic': 40,
        'ENT': 15,               # Same specialty
        'Ophthalmology': 25,
        'Urology': 30
    },
    'Ophthalmology': {
        'Cardiac': 45,
        'Orthopedic': 35,
        'General': 30,
        'Neurosurgery': 45,
        'Plastic': 30,
        'Vascular': 40,
        'Thoracic': 45,
        'ENT': 25,
        'Ophthalmology': 15,     # Same specialty
        'Urology': 35
    },
    'Urology': {
        'Cardiac': 40,
        'Orthopedic': 30,
        'General': 25,
        'Neurosurgery': 40,
        'Plastic': 25,
        'Vascular': 30,
        'Thoracic': 40,
        'ENT': 30,
        'Ophthalmology': 35,
        'Urology': 15            # Same specialty
    }
}

# Shift end times by room type
SHIFT_END_BY_ROOM = {
    'OR1': '17:00',
    'OR2': '17:00',
    'OR3': '17:00',
    'OR4': '17:00',
    'OR5': '18:00',  # Extended hours room
    'OR6': '18:00',  # Extended hours room
    'OR7': '16:00',  # Day surgery only
    'OR8': '16:00',  # Day surgery only
}

# Cost parameters
COST_PARAMETERS = {
    'overtime_per_minute': 5.0,      # $/minute of overtime
    'idle_per_minute': 2.0,          # $/minute of idle time
    'tardiness_per_day': 100.0,      # $/day of delay
    'pacu_overcapacity_per_bed_hour': 200.0,  # $/bed-hour over capacity
}

# Shift configurations
SHIFT_CONFIGURATIONS = {
    'weekday_standard': {
        'start': '07:00',
        'end': '17:00',
        'max_overtime_minutes': 120
    },
    'weekday_extended': {
        'start': '07:00',
        'end': '18:00',
        'max_overtime_minutes': 90
    },
    'weekend_emergency': {
        'start': '08:00',
        'end': '14:00',
        'max_overtime_minutes': 60
    }
}


def get_turnover_time(prev_specialty, next_specialty):
    """
    Get turnover time between two specialties
    
    Parameters:
    -----------
    prev_specialty : str
        Previous surgery specialty
    next_specialty : str
        Next surgery specialty
        
    Returns:
    --------
    int
        Turnover time in minutes
    """
    return TURNOVER_MATRIX.get(prev_specialty, {}).get(next_specialty, 30)


def get_shift_end(room_id):
    """
    Get shift end time for a room
    
    Parameters:
    -----------
    room_id : str
        Room identifier
        
    Returns:
    --------
    str
        Shift end time (HH:MM)
    """
    return SHIFT_END_BY_ROOM.get(room_id, '17:00')


def save_turnover_config(filename='../data/turnover_config.json'):
    """Save turnover configuration to JSON"""
    config = {
        'turnover_matrix': TURNOVER_MATRIX,
        'shift_end_by_room': SHIFT_END_BY_ROOM,
        'cost_parameters': COST_PARAMETERS,
        'shift_configurations': SHIFT_CONFIGURATIONS
    }
    
    with open(filename, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"✓ Turnover configuration saved to {filename}")


def load_turnover_config(filename='../data/turnover_config.json'):
    """Load turnover configuration from JSON"""
    try:
        with open(filename, 'r') as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        print(f"Config file not found, using defaults")
        return {
            'turnover_matrix': TURNOVER_MATRIX,
            'shift_end_by_room': SHIFT_END_BY_ROOM,
            'cost_parameters': COST_PARAMETERS,
            'shift_configurations': SHIFT_CONFIGURATIONS
        }


if __name__ == "__main__":
    # Display turnover matrix
    print("Turnover Time Matrix (minutes)")
    print("="*80)
    
    specialties = list(TURNOVER_MATRIX.keys())
    
    # Header
    print(f"{'From \\ To':<15}", end='')
    for spec in specialties[:5]:  # Show first 5 for readability
        print(f"{spec[:6]:>8}", end='')
    print()
    
    # Rows
    for prev in specialties[:5]:
        print(f"{prev:<15}", end='')
        for next in specialties[:5]:
            time = TURNOVER_MATRIX[prev][next]
            print(f"{time:>8}", end='')
        print()
    
    print("\nKey Insights:")
    print("  • Same-specialty turnovers: 15-25 minutes")
    print("  • High-complexity (Cardiac/Neuro/Thoracic): 45-50 minutes")
    print("  • Standard cross-specialty: 25-40 minutes")
    
    print("\nShift End Times:")
    for room, time in list(SHIFT_END_BY_ROOM.items())[:6]:
        print(f"  {room}: {time}")
    
    # Save configuration
    save_turnover_config()
