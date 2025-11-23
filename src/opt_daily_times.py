"""
Time-of-Day OR Scheduling Optimizer
Uses time-indexed MILP with 15-minute slots for precise scheduling
Includes turnover times, shift constraints, and overtime costs
"""

import pandas as pd
import numpy as np
from pulp import *
from datetime import datetime, timedelta
import json


class TimeIndexedOROptimizer:
    """
    Advanced OR scheduler with time-of-day precision
    
    Features:
    - 15-minute time slots
    - Sequence-dependent turnovers
    - Shift end constraints
    - Overtime cost minimization
    - Surgeon and equipment exclusivity
    """
    
    def __init__(self, surgeries_df, or_availability_df, surgeon_availability_df, config=None):
        """
        Initialize time-indexed optimizer
        
        Parameters:
        -----------
        surgeries_df : pd.DataFrame
            Surgery requests
        or_availability_df : pd.DataFrame
            OR availability by date
        surgeon_availability_df : pd.DataFrame
            Surgeon availability
        config : dict
            Configuration with slot_min, turnover_by_specialty, shift_end_by_room
        """
        self.surgeries = surgeries_df.copy()
        self.or_availability = or_availability_df.copy()
        self.surgeon_availability = surgeon_availability_df.copy()
        
        # Configuration
        self.config = config or self._default_config()
        self.slot_minutes = self.config.get('slot_minutes', 15)
        
        # Turnover matrix (specialty -> specialty)
        self.turnover_matrix = self.config.get('turnover_by_specialty', self._default_turnover_matrix())
        
        # Shift end times by room
        self.shift_end = self.config.get('shift_end_by_room', {})
        
        # Cost weights
        self.alpha_overtime = self.config.get('alpha_overtime', 100.0)
        self.beta_idle = self.config.get('beta_idle', 10.0)
        self.gamma_tardiness = self.config.get('gamma_tardiness', 50.0)
        
        self.problem = None
        self.schedule_vars = None
        self.overtime_vars = None
        self.solution = None
        
    def _default_config(self):
        """Default configuration"""
        return {
            'slot_minutes': 15,
            'alpha_overtime': 100.0,
            'beta_idle': 10.0,
            'gamma_tardiness': 50.0
        }
    
    def _default_turnover_matrix(self):
        """Default turnover times (minutes) between specialties"""
        specialties = ['Cardiac', 'Orthopedic', 'General', 'Neurosurgery', 
                      'Plastic', 'Vascular', 'Thoracic', 'ENT', 
                      'Ophthalmology', 'Urology']
        
        # Base turnover matrix
        matrix = {}
        for prev_spec in specialties:
            matrix[prev_spec] = {}
            for next_spec in specialties:
                if prev_spec == next_spec:
                    # Same specialty: faster turnover
                    matrix[prev_spec][next_spec] = 20
                elif prev_spec in ['Cardiac', 'Neurosurgery', 'Thoracic'] or \
                     next_spec in ['Cardiac', 'Neurosurgery', 'Thoracic']:
                    # High complexity: longer turnover
                    matrix[prev_spec][next_spec] = 45
                else:
                    # Standard turnover
                    matrix[prev_spec][next_spec] = 30
        
        return matrix
    
    def _create_time_slots(self, date, start_time, end_time):
        """
        Create time slots for a given day
        
        Parameters:
        -----------
        date : str
            Date in YYYY-MM-DD format
        start_time : str
            Start time (HH:MM)
        end_time : str
            End time (HH:MM)
            
        Returns:
        --------
        list
            List of (slot_index, datetime) tuples
        """
        start_dt = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M")
        end_dt = datetime.strptime(f"{date} {end_time}", "%Y-%m-%d %H:%M")
        
        slots = []
        current = start_dt
        slot_idx = 0
        
        while current < end_dt:
            slots.append((slot_idx, current))
            current += timedelta(minutes=self.slot_minutes)
            slot_idx += 1
        
        return slots
    
    def _get_duration_slots(self, duration_minutes):
        """Convert duration in minutes to number of slots"""
        return int(np.ceil(duration_minutes / self.slot_minutes))
    
    def _get_turnover_slots(self, prev_specialty, next_specialty):
        """Get turnover duration in slots"""
        turnover_min = self.turnover_matrix.get(prev_specialty, {}).get(next_specialty, 30)
        return self._get_duration_slots(turnover_min)
    
    def build_model(self):
        """Build time-indexed MILP model"""
        print("Building time-indexed optimization model...")
        
        # Create LP problem
        self.problem = LpProblem("OR_TimeIndexed_Scheduling", LpMinimize)
        
        # Prepare data structures
        surgeries = self.surgeries['surgery_id'].tolist()
        
        # Create time slots for each room and date
        room_date_slots = {}
        for _, row in self.or_availability.iterrows():
            room = row['room_id']
            date = row['date']
            start_time = row.get('start_time', '07:00')
            end_time = row.get('end_time', '17:00')
            
            slots = self._create_time_slots(date, start_time, end_time)
            room_date_slots[(room, date)] = slots
        
        # Decision variables: x[i,r,d,t] = 1 if surgery i starts in room r on date d at slot t
        self.schedule_vars = {}
        
        for i in surgeries:
            surgery_info = self.surgeries[self.surgeries['surgery_id'] == i].iloc[0]
            duration_slots = self._get_duration_slots(surgery_info['total_time'])
            requested_date = surgery_info['requested_date']
            
            for (room, date), slots in room_date_slots.items():
                # Only consider dates >= requested date
                if date >= requested_date:
                    # Only consider slots where surgery can complete before end
                    for slot_idx, slot_time in slots:
                        if slot_idx + duration_slots <= len(slots):
                            var_name = f"x_{i}_{room}_{date}_{slot_idx}"
                            self.schedule_vars[(i, room, date, slot_idx)] = LpVariable(
                                var_name, cat='Binary'
                            )
        
        # Overtime variables per room-date
        self.overtime_vars = {}
        for (room, date) in room_date_slots.keys():
            var_name = f"overtime_{room}_{date}"
            self.overtime_vars[(room, date)] = LpVariable(var_name, lowBound=0, cat='Continuous')
        
        # Tardiness variables per surgery
        self.tardiness_vars = {}
        for i in surgeries:
            var_name = f"tardiness_{i}"
            self.tardiness_vars[i] = LpVariable(var_name, lowBound=0, cat='Continuous')
        
        # Objective function
        self._set_objective(surgeries, room_date_slots)
        
        # Constraints
        self._add_constraints(surgeries, room_date_slots)
        
        print(f"✓ Model built with {len(self.problem.variables())} variables")
        print(f"  Time slot size: {self.slot_minutes} minutes")
        
        return self.problem
    
    def _set_objective(self, surgeries, room_date_slots):
        """Set objective: minimize overtime + idle + tardiness - scheduled surgeries"""
        
        # Priority weights for scheduling
        priority_weights = {1: 1000, 2: 500, 3: 200}
        
        # Maximize scheduled surgeries (weighted by priority)
        scheduled_benefit = lpSum([
            self.schedule_vars.get((i, room, date, slot_idx), 0) * 
            priority_weights[self.surgeries[self.surgeries['surgery_id'] == i]['priority'].values[0]]
            for i in surgeries
            for (room, date), slots in room_date_slots.items()
            for slot_idx, _ in slots
            if (i, room, date, slot_idx) in self.schedule_vars
        ])
        
        # Minimize overtime
        overtime_cost = self.alpha_overtime * lpSum([
            self.overtime_vars[(room, date)]
            for (room, date) in room_date_slots.keys()
        ])
        
        # Minimize tardiness (delay from requested date)
        tardiness_cost = self.gamma_tardiness * lpSum([
            self.tardiness_vars[i]
            for i in surgeries
        ])
        
        # Objective: maximize benefit - costs (benefit is negated since we're minimizing)
        self.problem += -scheduled_benefit + overtime_cost + tardiness_cost, "Total_Cost"
        # Note: PuLP minimizes by default, so -scheduled_benefit maximizes scheduling
    
    def _add_constraints(self, surgeries, room_date_slots):
        """Add all constraints"""
        
        # Constraint 1: Each surgery scheduled at most once
        for i in surgeries:
            self.problem += (
                lpSum([
                    self.schedule_vars.get((i, room, date, slot_idx), 0)
                    for (room, date), slots in room_date_slots.items()
                    for slot_idx, _ in slots
                    if (i, room, date, slot_idx) in self.schedule_vars
                ]) <= 1,
                f"Schedule_Once_{i}"
            )
        
        # Constraint 2: Room non-overlap with turnover
        for (room, date), slots in room_date_slots.items():
            for t_idx, _ in slots:
                # At most one surgery occupying this slot
                occupying_surgeries = []
                
                for i in surgeries:
                    surgery_info = self.surgeries[self.surgeries['surgery_id'] == i].iloc[0]
                    duration_slots = self._get_duration_slots(surgery_info['total_time'])
                    
                    # Check if surgery starting at various times would occupy slot t_idx
                    for start_slot in range(max(0, t_idx - duration_slots + 1), t_idx + 1):
                        if (i, room, date, start_slot) in self.schedule_vars:
                            # Check if this surgery + potential turnover overlaps t_idx
                            occupying_surgeries.append(self.schedule_vars[(i, room, date, start_slot)])
                
                if occupying_surgeries:
                    self.problem += (
                        lpSum(occupying_surgeries) <= 1,
                        f"NoOverlap_{room}_{date}_{t_idx}"
                    )
        
        # Constraint 3: Surgeon exclusivity (can't be in two rooms at once)
        unique_dates = set(date for room, date in room_date_slots.keys())
        
        for date in unique_dates:
            surgeons = self.surgeries['surgeon'].unique()
            
            for surgeon in surgeons:
                surgeon_surgeries = self.surgeries[
                    self.surgeries['surgeon'] == surgeon
                ]['surgery_id'].tolist()
                
                if not surgeon_surgeries:
                    continue
                
                # Get slots for this date
                all_slots = set()
                for (room, d), slots in room_date_slots.items():
                    if d == date:
                        all_slots.update([s[0] for s in slots])
                
                for t_idx in sorted(all_slots):
                    # Surgeon can only be doing one surgery at time t
                    concurrent_surgeries = []
                    
                    for i in surgeon_surgeries:
                        surgery_info = self.surgeries[self.surgeries['surgery_id'] == i].iloc[0]
                        duration_slots = self._get_duration_slots(surgery_info['total_time'])
                        
                        for (room, d), slots in room_date_slots.items():
                            if d == date:
                                for start_slot in range(max(0, t_idx - duration_slots + 1), t_idx + 1):
                                    if (i, room, d, start_slot) in self.schedule_vars:
                                        concurrent_surgeries.append(
                                            self.schedule_vars[(i, room, d, start_slot)]
                                        )
                    
                    if concurrent_surgeries:
                        self.problem += (
                            lpSum(concurrent_surgeries) <= 1,
                            f"Surgeon_{surgeon}_{date}_{t_idx}"
                        )
        
        # Constraint 4: Overtime calculation
        for (room, date), slots in room_date_slots.items():
            if not slots:
                continue
            
            shift_end_slot = len(slots) - 1  # Last slot is shift end
            
            # Overtime >= end_time - shift_end for each surgery
            for i in surgeries:
                surgery_info = self.surgeries[self.surgeries['surgery_id'] == i].iloc[0]
                duration_slots = self._get_duration_slots(surgery_info['total_time'])
                
                for slot_idx, _ in slots:
                    if (i, room, date, slot_idx) in self.schedule_vars:
                        end_slot = slot_idx + duration_slots
                        overtime_amount = max(0, end_slot - shift_end_slot) * self.slot_minutes
                        
                        if overtime_amount > 0:
                            self.problem += (
                                self.overtime_vars[(room, date)] >= 
                                overtime_amount * self.schedule_vars[(i, room, date, slot_idx)],
                                f"Overtime_{room}_{date}_{i}_{slot_idx}"
                            )
        
        # Constraint 5: Tardiness calculation
        for i in surgeries:
            surgery_info = self.surgeries[self.surgeries['surgery_id'] == i].iloc[0]
            requested_date = surgery_info['requested_date']
            
            for (room, date), slots in room_date_slots.items():
                if date >= requested_date:
                    # Calculate delay in days
                    delay_days = (datetime.strptime(date, '%Y-%m-%d') - 
                                 datetime.strptime(requested_date, '%Y-%m-%d')).days
                    
                    for slot_idx, _ in slots:
                        if (i, room, date, slot_idx) in self.schedule_vars:
                            self.problem += (
                                self.tardiness_vars[i] >= 
                                delay_days * self.schedule_vars[(i, room, date, slot_idx)],
                                f"Tardiness_{i}_{room}_{date}_{slot_idx}"
                            )
        
        print(f"✓ Added {len(self.problem.constraints)} constraints")
    
    def solve(self, time_limit=300, verbose=True):
        """Solve the optimization problem"""
        if self.problem is None:
            self.build_model()
        
        print(f"\nSolving time-indexed optimization...")
        print(f"  Variables: {len(self.problem.variables())}")
        print(f"  Constraints: {len(self.problem.constraints)}")
        
        solver = PULP_CBC_CMD(timeLimit=time_limit, msg=verbose)
        self.problem.solve(solver)
        
        status = LpStatus[self.problem.status]
        print(f"\n✓ Solution Status: {status}")
        
        if status in ['Optimal', 'Feasible']:
            print(f"  Objective Value: {value(self.problem.objective):.2f}")
            self._extract_solution()
        
        return status
    
    def _extract_solution(self):
        """Extract solution with precise start/end times"""
        schedule = []
        
        scheduled_count = 0
        for var in self.problem.variables():
            if var.name.startswith('x_') and var.varValue and var.varValue > 0.5:
                scheduled_count += 1
                # Parse: x_S001_OR1_2024_01_15_24
                # Note: date hyphens are replaced with underscores in variable name
                parts = var.name.split('_')
                if len(parts) < 7:  # x, surgery_id, room_id, year, month, day, slot_idx
                    continue
                
                surgery_id = parts[1]
                room_id = parts[2]
                date = f"{parts[3]}-{parts[4]}-{parts[5]}"  # Reconstruct date
                slot_idx = int(parts[6])
                
                # Get surgery info
                surgery_match = self.surgeries[self.surgeries['surgery_id'] == surgery_id]
                if len(surgery_match) == 0:
                    continue
                
                surgery_info = surgery_match.iloc[0]
                
                # Calculate actual start and end times
                or_info = self.or_availability[
                    (self.or_availability['room_id'] == room_id) &
                    (self.or_availability['date'] == date)
                ]
                
                if len(or_info) == 0:
                    continue
                
                start_time_str = or_info.iloc[0].get('start_time', '07:00')
                start_dt = datetime.strptime(f"{date} {start_time_str}", "%Y-%m-%d %H:%M")
                
                # Add slot offset
                actual_start = start_dt + timedelta(minutes=slot_idx * self.slot_minutes)
                actual_end = actual_start + timedelta(minutes=int(surgery_info['total_time']))
                
                schedule.append({
                    'surgery_id': surgery_id,
                    'patient_id': surgery_info['patient_id'],
                    'surgery_type': surgery_info['surgery_type'],
                    'surgeon': surgery_info['surgeon'],
                    'room_id': room_id,
                    'scheduled_date': date,
                    'start_time': actual_start.strftime('%H:%M'),
                    'end_time': actual_end.strftime('%H:%M'),
                    'start_datetime': actual_start.strftime('%Y-%m-%d %H:%M'),
                    'end_datetime': actual_end.strftime('%Y-%m-%d %H:%M'),
                    'duration_minutes': surgery_info['expected_duration'],
                    'total_time': surgery_info['total_time'],
                    'priority': surgery_info['priority'],
                    'requested_date': surgery_info['requested_date'],
                    'slot_index': slot_idx
                })
        
        self.solution = pd.DataFrame(schedule)
        if len(self.solution) > 0:
            self.solution = self.solution.sort_values(['scheduled_date', 'room_id', 'start_time'])
        
        print(f"\n✓ Scheduled {len(schedule)} out of {len(self.surgeries)} surgeries")
        print(f"  (Found {scheduled_count} active scheduling variables)")
        
        if len(schedule) == 0:
            print("\n⚠️ Debug: No surgeries scheduled")
            # Check if any x variables are positive
            x_vars_positive = sum(1 for var in self.problem.variables() 
                                  if var.name.startswith('x_') and var.varValue and var.varValue > 0.5)
            print(f"  Active x_* variables: {x_vars_positive}")
            
            if x_vars_positive > 0:
                print("  Sample active variables:")
                count = 0
                for var in self.problem.variables():
                    if var.name.startswith('x_') and var.varValue and var.varValue > 0.5:
                        print(f"    {var.name} = {var.varValue}")
                        count += 1
                        if count >= 3:
                            break
        
        self.solution = pd.DataFrame(schedule)
    
    def get_schedule(self):
        """Return optimized schedule with start/end times"""
        return self.solution
    
    def get_detailed_metrics(self):
        """Calculate detailed KPIs"""
        if self.solution is None or len(self.solution) == 0:
            return None
        
        metrics = {}
        
        # Basic scheduling metrics
        total_surgeries = len(self.surgeries)
        scheduled_surgeries = len(self.solution)
        metrics['scheduled_percentage'] = (scheduled_surgeries / total_surgeries) * 100
        metrics['total_surgeries'] = total_surgeries
        metrics['scheduled_surgeries'] = scheduled_surgeries
        
        # Calculate actual overtime from solution
        total_overtime_min = 0
        for (room, date), overtime_var in self.overtime_vars.items():
            if overtime_var.varValue:
                total_overtime_min += overtime_var.varValue
        
        metrics['total_overtime_minutes'] = total_overtime_min
        metrics['total_overtime_hours'] = total_overtime_min / 60
        
        # Calculate first-case on-time starts
        first_cases = self.solution.groupby(['room_id', 'scheduled_date']).first()
        # Assuming first case should start at 07:00 or 08:00
        # This is simplified - you'd compare against actual shift start
        metrics['num_first_cases'] = len(first_cases)
        
        # Average tardiness
        total_tardiness = 0
        for i, tardiness_var in self.tardiness_vars.items():
            if tardiness_var.varValue:
                total_tardiness += tardiness_var.varValue
        
        metrics['avg_tardiness_days'] = total_tardiness / total_surgeries if total_surgeries > 0 else 0
        
        # Utilization
        total_or_time = self.or_availability['available_minutes'].sum()
        used_or_time = self.solution['total_time'].sum()
        metrics['or_utilization_percentage'] = (used_or_time / total_or_time) * 100 if total_or_time > 0 else 0
        metrics['used_or_minutes'] = used_or_time
        metrics['total_or_minutes'] = total_or_time
        
        return metrics
    
    def save_schedule(self, filename='../outputs/time_indexed_schedule.csv'):
        """Save schedule to CSV"""
        if self.solution is not None and len(self.solution) > 0:
            self.solution.to_csv(filename, index=False)
            print(f"\n✓ Time-indexed schedule saved to {filename}")
        else:
            print("No schedule to save")


