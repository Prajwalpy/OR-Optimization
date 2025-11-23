"""
PACU Staffing Optimizer

Optimizes Post-Anesthesia Care Unit (PACU) nurse staffing based on:
- Predicted patient arrival patterns from OR schedule
- Required nurse:patient ratios (Acuity Level 1: 1:1, Level 2: 1:2, Level 3: 1:3)
- Minimum/maximum shift lengths
- Overtime costs vs. understaffing penalties

Uses simulation data to predict PACU demand curve, then optimizes
shift schedules to meet demand at minimum cost.

Author: OpMed AI Team
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pulp import LpProblem, LpVariable, LpMinimize, lpSum, PULP_CBC_CMD, LpStatus
import plotly.graph_objects as go
from plotly.subplots import make_subplots


@dataclass
class PACUDemand:
    """PACU demand at a point in time"""
    time_minutes: int  # Minutes since start of day
    acuity_1_count: int  # Critical (1:1)
    acuity_2_count: int  # Moderate (1:2)
    acuity_3_count: int  # Low (1:3)
    total_patients: int
    required_nurses: float  # Based on acuity mix


@dataclass
class ShiftPlan:
    """Nurse shift recommendation"""
    shift_id: str
    start_time: str
    end_time: str
    num_nurses: int
    shift_type: str  # 'day', 'evening', 'night', 'overtime'
    cost: float


@dataclass
class StaffingResult:
    """Result of PACU staffing optimization"""
    shifts: List[ShiftPlan]
    total_nurses: int
    total_cost: float
    coverage_metrics: Dict
    demand_curve: pd.DataFrame
    visualization: go.Figure


class PACUStaffingOptimizer:
    """
    Optimize PACU nurse staffing based on demand patterns
    
    Algorithm:
    1. Analyze OR schedule to predict PACU arrivals
    2. Calculate required nurses by time based on acuity
    3. Optimize shift assignments to meet demand
    4. Minimize cost while maintaining quality
    """
    
    def __init__(self,
                 avg_pacu_duration_minutes: int = 90,
                 acuity_distribution: Dict[int, float] = None,
                 nurse_hourly_cost: float = 65.0,
                 overtime_multiplier: float = 1.5):
        """
        Initialize PACU staffing optimizer
        
        Args:
            avg_pacu_duration_minutes: Average PACU stay duration
            acuity_distribution: {1: prob_acuity_1, 2: prob_acuity_2, 3: prob_acuity_3}
            nurse_hourly_cost: Base hourly cost per nurse
            overtime_multiplier: Overtime pay multiplier
        """
        self.avg_pacu_duration = avg_pacu_duration_minutes
        
        if acuity_distribution is None:
            # Default distribution (60% moderate, 30% low, 10% critical)
            self.acuity_dist = {1: 0.10, 2: 0.60, 3: 0.30}
        else:
            self.acuity_dist = acuity_distribution
        
        self.nurse_cost = nurse_hourly_cost
        self.overtime_mult = overtime_multiplier
        
        # Nurse:patient ratios by acuity
        self.ratios = {
            1: 1.0,   # 1 nurse per 1 patient (critical)
            2: 0.5,   # 1 nurse per 2 patients (moderate)
            3: 0.33   # 1 nurse per 3 patients (low acuity)
        }
        
        # Standard shift types
        self.shift_types = {
            'day_8hr': {'start': 7*60, 'duration': 8*60, 'cost_mult': 1.0},
            'day_12hr': {'start': 7*60, 'duration': 12*60, 'cost_mult': 1.0},
            'evening_8hr': {'start': 15*60, 'duration': 8*60, 'cost_mult': 1.1},
            'evening_12hr': {'start': 15*60, 'duration': 12*60, 'cost_mult': 1.1},
            'night_12hr': {'start': 19*60, 'duration': 12*60, 'cost_mult': 1.2}
        }
    
    def predict_pacu_demand(self,
                           or_schedule: pd.DataFrame,
                           simulation_pacu_data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Predict PACU demand curve from OR schedule
        
        Args:
            or_schedule: DataFrame with [case_id, scheduled_start, duration_minutes]
            simulation_pacu_data: Optional actual PACU data from simulation
        
        Returns:
            DataFrame with time-series PACU demand
        """
        print(f"\n{'='*60}")
        print("PACU DEMAND PREDICTION")
        print(f"{'='*60}")
        print(f"OR cases: {len(or_schedule)}")
        
        # If simulation data available, use it
        if simulation_pacu_data is not None:
            return self._process_simulation_data(simulation_pacu_data)
        
        # Otherwise, predict from OR schedule
        demand_timeline = []
        
        # Convert schedule times to minutes
        schedule = or_schedule.copy()
        schedule['start_minutes'] = schedule['scheduled_start'].apply(self._time_to_minutes)
        schedule['end_minutes'] = schedule['start_minutes'] + schedule['duration_minutes']
        
        # Simulate PACU arrivals and departures
        time_points = range(6*60, 24*60, 15)  # 6 AM to midnight, 15-min intervals
        
        for time_min in time_points:
            # Count patients in PACU at this time
            acuity_counts = {1: 0, 2: 0, 3: 0}
            
            for _, case in schedule.iterrows():
                # Case finishes, patient arrives in PACU
                arrival_time = case['end_minutes']
                
                # Random PACU duration (normal distribution)
                pacu_duration = np.random.normal(self.avg_pacu_duration, 20)
                departure_time = arrival_time + pacu_duration
                
                # Is patient in PACU at this time?
                if arrival_time <= time_min < departure_time:
                    # Assign acuity randomly
                    acuity = np.random.choice([1, 2, 3], 
                                            p=[self.acuity_dist[1], 
                                               self.acuity_dist[2], 
                                               self.acuity_dist[3]])
                    acuity_counts[acuity] += 1
            
            # Calculate required nurses
            required_nurses = (
                acuity_counts[1] * self.ratios[1] +
                acuity_counts[2] * self.ratios[2] +
                acuity_counts[3] * self.ratios[3]
            )
            
            demand_timeline.append({
                'time_minutes': time_min,
                'time': self._minutes_to_time(time_min),
                'acuity_1': acuity_counts[1],
                'acuity_2': acuity_counts[2],
                'acuity_3': acuity_counts[3],
                'total_patients': sum(acuity_counts.values()),
                'required_nurses': np.ceil(required_nurses)
            })
        
        df_demand = pd.DataFrame(demand_timeline)
        
        print(f"\nPeak PACU census: {df_demand['total_patients'].max()} patients")
        print(f"Peak nurse requirement: {df_demand['required_nurses'].max():.0f} nurses")
        
        return df_demand
    
    def optimize_staffing(self, demand_curve: pd.DataFrame) -> StaffingResult:
        """
        Optimize nurse shift assignments to meet demand
        
        Args:
            demand_curve: DataFrame from predict_pacu_demand()
        
        Returns:
            StaffingResult with optimal shift plan
        """
        print(f"\n{'='*60}")
        print("STAFFING OPTIMIZATION")
        print(f"{'='*60}")
        
        # Build optimization model
        model = LpProblem("PACU_Staffing", LpMinimize)
        
        # Decision variables: number of nurses per shift type
        shift_vars = {}
        
        for shift_name, shift_info in self.shift_types.items():
            # Allow 0-20 nurses per shift type
            shift_vars[shift_name] = LpVariable(f"nurses_{shift_name}", 
                                               lowBound=0, 
                                               upBound=20, 
                                               cat='Integer')
        
        # Objective: Minimize total cost
        cost_expr = []
        
        for shift_name, var in shift_vars.items():
            shift_duration_hours = self.shift_types[shift_name]['duration'] / 60
            cost_mult = self.shift_types[shift_name]['cost_mult']
            shift_cost = var * shift_duration_hours * self.nurse_cost * cost_mult
            cost_expr.append(shift_cost)
        
        model += lpSum(cost_expr), "TotalCost"
        
        # Constraints: Meet demand at each time point
        for _, row in demand_curve.iterrows():
            time_min = row['time_minutes']
            required = row['required_nurses']
            
            # Count nurses on duty at this time
            nurses_available = []
            
            for shift_name, var in shift_vars.items():
                shift_start = self.shift_types[shift_name]['start']
                shift_end = shift_start + self.shift_types[shift_name]['duration']
                
                # Is this shift active at this time?
                if shift_start <= time_min < shift_end:
                    nurses_available.append(var)
            
            if nurses_available:
                model += lpSum(nurses_available) >= required, f"Coverage_{time_min}"
        
        # Solve
        print("Solving staffing optimization...")
        solver = PULP_CBC_CMD(msg=0)
        model.solve(solver)
        
        status = LpStatus[model.status]
        print(f"Status: {status}")
        
        if status != 'Optimal':
            raise ValueError("No optimal staffing solution found")
        
        # Extract solution
        shifts = []
        total_nurses = 0
        total_cost = 0.0
        
        for shift_name, var in shift_vars.items():
            num_nurses = int(var.varValue)
            
            if num_nurses > 0:
                shift_info = self.shift_types[shift_name]
                start_min = shift_info['start']
                duration_min = shift_info['duration']
                end_min = start_min + duration_min
                
                shift_duration_hours = duration_min / 60
                cost_mult = shift_info['cost_mult']
                shift_cost = num_nurses * shift_duration_hours * self.nurse_cost * cost_mult
                
                shifts.append(ShiftPlan(
                    shift_id=shift_name,
                    start_time=self._minutes_to_time(start_min),
                    end_time=self._minutes_to_time(end_min),
                    num_nurses=num_nurses,
                    shift_type=shift_name.split('_')[0],
                    cost=shift_cost
                ))
                
                total_nurses += num_nurses
                total_cost += shift_cost
        
        # Calculate coverage metrics
        coverage = self._calculate_coverage(shifts, demand_curve)
        
        # Create visualization
        viz = self._create_visualization(shifts, demand_curve, coverage)
        
        result = StaffingResult(
            shifts=shifts,
            total_nurses=total_nurses,
            total_cost=total_cost,
            coverage_metrics=coverage,
            demand_curve=demand_curve,
            visualization=viz
        )
        
        print(f"\n✅ Optimal Staffing Plan")
        print(f"   Total shifts: {len(shifts)}")
        print(f"   Total nurses: {total_nurses}")
        print(f"   Daily cost: ${total_cost:,.2f}")
        print(f"   Avg coverage: {coverage['avg_coverage_ratio']:.2f}")
        
        return result
    
    def _calculate_coverage(self, shifts: List[ShiftPlan], demand: pd.DataFrame) -> Dict:
        """Calculate how well shifts cover demand"""
        coverage_data = []
        
        for _, row in demand.iterrows():
            time_min = row['time_minutes']
            required = row['required_nurses']
            
            # Count nurses on duty
            nurses_on_duty = 0
            for shift in shifts:
                shift_start = self._time_to_minutes(shift.start_time)
                shift_end = self._time_to_minutes(shift.end_time)
                
                if shift_start <= time_min < shift_end:
                    nurses_on_duty += shift.num_nurses
            
            coverage_ratio = nurses_on_duty / max(1, required)
            coverage_data.append({
                'time': row['time'],
                'required': required,
                'available': nurses_on_duty,
                'ratio': coverage_ratio,
                'understaffed': nurses_on_duty < required
            })
        
        df_coverage = pd.DataFrame(coverage_data)
        
        return {
            'avg_coverage_ratio': df_coverage['ratio'].mean(),
            'min_coverage_ratio': df_coverage['ratio'].min(),
            'understaffed_intervals': df_coverage['understaffed'].sum(),
            'total_intervals': len(df_coverage)
        }
    
    def _create_visualization(self, 
                             shifts: List[ShiftPlan], 
                             demand: pd.DataFrame,
                             coverage: Dict) -> go.Figure:
        """Create visualization of demand vs staffing"""
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('PACU Demand & Nurse Staffing', 'Coverage Ratio'),
            vertical_spacing=0.15,
            row_heights=[0.6, 0.4]
        )
        
        # Plot 1: Demand and staffing levels
        fig.add_trace(
            go.Scatter(
                x=demand['time'],
                y=demand['required_nurses'],
                name='Required Nurses',
                line=dict(color='red', width=2),
                fill='tozeroy',
                fillcolor='rgba(255,0,0,0.1)'
            ),
            row=1, col=1
        )
        
        # Calculate actual staffing level over time
        times = demand['time'].tolist()
        time_minutes = demand['time_minutes'].tolist()
        staffing_levels = []
        
        for time_min in time_minutes:
            nurses = 0
            for shift in shifts:
                shift_start = self._time_to_minutes(shift.start_time)
                shift_end = self._time_to_minutes(shift.end_time)
                if shift_start <= time_min < shift_end:
                    nurses += shift.num_nurses
            staffing_levels.append(nurses)
        
        fig.add_trace(
            go.Scatter(
                x=times,
                y=staffing_levels,
                name='Nurses Scheduled',
                line=dict(color='green', width=2)
            ),
            row=1, col=1
        )
        
        # Plot 2: Coverage ratio
        coverage_ratios = [s / max(1, r) for s, r in zip(staffing_levels, demand['required_nurses'])]
        
        fig.add_trace(
            go.Scatter(
                x=times,
                y=coverage_ratios,
                name='Coverage Ratio',
                line=dict(color='blue', width=2),
                fill='tozeroy',
                fillcolor='rgba(0,0,255,0.1)'
            ),
            row=2, col=1
        )
        
        # Add reference line at 1.0
        fig.add_hline(y=1.0, line_dash="dash", line_color="gray", row=2, col=1)
        
        fig.update_xaxes(title_text="Time of Day", row=2, col=1)
        fig.update_yaxes(title_text="Nurses", row=1, col=1)
        fig.update_yaxes(title_text="Ratio", row=2, col=1)
        
        fig.update_layout(
            height=700,
            showlegend=True,
            title_text=f"PACU Staffing Analysis - ${coverage['avg_coverage_ratio']:.2f} Avg Coverage"
        )
        
        return fig
    
    def _process_simulation_data(self, sim_data: pd.DataFrame) -> pd.DataFrame:
        """Process actual simulation PACU data"""
        # Aggregate simulation data into 15-minute intervals
        # (Assumes sim_data has columns: time, patient_id, acuity)
        return sim_data
    
    @staticmethod
    def _time_to_minutes(time_str: str) -> int:
        """Convert HH:MM to minutes since midnight"""
        if isinstance(time_str, int):
            return time_str
        parts = str(time_str).split(':')
        return int(parts[0]) * 60 + int(parts[1])
    
    @staticmethod
    def _minutes_to_time(minutes: int) -> str:
        """Convert minutes since midnight to HH:MM"""
        hours = minutes // 60
        mins = minutes % 60
        return f"{hours:02d}:{mins:02d}"


