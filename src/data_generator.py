"""
Data Generator for OR Scheduling Optimization
Generates realistic sample data for surgeries, operating rooms, and surgeons
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random


class ORDataGenerator:
    """Generate sample data for OR scheduling optimization"""
    
    def __init__(self, seed=42):
        """Initialize the data generator with a random seed for reproducibility"""
        np.random.seed(seed)
        random.seed(seed)
        
        # Surgery types with typical durations (in minutes)
        self.surgery_types = {
            'Cardiac': {'min': 180, 'max': 360, 'priority': 'High'},
            'Orthopedic': {'min': 90, 'max': 240, 'priority': 'Medium'},
            'General': {'min': 60, 'max': 180, 'priority': 'Medium'},
            'Neurosurgery': {'min': 120, 'max': 420, 'priority': 'High'},
            'Plastic': {'min': 90, 'max': 240, 'priority': 'Low'},
            'Vascular': {'min': 120, 'max': 300, 'priority': 'High'},
            'Thoracic': {'min': 150, 'max': 360, 'priority': 'High'},
            'ENT': {'min': 45, 'max': 150, 'priority': 'Low'},
            'Ophthalmology': {'min': 30, 'max': 120, 'priority': 'Low'},
            'Urology': {'min': 60, 'max': 180, 'priority': 'Medium'}
        }
        
        # Surgeon specialties mapping
        self.surgeon_specialties = {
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
    
    def generate_surgeries(self, num_surgeries=50, start_date='2024-01-15'):
        """
        Generate a dataset of surgeries with various attributes
        
        Parameters:
        -----------
        num_surgeries : int
            Number of surgeries to generate
        start_date : str
            Start date for surgery scheduling
            
        Returns:
        --------
        pd.DataFrame
            DataFrame containing surgery information
        """
        surgeries = []
        start = datetime.strptime(start_date, '%Y-%m-%d')
        
        for i in range(num_surgeries):
            surgery_type = random.choice(list(self.surgery_types.keys()))
            surgery_info = self.surgery_types[surgery_type]
            
            # Generate duration with some variability
            expected_duration = random.randint(surgery_info['min'], surgery_info['max'])
            
            # Add buffer time (15-30 minutes for setup/cleanup)
            buffer_time = random.randint(15, 30)
            
            # Requested date within next 7 days
            requested_date = start + timedelta(days=random.randint(0, 6))
            
            # Patient priority (1=Emergency, 2=Urgent, 3=Elective)
            if surgery_info['priority'] == 'High':
                priority = random.choice([1, 1, 2, 2, 3])
            elif surgery_info['priority'] == 'Medium':
                priority = random.choice([2, 2, 3, 3, 3])
            else:
                priority = 3
            
            # Assign surgeon based on specialty
            eligible_surgeons = [surgeon for surgeon, specialties in self.surgeon_specialties.items()
                                if surgery_type in specialties]
            surgeon = random.choice(eligible_surgeons)
            
            surgery = {
                'surgery_id': f'S{i+1:03d}',
                'patient_id': f'P{i+1:04d}',
                'surgery_type': surgery_type,
                'surgeon': surgeon,
                'expected_duration': expected_duration,
                'buffer_time': buffer_time,
                'total_time': expected_duration + buffer_time,
                'requested_date': requested_date.strftime('%Y-%m-%d'),
                'priority': priority,
                'anesthesia_type': random.choice(['General', 'Regional', 'Local']),
                'equipment_required': random.choice(['Standard', 'Specialized', 'Advanced'])
            }
            surgeries.append(surgery)
        
        df = pd.DataFrame(surgeries)
        return df.sort_values('priority').reset_index(drop=True)
    
    def generate_or_availability(self, num_rooms=6, start_date='2024-01-15', num_days=7):
        """
        Generate operating room availability schedule
        
        Parameters:
        -----------
        num_rooms : int
            Number of operating rooms
        start_date : str
            Start date for availability
        num_days : int
            Number of days to generate schedule for
            
        Returns:
        --------
        pd.DataFrame
            DataFrame containing OR availability
        """
        or_schedule = []
        start = datetime.strptime(start_date, '%Y-%m-%d')
        
        for room_num in range(1, num_rooms + 1):
            for day in range(num_days):
                current_date = start + timedelta(days=day)
                
                # Weekend availability (reduced)
                if current_date.weekday() >= 5:  # Saturday or Sunday
                    start_time = '08:00'
                    end_time = '14:00'
                    available_minutes = 360
                else:  # Weekday
                    start_time = '07:00'
                    end_time = '17:00'
                    available_minutes = 600
                
                # Some rooms might be specialized
                room_type = 'General' if room_num <= 4 else 'Specialized'
                
                or_schedule.append({
                    'room_id': f'OR{room_num}',
                    'date': current_date.strftime('%Y-%m-%d'),
                    'day_of_week': current_date.strftime('%A'),
                    'start_time': start_time,
                    'end_time': end_time,
                    'available_minutes': available_minutes,
                    'room_type': room_type
                })
        
        return pd.DataFrame(or_schedule)
    
    def generate_surgeon_availability(self, start_date='2024-01-15', num_days=7):
        """
        Generate surgeon availability schedule
        
        Parameters:
        -----------
        start_date : str
            Start date for availability
        num_days : int
            Number of days to generate schedule for
            
        Returns:
        --------
        pd.DataFrame
            DataFrame containing surgeon availability
        """
        availability = []
        start = datetime.strptime(start_date, '%Y-%m-%d')
        
        for surgeon in self.surgeon_specialties.keys():
            for day in range(num_days):
                current_date = start + timedelta(days=day)
                
                # Random days off for surgeons
                if random.random() < 0.15:  # 15% chance of day off
                    continue
                
                # Weekday vs weekend availability
                if current_date.weekday() >= 5:
                    max_hours = random.choice([0, 4, 6])  # Limited weekend availability
                else:
                    max_hours = random.choice([8, 10, 12])
                
                if max_hours > 0:
                    availability.append({
                        'surgeon': surgeon,
                        'date': current_date.strftime('%Y-%m-%d'),
                        'day_of_week': current_date.strftime('%A'),
                        'available_hours': max_hours,
                        'available_minutes': max_hours * 60
                    })
        
        return pd.DataFrame(availability)
    
    def generate_all_data(self, num_surgeries=50, num_rooms=6, num_days=7, 
                         start_date='2024-01-15', save_to_csv=True):
        """
        Generate all required data for OR scheduling
        
        Parameters:
        -----------
        num_surgeries : int
            Number of surgeries to generate
        num_rooms : int
            Number of operating rooms
        num_days : int
            Number of days to schedule
        start_date : str
            Start date for scheduling
        save_to_csv : bool
            Whether to save data to CSV files
            
        Returns:
        --------
        dict
            Dictionary containing all generated DataFrames
        """
        print("Generating OR scheduling data...")
        
        surgeries_df = self.generate_surgeries(num_surgeries, start_date)
        print(f"✓ Generated {len(surgeries_df)} surgeries")
        
        or_availability_df = self.generate_or_availability(num_rooms, start_date, num_days)
        print(f"✓ Generated availability for {num_rooms} ORs over {num_days} days")
        
        surgeon_availability_df = self.generate_surgeon_availability(start_date, num_days)
        print(f"✓ Generated surgeon availability")
        
        data = {
            'surgeries': surgeries_df,
            'or_availability': or_availability_df,
            'surgeon_availability': surgeon_availability_df
        }
        
        if save_to_csv:
            surgeries_df.to_csv('../data/surgeries.csv', index=False)
            or_availability_df.to_csv('../data/or_availability.csv', index=False)
            surgeon_availability_df.to_csv('../data/surgeon_availability.csv', index=False)
            print("\n✓ Data saved to CSV files in 'data' folder")
        
        return data
    
    def print_summary(self, data):
        """Print a summary of the generated data"""
        print("\n" + "="*60)
        print("DATA GENERATION SUMMARY")
        print("="*60)
        
        surgeries_df = data['surgeries']
        print(f"\nSurgeries: {len(surgeries_df)}")
        print(f"  Priority Distribution:")
        priority_names = {1: 'Emergency', 2: 'Urgent', 3: 'Elective'}
        for priority, count in surgeries_df['priority'].value_counts().sort_index().items():
            print(f"    {priority_names[priority]}: {count}")
        
        print(f"\n  Surgery Types:")
        for stype, count in surgeries_df['surgery_type'].value_counts().head(5).items():
            print(f"    {stype}: {count}")
        
        print(f"\n  Total Surgery Time Required: {surgeries_df['total_time'].sum()} minutes")
        print(f"  Average Surgery Duration: {surgeries_df['expected_duration'].mean():.0f} minutes")
        
        or_df = data['or_availability']
        print(f"\nOperating Rooms: {or_df['room_id'].nunique()}")
        print(f"  Total Available OR Time: {or_df['available_minutes'].sum()} minutes")
        print(f"  Days Scheduled: {or_df['date'].nunique()}")
        
        surgeon_df = data['surgeon_availability']
        print(f"\nSurgeons: {surgeon_df['surgeon'].nunique()}")
        print(f"  Total Surgeon Hours: {surgeon_df['available_hours'].sum()} hours")
        
        print("="*60)


if __name__ == "__main__":
    # Example usage
    generator = ORDataGenerator(seed=42)
    data = generator.generate_all_data(
        num_surgeries=50,
        num_rooms=6,
        num_days=7,
        start_date='2024-01-15',
        save_to_csv=True
    )
    generator.print_summary(data)