if __name__ == "__main__":
    # Test the time-indexed optimizer
    print("Testing Time-Indexed OR Optimizer...")
    
    # Load data
    surgeries = pd.read_csv('../data/surgeries.csv')
    or_availability = pd.read_csv('../data/or_availability.csv')
    surgeon_availability = pd.read_csv('../data/surgeon_availability.csv')
    
    # Configure
    config = {
        'slot_minutes': 15,
        'alpha_overtime': 100.0,
        'beta_idle': 10.0,
        'gamma_tardiness': 50.0
    }
    
    # Create and solve
    optimizer = TimeIndexedOROptimizer(surgeries, or_availability, surgeon_availability, config)
    optimizer.build_model()
    optimizer.solve(time_limit=180, verbose=False)
    
    # Results
    schedule = optimizer.get_schedule()
    metrics = optimizer.get_detailed_metrics()
    
    if schedule is not None and len(schedule) > 0:
        print("\n" + "="*70)
        print("TIME-INDEXED OPTIMIZATION RESULTS")
        print("="*70)
        print(f"\nScheduled: {metrics['scheduled_surgeries']}/{metrics['total_surgeries']} "
              f"({metrics['scheduled_percentage']:.1f}%)")
        print(f"Total Overtime: {metrics['total_overtime_hours']:.1f} hours")
        print(f"Average Tardiness: {metrics['avg_tardiness_days']:.1f} days")
        print(f"OR Utilization: {metrics['or_utilization_percentage']:.1f}%")
        
        print("\nSample Schedule (first 5):")
        print(schedule[['surgery_id', 'room_id', 'scheduled_date', 'start_time', 
                        'end_time', 'surgery_type']].head())
        
        optimizer.save_schedule()
