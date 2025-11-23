"""
Configuration file for OR Scheduling Optimization
Central configuration parameters
"""

# Data Generation Settings
DATA_GENERATION = {
    'default_num_surgeries': 50,
    'default_num_rooms': 6,
    'default_num_days': 7,
    'default_start_date': '2024-01-15',
    'random_seed': 42
}

# Optimization Settings
OPTIMIZATION = {
    'time_limit_seconds': 120,
    'solver': 'CBC',  # COIN-OR Branch and Cut
    'gap_tolerance': 0.01,  # 1% optimality gap
    'verbose': False
}

# Priority Weights
PRIORITY_WEIGHTS = {
    'emergency': 100,  # Priority 1
    'urgent': 50,      # Priority 2
    'elective': 20     # Priority 3
}

# Surgery Types and Duration Ranges (minutes)
SURGERY_TYPES = {
    'Cardiac': {
        'min_duration': 180,
        'max_duration': 360,
        'default_priority': 'High',
        'buffer_time': 30
    },
    'Orthopedic': {
        'min_duration': 90,
        'max_duration': 240,
        'default_priority': 'Medium',
        'buffer_time': 20
    },
    'General': {
        'min_duration': 60,
        'max_duration': 180,
        'default_priority': 'Medium',
        'buffer_time': 15
    },
    'Neurosurgery': {
        'min_duration': 120,
        'max_duration': 420,
        'default_priority': 'High',
        'buffer_time': 30
    },
    'Plastic': {
        'min_duration': 90,
        'max_duration': 240,
        'default_priority': 'Low',
        'buffer_time': 15
    },
    'Vascular': {
        'min_duration': 120,
        'max_duration': 300,
        'default_priority': 'High',
        'buffer_time': 25
    },
    'Thoracic': {
        'min_duration': 150,
        'max_duration': 360,
        'default_priority': 'High',
        'buffer_time': 30
    },
    'ENT': {
        'min_duration': 45,
        'max_duration': 150,
        'default_priority': 'Low',
        'buffer_time': 15
    },
    'Ophthalmology': {
        'min_duration': 30,
        'max_duration': 120,
        'default_priority': 'Low',
        'buffer_time': 10
    },
    'Urology': {
        'min_duration': 60,
        'max_duration': 180,
        'default_priority': 'Medium',
        'buffer_time': 15
    }
}

# Operating Room Settings
OR_SETTINGS = {
    'weekday_hours': {
        'start': '07:00',
        'end': '17:00',
        'available_minutes': 600
    },
    'weekend_hours': {
        'start': '08:00',
        'end': '14:00',
        'available_minutes': 360
    },
    'room_types': ['General', 'Specialized'],
    'target_utilization': 70.0  # Target 70% utilization
}

# Surgeon Settings
SURGEON_SETTINGS = {
    'max_hours_per_day': 12,
    'min_hours_per_day': 4,
    'day_off_probability': 0.15,  # 15% chance of day off
    'weekend_availability_reduced': True
}

# Surgeon Specialties Mapping
SURGEON_SPECIALTIES = {
    'Dr. Smith': ['Cardiac', 'Vascular'],
    'Dr. Johnson': ['Orthopedic', 'General'],
    'Dr. Williams': ['Neurosurgery', 'General'],
    'Dr. Brown': ['Thoracic', 'Cardiac'],
    'Dr. Davis': ['Plastic', 'General'],
    'Dr. Miller': ['ENT', 'Ophthalmology'],
    'Dr. Wilson': ['Urology', 'General'],
    'Dr. Moore': ['Orthopedic', 'Vascular'],
    'Dr. Taylor': ['Neurosurgery', 'Thoracic'],
    'Dr. Anderson': ['Cardiac', 'General']
}

# Visualization Settings
VISUALIZATION = {
    'figure_size': (14, 8),
    'dpi': 300,
    'style': 'whitegrid',
    'priority_colors': {
        1: '#d62728',  # Red for Emergency
        2: '#ff7f0e',  # Orange for Urgent
        3: '#2ca02c'   # Green for Elective
    },
    'color_palette': 'Set2'
}

# File Paths
PATHS = {
    'data_dir': '../data',
    'output_dir': '../outputs',
    'backup_dir': '../outputs/backups',
    'surgeries_file': '../data/surgeries.csv',
    'or_availability_file': '../data/or_availability.csv',
    'surgeon_availability_file': '../data/surgeon_availability.csv',
    'schedule_file': '../outputs/optimized_schedule.csv',
    'report_file': '../outputs/optimization_report.txt'
}

# Performance Thresholds
THRESHOLDS = {
    'good_scheduling_rate': 85.0,      # % scheduled
    'acceptable_scheduling_rate': 70.0,
    'good_or_utilization': 75.0,       # %
    'acceptable_or_utilization': 60.0,
    'max_acceptable_delay': 3.0,       # days
    'emergency_scheduling_target': 100.0  # % of emergencies
}

# Report Settings
REPORT = {
    'include_detailed_schedule': True,
    'include_metrics': True,
    'include_visualizations': True,
    'format': 'text'  # 'text', 'pdf', 'html'
}

# API Settings (for future use)
API = {
    'enabled': False,
    'host': 'localhost',
    'port': 8000,
    'debug': False
}

# Logging Settings
LOGGING = {
    'enabled': True,
    'level': 'INFO',  # DEBUG, INFO, WARNING, ERROR
    'log_file': '../outputs/app.log',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
}


def get_config_value(category, key, default=None):
    """
    Get a configuration value
    
    Parameters:
    -----------
    category : str
        Configuration category
    key : str
        Configuration key
    default : any
        Default value if not found
        
    Returns:
    --------
    any
        Configuration value
    """
    config_dict = globals().get(category.upper())
    if config_dict:
        return config_dict.get(key, default)
    return default


def update_config_value(category, key, value):
    """
    Update a configuration value
    
    Parameters:
    -----------
    category : str
        Configuration category
    key : str
        Configuration key
    value : any
        New value
    """
    config_dict = globals().get(category.upper())
    if config_dict:
        config_dict[key] = value
        print(f"✓ Updated {category}.{key} = {value}")
    else:
        print(f"✗ Configuration category '{category}' not found")


if __name__ == "__main__":
    # Display current configuration
    print("="*60)
    print("OR SCHEDULING OPTIMIZATION - CONFIGURATION")
    print("="*60)
    
    print("\n1. Data Generation Settings:")
    for key, value in DATA_GENERATION.items():
        print(f"   {key}: {value}")
    
    print("\n2. Optimization Settings:")
    for key, value in OPTIMIZATION.items():
        print(f"   {key}: {value}")
    
    print("\n3. Priority Weights:")
    for key, value in PRIORITY_WEIGHTS.items():
        print(f"   {key}: {value}")
    
    print("\n4. OR Settings:")
    print(f"   Weekday: {OR_SETTINGS['weekday_hours']}")
    print(f"   Weekend: {OR_SETTINGS['weekend_hours']}")
    print(f"   Target Utilization: {OR_SETTINGS['target_utilization']}%")
    
    print("\n5. Performance Thresholds:")
    for key, value in THRESHOLDS.items():
        print(f"   {key}: {value}")
    
    print("\n" + "="*60)
