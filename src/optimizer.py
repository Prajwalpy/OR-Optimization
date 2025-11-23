"""
OR Scheduling Optimizer
Uses linear programming to optimally schedule surgeries across operating rooms
"""

import pandas as pd
import numpy as np
from pulp import *
from datetime import datetime, timedelta


class ORScheduleOptimizer:
    """Optimize OR scheduling using linear programming"""
    
    def __init__(self, surgeries_df, or_availability_df, surgeon_availability_df):
        """
        Initialize the optimizer with data
        
        Parameters:
        -----------
        surgeries_df : pd.DataFrame
            Surgery requests with duration, priority, surgeon, etc.
        or_availability_df : pd.DataFrame
            Operating room availability by date
        surgeon_availability_df : pd.DataFrame
            Surgeon availability by date
        """
        self.surgeries = surgeries_df.copy()
        self.or_availability = or_availability_df.copy()
        self.surgeon_availability = surgeon_availability_df.copy()
        
        self.problem = None
        self.schedule_vars = None
        self.time_vars = None
        self.solution = None
        
    def build_model(self):
        """Build the linear programming model"""
        print("Building optimization model...")
        
        # Create the LP problem (maximize scheduled surgeries weighted by priority)
        self.problem = LpProblem("OR_Scheduling", LpMaximize)
        
        # Decision variables: binary variable for each surgery-OR-date combination
        surgeries = self.surgeries['surgery_id'].tolist()
        rooms = self.or_availability['room_id'].unique().tolist()
        dates = self.or_availability['date'].unique().tolist()
        
        # Binary variable: x[s,r,d] = 1 if surgery s is scheduled in room r on date d
        self.schedule_vars = LpVariable.dicts("schedule",
                                             ((s, r, d) for s in surgeries 
                                              for r in rooms 
                                              for d in dates),
                                             cat='Binary')
        
        # Continuous variable: start time of surgery s in room r on date d (in minutes from room start)
        self.time_vars = LpVariable.dicts("start_time",
                                         ((s, r, d) for s in surgeries 
                                          for r in rooms 
                                          for d in dates),
                                         lowBound=0,
                                         cat='Continuous')
        
        # Objective: Maximize weighted scheduled surgeries (priority-based)
        priority_weights = {1: 100, 2: 50, 3: 20}  # Emergency > Urgent > Elective
        
        objective = lpSum([
            self.schedule_vars[s, r, d] * priority_weights[self.surgeries[self.surgeries['surgery_id'] == s]['priority'].values[0]]
            for s in surgeries
            for r in rooms
            for d in dates
        ])
        
        self.problem += objective, "Maximize_Scheduled_Surgeries"
        
        # Constraints
        self._add_constraints(surgeries, rooms, dates)
        
        print("✓ Model built successfully")
        return self.problem
    
    def _add_constraints(self, surgeries, rooms, dates):
        """Add all constraints to the model"""
        
        # Constraint 1: Each surgery is scheduled at most once
        for s in surgeries:
            self.problem += (
                lpSum([self.schedule_vars[s, r, d] for r in rooms for d in dates]) <= 1,
                f"Surgery_{s}_Once"
            )
        
        # Constraint 2: OR capacity - total surgery time doesn't exceed available time
        for r in rooms:
            for d in dates:
                available_time = self.or_availability[
                    (self.or_availability['room_id'] == r) & 
                    (self.or_availability['date'] == d)
                ]['available_minutes'].values
                
                if len(available_time) > 0:
                    capacity = available_time[0]
                    scheduled_surgeries = [s for s in surgeries]
                    
                    self.problem += (
                        lpSum([
                            self.schedule_vars[s, r, d] * 
                            self.surgeries[self.surgeries['surgery_id'] == s]['total_time'].values[0]
                            for s in scheduled_surgeries
                        ]) <= capacity,
                        f"OR_Capacity_{r}_{d}"
                    )
        
        # Constraint 3: Surgeon availability - surgeon can't exceed available hours per day
        for d in dates:
            surgeon_list = self.surgeon_availability[
                self.surgeon_availability['date'] == d
            ]['surgeon'].unique()
            
            for surgeon in surgeon_list:
                available_mins = self.surgeon_availability[
                    (self.surgeon_availability['surgeon'] == surgeon) & 
                    (self.surgeon_availability['date'] == d)
                ]['available_minutes'].values
                
                if len(available_mins) > 0:
                    capacity = available_mins[0]
                    surgeon_surgeries = self.surgeries[
                        self.surgeries['surgeon'] == surgeon
                    ]['surgery_id'].tolist()
                    
                    if surgeon_surgeries:
                        self.problem += (
                            lpSum([
                                self.schedule_vars[s, r, d] * 
                                self.surgeries[self.surgeries['surgery_id'] == s]['total_time'].values[0]
                                for s in surgeon_surgeries
                                for r in rooms
                            ]) <= capacity,
                            f"Surgeon_{surgeon}_{d}_Capacity"
                        )
        
        # Constraint 4: Surgery should be scheduled on or after requested date
        for s in surgeries:
            requested_date = self.surgeries[self.surgeries['surgery_id'] == s]['requested_date'].values[0]
            
            for r in rooms:
                for d in dates:
                    if d < requested_date:
                        # Can't schedule before requested date
                        self.problem += (
                            self.schedule_vars[s, r, d] == 0,
                            f"Date_Constraint_{s}_{r}_{d}"
                        )
        
        # Constraint 5: Emergency surgeries should be prioritized within 24 hours
        emergency_surgeries = self.surgeries[self.surgeries['priority'] == 1]['surgery_id'].tolist()
        if emergency_surgeries:
            first_date = min(dates)
            for s in emergency_surgeries:
                requested_date = self.surgeries[self.surgeries['surgery_id'] == s]['requested_date'].values[0]
                # Try to schedule emergencies on first available date
                if first_date >= requested_date:
                    self.problem += (
                        lpSum([self.schedule_vars[s, r, first_date] for r in rooms]) >= 0.5,
                        f"Emergency_{s}_Priority"
                    )
    
    def solve(self, time_limit=300, verbose=True):
        """
        Solve the optimization problem
        
        Parameters:
        -----------
        time_limit : int
            Maximum time in seconds for solver
        verbose : bool
            Whether to print solver output
            
        Returns:
        --------
        str
            Solution status
        """
        if self.problem is None:
            self.build_model()
        
        print(f"\nSolving optimization problem...")
        print(f"  Variables: {len(self.problem.variables())}")
        print(f"  Constraints: {len(self.problem.constraints)}")
        
        # Solve the problem
        solver = PULP_CBC_CMD(timeLimit=time_limit, msg=verbose)
        self.problem.solve(solver)
        
        status = LpStatus[self.problem.status]
        print(f"\n✓ Solution Status: {status}")
        
        if status == 'Optimal':
            print(f"  Objective Value: {value(self.problem.objective):.2f}")
            self._extract_solution()
        
        return status
    
    def _extract_solution(self):
        """Extract the solution from solved model"""
        schedule = []
        
        for var in self.problem.variables():
            if var.name.startswith('schedule') and var.varValue == 1:
                # Parse variable name: schedule_('S001',_'OR1',_'2024_01_15')
                # Remove 'schedule_' prefix and clean up
                var_str = var.name[9:]  # Remove 'schedule_'
                var_str = var_str.replace('(', '').replace(')', '').replace("'", '').replace(',_', ',')
                parts = var_str.split(',')
                
                if len(parts) < 3:
                    print(f"Warning: Could not parse variable {var.name}")
                    continue
                
                surgery_id = parts[0].strip()
                room_id = parts[1].strip()
                date = parts[2].strip().replace('_', '-')  # Convert back to date format
                
                # Get surgery details
                surgery_match = self.surgeries[self.surgeries['surgery_id'] == surgery_id]
                if len(surgery_match) == 0:
                    print(f"Warning: Surgery {surgery_id} not found in data")
                    continue
                
                surgery_info = surgery_match.iloc[0]
                
                schedule.append({
                    'surgery_id': surgery_id,
                    'patient_id': surgery_info['patient_id'],
                    'surgery_type': surgery_info['surgery_type'],
                    'surgeon': surgery_info['surgeon'],
                    'room_id': room_id,
                    'scheduled_date': date,
                    'duration_minutes': surgery_info['expected_duration'],
                    'total_time': surgery_info['total_time'],
                    'priority': surgery_info['priority'],
                    'requested_date': surgery_info['requested_date']
                })
        
        self.solution = pd.DataFrame(schedule)
        print(f"\n✓ Scheduled {len(self.solution)} out of {len(self.surgeries)} surgeries")
        
    def get_schedule(self):
        """Return the optimized schedule"""
        if self.solution is None:
            print("No solution available. Please run solve() first.")
            return None
        return self.solution
    
    def get_metrics(self):
        """Calculate performance metrics of the schedule"""
        if self.solution is None:
            return None
        
        metrics = {}
        
        # Utilization metrics
        total_surgeries = len(self.surgeries)
        scheduled_surgeries = len(self.solution)
        metrics['scheduled_percentage'] = (scheduled_surgeries / total_surgeries) * 100
        metrics['total_surgeries'] = total_surgeries
        metrics['scheduled_surgeries'] = scheduled_surgeries
        metrics['unscheduled_surgeries'] = total_surgeries - scheduled_surgeries
        
        # Priority-based metrics
        for priority in [1, 2, 3]:
            priority_total = len(self.surgeries[self.surgeries['priority'] == priority])
            priority_scheduled = len(self.solution[self.solution['priority'] == priority])
            priority_names = {1: 'Emergency', 2: 'Urgent', 3: 'Elective'}
            metrics[f'{priority_names[priority]}_scheduled'] = priority_scheduled
            metrics[f'{priority_names[priority]}_total'] = priority_total
            if priority_total > 0:
                metrics[f'{priority_names[priority]}_percentage'] = (priority_scheduled / priority_total) * 100
        
        # OR utilization
        total_or_time = self.or_availability['available_minutes'].sum()
        used_or_time = self.solution['total_time'].sum()
        metrics['or_utilization_percentage'] = (used_or_time / total_or_time) * 100
        metrics['total_or_minutes'] = total_or_time
        metrics['used_or_minutes'] = used_or_time
        
        # Average delay from requested date
        self.solution['date_obj'] = pd.to_datetime(self.solution['scheduled_date'])
        self.solution['requested_obj'] = pd.to_datetime(self.solution['requested_date'])
        self.solution['delay_days'] = (self.solution['date_obj'] - self.solution['requested_obj']).dt.days
        metrics['avg_delay_days'] = self.solution['delay_days'].mean()
        metrics['max_delay_days'] = self.solution['delay_days'].max()
        
        return metrics
    
    def print_metrics(self):
        """Print performance metrics"""
        metrics = self.get_metrics()
        if metrics is None:
            return
        
        print("\n" + "="*60)
        print("OPTIMIZATION METRICS")
        print("="*60)
        
        print(f"\nScheduling Performance:")
        print(f"  Total Surgeries: {metrics['total_surgeries']}")
        print(f"  Scheduled: {metrics['scheduled_surgeries']} ({metrics['scheduled_percentage']:.1f}%)")
        print(f"  Unscheduled: {metrics['unscheduled_surgeries']}")
        
        print(f"\nBy Priority:")
        for priority_name in ['Emergency', 'Urgent', 'Elective']:
            scheduled = metrics.get(f'{priority_name}_scheduled', 0)
            total = metrics.get(f'{priority_name}_total', 0)
            pct = metrics.get(f'{priority_name}_percentage', 0)
            print(f"  {priority_name}: {scheduled}/{total} ({pct:.1f}%)")
        
        print(f"\nResource Utilization:")
        print(f"  OR Utilization: {metrics['or_utilization_percentage']:.1f}%")
        print(f"  Total OR Time: {metrics['total_or_minutes']/60:.1f} hours")
        print(f"  Used OR Time: {metrics['used_or_minutes']/60:.1f} hours")
        
        print(f"\nScheduling Delays:")
        print(f"  Average Delay: {metrics['avg_delay_days']:.1f} days")
        print(f"  Maximum Delay: {metrics['max_delay_days']:.0f} days")
        
        print("="*60)
    
    def save_schedule(self, filename='../outputs/optimized_schedule.csv'):
        """Save the optimized schedule to CSV"""
        if self.solution is None:
            print("No solution to save.")
            return
        
        self.solution.to_csv(filename, index=False)
        print(f"\n✓ Schedule saved to {filename}")


if __name__ == "__main__":
    # Example usage
    print("Loading data...")
    surgeries = pd.read_csv('../data/surgeries.csv')
    or_availability = pd.read_csv('../data/or_availability.csv')
    surgeon_availability = pd.read_csv('../data/surgeon_availability.csv')
    
    # Create optimizer
    optimizer = ORScheduleOptimizer(surgeries, or_availability, surgeon_availability)
    
    # Solve
    optimizer.solve(time_limit=120, verbose=False)
    
    # Print metrics
    optimizer.print_metrics()
    
    # Save schedule
    optimizer.save_schedule()
    
    # Display schedule
    schedule = optimizer.get_schedule()
    if schedule is not None:
        print("\nSample Schedule:")
        print(schedule.head(10))