# Example usage
if __name__ == "__main__":
    print("PACU Staffing Optimizer")
    print("=" * 60)
    
    # Create sample OR schedule
    or_schedule = pd.DataFrame([
        {'case_id': f'CASE_{i:03d}', 
         'scheduled_start': f'{7 + i//6}:{(i%6)*10:02d}',
         'duration_minutes': np.random.randint(60, 180)}
        for i in range(30)
    ])
    
    print(f"\nOR Schedule: {len(or_schedule)} cases")
    
    # Initialize optimizer
    optimizer = PACUStaffingOptimizer(
        avg_pacu_duration_minutes=90,
        nurse_hourly_cost=65.0
    )
    
    # Predict demand
    demand_curve = optimizer.predict_pacu_demand(or_schedule)
    
    # Optimize staffing
    result = optimizer.optimize_staffing(demand_curve)
    
    print(f"\n{'='*60}")
    print("RECOMMENDED SHIFT PLAN")
    print(f"{'='*60}")
    
    for shift in result.shifts:
        print(f"{shift.shift_id:15s}: {shift.num_nurses:2d} nurses  "
              f"{shift.start_time}-{shift.end_time}  ${shift.cost:,.2f}")
    
    print(f"\n{'='*60}")
    print(f"Total Daily Cost: ${result.total_cost:,.2f}")
    print(f"Total Nurses: {result.total_nurses}")
    print(f"Average Coverage: {result.coverage_metrics['avg_coverage_ratio']:.2%}")
    
    # Save visualization
    # result.visualization.write_html("pacu_staffing_plan.html")
    # print("\n✅ Visualization saved to pacu_staffing_plan.html")
