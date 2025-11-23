"""
Block Architect - OR Block Scheduling System
=============================================

Implements advanced block scheduling with:
- Block template management
- Block allocation optimization
- Utilization tracking and analytics
- Release rule enforcement
- Performance recommendations

Author: OR Optimization System
Date: November 12, 2025
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta, time
from pulp import LpProblem, LpMaximize, LpVariable, lpSum, LpStatus, PULP_CBC_CMD
import json
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import warnings

warnings.filterwarnings('ignore')


@dataclass
class BlockTemplate:
    """Block template definition"""
    id: str
    name: str
    specialty: str
    surgeon_id: Optional[str]
    duration_hours: float
    days_of_week: List[int]  # 0=Monday, 6=Sunday
    start_time: str  # HH:MM format
    release_rule: str  # 'release_72h', 'release_48h', 'release_24h', 'no_release'
    utilization_target: float  # 0.85 = 85% target utilization
    priority: int  # Higher = more important (for allocation conflicts)
    active: bool = True
    created_date: str = None
    
    def __post_init__(self):
        if self.created_date is None:
            self.created_date = datetime.now().strftime('%Y-%m-%d')


@dataclass
class BlockAllocation:
    """Specific block allocation to room/day"""
    id: str
    template_id: str
    room_id: str
    date: str
    start_time: str
    end_time: str
    allocated_minutes: int
    status: str  # 'active', 'released', 'partially_released'
    release_time: Optional[str] = None


@dataclass
class BlockUtilization:
    """Block utilization tracking"""
    block_allocation_id: str
    date: str
    allocated_minutes: int
    used_minutes: int
    released_minutes: int
    add_on_cases: int
    scheduled_cases: List[str]  # Case IDs
    utilization_rate: float
    efficiency_score: float  # Considers prime time, appropriate cases, etc.


class BlockArchitect:
    """
    Block Scheduling and Management System
    
    Features:
    - Create and manage block templates
    - Optimize block allocation to rooms and days
    - Track block utilization
    - Enforce release rules
    - Generate performance analytics
    - Recommend block adjustments
    """
    
    def __init__(self, config: Dict = None):
        """
        Initialize Block Architect
        
        Args:
            config: Configuration dictionary with:
                - prime_time_start: Start of prime time (default: '08:00')
                - prime_time_end: End of prime time (default: '15:00')
                - min_block_hours: Minimum block size (default: 2.0)
                - max_block_hours: Maximum block size (default: 8.0)
                - utilization_threshold_low: Low utilization alert (default: 0.70)
                - utilization_threshold_high: High utilization target (default: 0.85)
        """
        self.config = config or {}
        self.templates: Dict[str, BlockTemplate] = {}
        self.allocations: Dict[str, BlockAllocation] = {}
        self.utilization_history: List[BlockUtilization] = []
        
        # Default configuration
        self.prime_time_start = self.config.get('prime_time_start', '08:00')
        self.prime_time_end = self.config.get('prime_time_end', '15:00')
        self.min_block_hours = self.config.get('min_block_hours', 2.0)
        self.max_block_hours = self.config.get('max_block_hours', 8.0)
        self.utilization_threshold_low = self.config.get('utilization_threshold_low', 0.70)
        self.utilization_threshold_high = self.config.get('utilization_threshold_high', 0.85)
        
        print("Block Architect initialized")
    
    def create_block_template(self, 
                             name: str,
                             specialty: str,
                             duration_hours: float,
                             days_of_week: List[int],
                             start_time: str = '07:30',
                             surgeon_id: Optional[str] = None,
                             release_rule: str = 'release_72h',
                             utilization_target: float = 0.85,
                             priority: int = 5) -> BlockTemplate:
        """
        Create a new block template
        
        Args:
            name: Block name (e.g., "Dr. Smith Orthopedic Block")
            specialty: Surgical specialty
            duration_hours: Block duration in hours
            days_of_week: List of weekdays [0-6] where 0=Monday
            start_time: Start time in HH:MM format
            surgeon_id: Surgeon ID (optional, for dedicated blocks)
            release_rule: When unused time is released
            utilization_target: Target utilization rate (0-1)
            priority: Priority for allocation conflicts (1-10)
        
        Returns:
            BlockTemplate object
        """
        # Validation
        if duration_hours < self.min_block_hours or duration_hours > self.max_block_hours:
            raise ValueError(f"Block duration must be between {self.min_block_hours} and {self.max_block_hours} hours")
        
        if not all(0 <= day <= 6 for day in days_of_week):
            raise ValueError("days_of_week must contain values 0-6 (0=Monday, 6=Sunday)")
        
        if not (0 < utilization_target <= 1):
            raise ValueError("utilization_target must be between 0 and 1")
        
        # Generate ID
        template_id = f"BLK_{len(self.templates) + 1:04d}"
        
        # Create template
        template = BlockTemplate(
            id=template_id,
            name=name,
            specialty=specialty,
            surgeon_id=surgeon_id,
            duration_hours=duration_hours,
            days_of_week=days_of_week,
            start_time=start_time,
            release_rule=release_rule,
            utilization_target=utilization_target,
            priority=priority
        )
        
        self.templates[template_id] = template
        
        print(f"✅ Created block template: {name} ({template_id})")
        return template
    
    def optimize_block_allocation(self,
                                  room_availability: pd.DataFrame,
                                  demand_forecast: Dict[str, float],
                                  start_date: str,
                                  num_weeks: int = 4,
                                  time_limit: int = 120) -> pd.DataFrame:
        """
        Optimize block allocation to rooms and days
        
        Args:
            room_availability: DataFrame with columns [room_id, date, start_time, end_time, available_minutes]
            demand_forecast: Dict of {specialty: expected_hours_per_week}
            start_date: Start date for allocation period (YYYY-MM-DD)
            num_weeks: Number of weeks to allocate
            time_limit: Solver time limit in seconds
        
        Returns:
            DataFrame with optimized block allocations
        """
        print(f"\n{'='*60}")
        print("BLOCK ALLOCATION OPTIMIZATION")
        print(f"{'='*60}")
        print(f"Period: {start_date} to {num_weeks} weeks")
        print(f"Active templates: {len([t for t in self.templates.values() if t.active])}")
        
        # Generate date range
        start = datetime.strptime(start_date, '%Y-%m-%d')
        dates = [(start + timedelta(days=i)).strftime('%Y-%m-%d') 
                 for i in range(num_weeks * 7)]
        
        # Build optimization model
        model = LpProblem("BlockAllocation", LpMaximize)
        
        # Decision variables: x[template_id, room_id, date] ∈ {0,1}
        x = {}
        active_templates = [t for t in self.templates.values() if t.active]
        rooms = room_availability['room_id'].unique()
        
        for template in active_templates:
            for room_id in rooms:
                for date_str in dates:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    weekday = date_obj.weekday()
                    
                    # Only create variables for days template is active
                    if weekday in template.days_of_week:
                        var_name = f"x_{template.id}_{room_id}_{date_str}"
                        x[template.id, room_id, date_str] = LpVariable(var_name, cat='Binary')
        
        print(f"Decision variables: {len(x)}")
        
        # Objective: Maximize weighted allocation
        # Weight = priority × demand_match × prime_time_value
        objective = []
        
        for (template_id, room_id, date_str), var in x.items():
            template = self.templates[template_id]
            
            # Priority weight
            weight = template.priority
            
            # Demand match (allocate blocks where there's demand)
            specialty_demand = demand_forecast.get(template.specialty, 0)
            weight *= (1 + specialty_demand / 10)  # Normalize demand impact
            
            # Prime time bonus
            if self.is_prime_time(template.start_time):
                weight *= 1.2
            
            objective.append(weight * var)
        
        model += lpSum(objective), "MaximizeValuedAllocation"
        
        # Constraints
        
        # 1. Each template allocated at most once per day
        for template in active_templates:
            for date_str in dates:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                if date_obj.weekday() in template.days_of_week:
                    vars_this_day = [x[template.id, room_id, date_str] 
                                    for room_id in rooms 
                                    if (template.id, room_id, date_str) in x]
                    if vars_this_day:
                        model += lpSum(vars_this_day) <= 1, f"OnePerDay_{template.id}_{date_str}"
        
        # 2. Room capacity constraints (no overlapping blocks)
        for room_id in rooms:
            for date_str in dates:
                # Group blocks by start time to detect conflicts
                blocks_this_room_day = [(t, x[t.id, room_id, date_str]) 
                                       for t in active_templates 
                                       if (t.id, room_id, date_str) in x]
                
                # Simple constraint: max one block per room per day (can be enhanced)
                if blocks_this_room_day:
                    model += lpSum([var for _, var in blocks_this_room_day]) <= 1, \
                            f"RoomCapacity_{room_id}_{date_str}"
        
        # 3. Meet minimum demand for each specialty
        for specialty, min_hours in demand_forecast.items():
            specialty_templates = [t for t in active_templates if t.specialty == specialty]
            if specialty_templates:
                # Sum of allocated hours should meet demand
                allocated_hours = []
                for template in specialty_templates:
                    for room_id in rooms:
                        for date_str in dates:
                            if (template.id, room_id, date_str) in x:
                                allocated_hours.append(
                                    template.duration_hours * x[template.id, room_id, date_str]
                                )
                
                if allocated_hours:
                    # At least 80% of demand should be met
                    model += lpSum(allocated_hours) >= 0.8 * min_hours * num_weeks, \
                            f"MinDemand_{specialty}"
        
        # Solve
        print(f"Constraints: {len(model.constraints)}")
        print("Solving optimization model...")
        
        solver = PULP_CBC_CMD(msg=0, timeLimit=time_limit)
        model.solve(solver)
        
        status = LpStatus[model.status]
        print(f"\nOptimization Status: {status}")
        
        if status != 'Optimal' and status != 'Feasible':
            print("⚠️ No feasible block allocation found!")
            return pd.DataFrame()
        
        # Extract solution
        allocations = []
        for (template_id, room_id, date_str), var in x.items():
            if var.varValue and var.varValue > 0.5:
                template = self.templates[template_id]
                
                # Calculate end time
                start_dt = datetime.strptime(template.start_time, '%H:%M')
                end_dt = start_dt + timedelta(hours=template.duration_hours)
                end_time = end_dt.strftime('%H:%M')
                
                # Create allocation
                alloc_id = f"ALLOC_{len(allocations) + 1:05d}"
                allocation = BlockAllocation(
                    id=alloc_id,
                    template_id=template_id,
                    room_id=room_id,
                    date=date_str,
                    start_time=template.start_time,
                    end_time=end_time,
                    allocated_minutes=int(template.duration_hours * 60),
                    status='active'
                )
                
                self.allocations[alloc_id] = allocation
                allocations.append(asdict(allocation))
        
        df_allocations = pd.DataFrame(allocations)
        
        print(f"\n✅ Allocated {len(allocations)} blocks")
        if len(allocations) > 0:
            print("\nAllocation Summary:")
            print(df_allocations.groupby('room_id').size().to_string())
        
        return df_allocations
    
    def track_utilization(self,
                         allocation_id: str,
                         scheduled_cases: pd.DataFrame) -> BlockUtilization:
        """
        Track block utilization for a specific allocation
        
        Args:
            allocation_id: Block allocation ID
            scheduled_cases: DataFrame of cases scheduled in this block
                            (must have columns: case_id, start_time, end_time, duration_minutes)
        
        Returns:
            BlockUtilization object with metrics
        """
        if allocation_id not in self.allocations:
            raise ValueError(f"Allocation {allocation_id} not found")
        
        allocation = self.allocations[allocation_id]
        template = self.templates[allocation.template_id]
        
        # Calculate metrics
        allocated_minutes = allocation.allocated_minutes
        
        # Used minutes (actual cases scheduled)
        if len(scheduled_cases) > 0:
            used_minutes = scheduled_cases['duration_minutes'].sum()
            case_ids = scheduled_cases['case_id'].tolist()
        else:
            used_minutes = 0
            case_ids = []
        
        # Released minutes (if block was partially released)
        released_minutes = 0
        if allocation.status == 'partially_released':
            # Calculate based on release time (simplified)
            released_minutes = allocated_minutes - used_minutes
        
        # Utilization rate
        if allocated_minutes > 0:
            utilization_rate = used_minutes / allocated_minutes
        else:
            utilization_rate = 0.0
        
        # Efficiency score (considers appropriate case types, prime time usage, etc.)
        efficiency_score = self.calculate_efficiency_score(
            allocation, template, scheduled_cases, utilization_rate
        )
        
        # Add-on cases (cases added after initial block booking)
        add_on_cases = len(scheduled_cases[scheduled_cases.get('is_add_on', False) == True])
        
        # Create utilization record
        utilization = BlockUtilization(
            block_allocation_id=allocation_id,
            date=allocation.date,
            allocated_minutes=allocated_minutes,
            used_minutes=int(used_minutes),
            released_minutes=released_minutes,
            add_on_cases=add_on_cases,
            scheduled_cases=case_ids,
            utilization_rate=utilization_rate,
            efficiency_score=efficiency_score
        )
        
        self.utilization_history.append(utilization)
        
        return utilization
    
    def calculate_efficiency_score(self,
                                   allocation: BlockAllocation,
                                   template: BlockTemplate,
                                   scheduled_cases: pd.DataFrame,
                                   utilization_rate: float) -> float:
        """
        Calculate efficiency score for a block
        
        Factors:
        - Utilization rate (50% weight)
        - Case appropriateness (30% weight) - matching specialty/surgeon
        - Prime time usage (20% weight)
        
        Returns:
            Score from 0-100
        """
        score = 0.0
        
        # 1. Utilization component (50 points)
        score += utilization_rate * 50
        
        # 2. Case appropriateness (30 points)
        if len(scheduled_cases) > 0:
            # Check if cases match block specialty
            matching_specialty = 0
            if 'specialty' in scheduled_cases.columns:
                matching_specialty = (scheduled_cases['specialty'] == template.specialty).sum()
            
            # Check if cases match block surgeon (if dedicated block)
            matching_surgeon = len(scheduled_cases)  # Default: all match
            if template.surgeon_id and 'surgeon' in scheduled_cases.columns:
                matching_surgeon = (scheduled_cases['surgeon'] == template.surgeon_id).sum()
            
            appropriateness = (matching_specialty + matching_surgeon) / (2 * len(scheduled_cases))
            score += appropriateness * 30
        
        # 3. Prime time usage (20 points)
        if self.is_prime_time(allocation.start_time):
            score += 20
        
        return min(score, 100.0)
    
    def is_prime_time(self, time_str: str) -> bool:
        """Check if time is during prime time"""
        t = datetime.strptime(time_str, '%H:%M').time()
        prime_start = datetime.strptime(self.prime_time_start, '%H:%M').time()
        prime_end = datetime.strptime(self.prime_time_end, '%H:%M').time()
        return prime_start <= t <= prime_end
    
    def analyze_block_performance(self,
                                  template_id: str,
                                  period_days: int = 30) -> Dict:
        """
        Analyze block template performance over a period
        
        Args:
            template_id: Block template ID
            period_days: Analysis period in days
        
        Returns:
            Dictionary with performance metrics and recommendations
        """
        if template_id not in self.templates:
            raise ValueError(f"Template {template_id} not found")
        
        template = self.templates[template_id]
        
        # Get allocations for this template
        template_allocations = [a for a in self.allocations.values() 
                               if a.template_id == template_id]
        
        if not template_allocations:
            return {
                'template_id': template_id,
                'template_name': template.name,
                'error': 'No allocations found for this template'
            }
        
        # Get utilization records for these allocations
        alloc_ids = [a.id for a in template_allocations]
        utilizations = [u for u in self.utilization_history 
                       if u.block_allocation_id in alloc_ids]
        
        if not utilizations:
            return {
                'template_id': template_id,
                'template_name': template.name,
                'warning': 'No utilization data available yet'
            }
        
        # Calculate statistics
        util_rates = [u.utilization_rate for u in utilizations]
        efficiency_scores = [u.efficiency_score for u in utilizations]
        
        avg_utilization = np.mean(util_rates)
        std_utilization = np.std(util_rates)
        avg_efficiency = np.mean(efficiency_scores)
        
        total_allocated = sum(u.allocated_minutes for u in utilizations)
        total_used = sum(u.used_minutes for u in utilizations)
        total_released = sum(u.released_minutes for u in utilizations)
        total_add_ons = sum(u.add_on_cases for u in utilizations)
        
        # Generate recommendation
        recommendation = self.generate_block_recommendation(
            avg_utilization, template.utilization_target, std_utilization
        )
        
        # Identify trends
        if len(util_rates) >= 4:
            recent_util = np.mean(util_rates[-4:])
            older_util = np.mean(util_rates[:-4])
            trend = "improving" if recent_util > older_util else "declining"
        else:
            trend = "insufficient_data"
        
        return {
            'template_id': template_id,
            'template_name': template.name,
            'specialty': template.specialty,
            'period_blocks': len(utilizations),
            'average_utilization': round(avg_utilization, 3),
            'utilization_std': round(std_utilization, 3),
            'target_utilization': template.utilization_target,
            'average_efficiency': round(avg_efficiency, 1),
            'total_allocated_hours': round(total_allocated / 60, 1),
            'total_used_hours': round(total_used / 60, 1),
            'total_released_hours': round(total_released / 60, 1),
            'total_add_on_cases': total_add_ons,
            'trend': trend,
            'recommendation': recommendation,
            'performance_rating': self.rate_block_performance(avg_utilization, avg_efficiency)
        }
    
    def generate_block_recommendation(self,
                                     avg_utilization: float,
                                     target_utilization: float,
                                     std_utilization: float) -> str:
        """Generate recommendation based on utilization"""
        if avg_utilization < 0.50:
            return "❌ CRITICAL: Consider cancelling or reducing block size by 50%"
        elif avg_utilization < self.utilization_threshold_low:
            reduction_pct = int((1 - avg_utilization / target_utilization) * 100)
            return f"⚠️ LOW: Consider reducing block size by {reduction_pct}% or adjusting release time"
        elif avg_utilization > 0.95:
            return "📈 HIGH: Consider expanding block allocation by 20-30%"
        elif avg_utilization > target_utilization:
            return "✅ EXCELLENT: Block performing above target"
        else:
            return "✅ GOOD: Block performing within target range"
    
    def rate_block_performance(self, avg_utilization: float, avg_efficiency: float) -> str:
        """Rate overall block performance"""
        combined_score = (avg_utilization * 0.6 + avg_efficiency / 100 * 0.4)
        
        if combined_score >= 0.85:
            return "⭐⭐⭐⭐⭐ Excellent"
        elif combined_score >= 0.75:
            return "⭐⭐⭐⭐ Good"
        elif combined_score >= 0.65:
            return "⭐⭐⭐ Fair"
        elif combined_score >= 0.50:
            return "⭐⭐ Poor"
        else:
            return "⭐ Critical"
    
    def export_allocations_csv(self, filepath: str):
        """Export block allocations to CSV"""
        if not self.allocations:
            print("No allocations to export")
            return
        
        df = pd.DataFrame([asdict(a) for a in self.allocations.values()])
        df.to_csv(filepath, index=False)
        print(f"✅ Exported {len(df)} allocations to {filepath}")
    
    def export_templates_json(self, filepath: str):
        """Export block templates to JSON"""
        if not self.templates:
            print("No templates to export")
            return
        
        templates_dict = {tid: asdict(t) for tid, t in self.templates.items()}
        with open(filepath, 'w') as f:
            json.dump(templates_dict, f, indent=2)
        print(f"✅ Exported {len(self.templates)} templates to {filepath}")
    
    def load_templates_json(self, filepath: str):
        """Load block templates from JSON"""
        with open(filepath, 'r') as f:
            templates_dict = json.load(f)
        
        for tid, tdata in templates_dict.items():
            template = BlockTemplate(**tdata)
            self.templates[tid] = template
        
        print(f"✅ Loaded {len(templates_dict)} templates from {filepath}")
    
    def generate_utilization_report(self, output_path: str = None) -> str:
        """
        Generate comprehensive utilization report
        
        Args:
            output_path: Optional file path to save report
        
        Returns:
            Report text
        """
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("BLOCK UTILIZATION REPORT")
        report_lines.append("=" * 80)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"Total Templates: {len(self.templates)}")
        report_lines.append(f"Active Templates: {len([t for t in self.templates.values() if t.active])}")
        report_lines.append(f"Total Allocations: {len(self.allocations)}")
        report_lines.append(f"Utilization Records: {len(self.utilization_history)}")
        report_lines.append("")
        
        # Performance by template
        report_lines.append("BLOCK PERFORMANCE BY TEMPLATE")
        report_lines.append("-" * 80)
        
        for template_id, template in self.templates.items():
            if not template.active:
                continue
            
            perf = self.analyze_block_performance(template_id)
            
            if 'error' in perf or 'warning' in perf:
                continue
            
            report_lines.append(f"\n{template.name} ({template_id})")
            report_lines.append(f"  Specialty: {template.specialty}")
            report_lines.append(f"  Utilization: {perf['average_utilization']:.1%} (target: {perf['target_utilization']:.1%})")
            report_lines.append(f"  Efficiency: {perf['average_efficiency']:.1f}/100")
            report_lines.append(f"  Performance: {perf['performance_rating']}")
            report_lines.append(f"  Trend: {perf['trend']}")
            report_lines.append(f"  Recommendation: {perf['recommendation']}")
        
        report_lines.append("\n" + "=" * 80)
        
        report_text = "\n".join(report_lines)
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(report_text)
            print(f"\n✅ Report saved to {output_path}")
        
        return report_text


# Example usage and testing
if __name__ == "__main__":
    print("Block Architect - Testing Mode")
    print("=" * 60)
    
    # Initialize
    architect = BlockArchitect()
    
    # Create sample block templates
    print("\n1. Creating Block Templates")
    print("-" * 60)
    
    # Orthopedic blocks
    ortho_mon_wed = architect.create_block_template(
        name="Dr. Smith Orthopedic Block",
        specialty="Orthopedic",
        surgeon_id="S001",
        duration_hours=6.0,
        days_of_week=[0, 2],  # Monday, Wednesday
        start_time="07:30",
        release_rule="release_72h",
        priority=8
    )
    
    # Cardiac block
    cardiac_tue_thu = architect.create_block_template(
        name="Cardiac Surgery Block",
        specialty="Cardiac",
        duration_hours=8.0,
        days_of_week=[1, 3],  # Tuesday, Thursday
        start_time="07:00",
        release_rule="no_release",
        priority=10
    )
    
    # General surgery
    general_daily = architect.create_block_template(
        name="General Surgery Block",
        specialty="General",
        duration_hours=4.0,
        days_of_week=[0, 1, 2, 3, 4],  # Mon-Fri
        start_time="13:00",
        release_rule="release_48h",
        priority=6
    )
    
    print(f"\nCreated {len(architect.templates)} templates")
    
    # Optimize allocation
    print("\n2. Optimizing Block Allocation")
    print("-" * 60)
    
    # Mock room availability
    rooms = ['OR1', 'OR2', 'OR3', 'OR4']
    start_date = '2025-11-18'
    dates = [(datetime.strptime(start_date, '%Y-%m-%d') + timedelta(days=i)).strftime('%Y-%m-%d') 
             for i in range(14)]  # 2 weeks
    
    room_avail_data = []
    for room in rooms:
        for date in dates:
            room_avail_data.append({
                'room_id': room,
                'date': date,
                'start_time': '07:00',
                'end_time': '17:00',
                'available_minutes': 600
            })
    
    room_availability = pd.DataFrame(room_avail_data)
    
    # Demand forecast
    demand = {
        'Orthopedic': 24.0,  # hours per week
        'Cardiac': 16.0,
        'General': 20.0
    }
    
    allocations_df = architect.optimize_block_allocation(
        room_availability=room_availability,
        demand_forecast=demand,
        start_date=start_date,
        num_weeks=2,
        time_limit=60
    )
    
    if len(allocations_df) > 0:
        print("\nSample Allocations:")
        print(allocations_df.head(10).to_string())
    
    # Simulate utilization tracking
    print("\n3. Tracking Block Utilization")
    print("-" * 60)
    
    for alloc_id in list(architect.allocations.keys())[:3]:
        # Mock scheduled cases
        mock_cases = pd.DataFrame({
            'case_id': [f'C{i:03d}' for i in range(1, 4)],
            'start_time': ['08:00', '10:30', '13:00'],
            'end_time': ['10:00', '12:30', '15:00'],
            'duration_minutes': [120, 120, 120],
            'specialty': ['Orthopedic', 'Orthopedic', 'Orthopedic'],
            'is_add_on': [False, False, True]
        })
        
        utilization = architect.track_utilization(alloc_id, mock_cases)
        print(f"\nBlock {alloc_id}:")
        print(f"  Utilization: {utilization.utilization_rate:.1%}")
        print(f"  Efficiency: {utilization.efficiency_score:.1f}/100")
        print(f"  Cases: {len(utilization.scheduled_cases)}")
    
    # Generate performance report
    print("\n4. Block Performance Analysis")
    print("-" * 60)
    
    for template_id in architect.templates.keys():
        perf = architect.analyze_block_performance(template_id)
        if 'average_utilization' in perf:
            print(f"\n{perf['template_name']}:")
            print(f"  Utilization: {perf['average_utilization']:.1%}")
            print(f"  Performance: {perf['performance_rating']}")
            print(f"  Recommendation: {perf['recommendation']}")
    
    # Export results
    print("\n5. Exporting Results")
    print("-" * 60)
    
    architect.export_allocations_csv('../outputs/block_allocations.csv')
    architect.export_templates_json('../outputs/block_templates.json')
    
    report = architect.generate_utilization_report('../outputs/block_utilization_report.txt')
    
    print("\n✅ Block Architect testing complete!")
