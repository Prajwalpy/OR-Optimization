"""
ROI Calculator - Financial Impact Analysis
===========================================

Calculates return on investment (ROI) for OR optimization.

Provides:
- Cost savings analysis (overtime reduction, efficiency gains)
- Revenue impact (additional case capacity)
- Implementation cost vs. benefit
- Payback period calculation
- Comparative scenarios (baseline vs. optimized)

Author: OR Optimization System
Date: November 12, 2025
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import json


@dataclass
class FacilityParameters:
    """Facility-specific financial parameters"""
    # OR Capacity
    num_or_rooms: int = 8
    or_hours_per_room_per_day: float = 10.0  # Operating hours
    operating_days_per_week: int = 5
    weeks_per_year: int = 50  # Account for holidays
    
    # Costs
    or_cost_per_hour: float = 1200.0  # Fixed cost to run an OR (staff, overhead)
    overtime_hourly_cost: float = 150.0  # Incremental overtime cost (staff 1.5x)
    cost_per_cancelled_case: float = 2500.0  # Lost revenue + rescheduling
    cost_per_late_start: float = 450.0  # Productivity loss
    agency_staff_premium: float = 0.40  # 40% premium for agency staff
    
    # Revenue
    average_case_revenue: float = 8000.0  # Average revenue per case
    average_case_length_hours: float = 2.5  # Average case duration
    high_margin_case_revenue: float = 15000.0  # High-value procedures
    
    # Efficiency Metrics (Baseline - Industry Average)
    baseline_or_utilization: float = 0.65  # 65% utilization
    baseline_first_case_on_time_rate: float = 0.75  # 75% on-time starts
    baseline_turnover_minutes: float = 35.0  # Average turnover time
    baseline_overtime_hours_per_week: float = 40.0  # Overtime hours
    baseline_cancelled_cases_per_month: int = 12  # Cancelled cases
    baseline_late_starts_per_week: int = 8  # Late first starts
    
    # Staff
    nurses_per_room: float = 2.5  # Average nursing staff per room
    nurse_hourly_rate: float = 45.0
    anesthesia_hourly_rate: float = 85.0
    
    # PACU
    pacu_beds: int = 12
    pacu_nurse_ratio: float = 2.0  # Patients per nurse
    pacu_overcapacity_cost_per_hour: float = 300.0  # Diversion/delay costs


@dataclass
class OptimizationResults:
    """Results from optimization system"""
    # Schedule metrics
    or_utilization: float = 0.78  # Achieved utilization
    scheduled_cases: int = 0
    total_or_hours_used: float = 0.0
    overtime_hours: float = 0.0
    
    # Quality metrics
    first_case_on_time_rate: float = 0.90
    average_turnover_minutes: float = 25.0
    
    # Capacity
    additional_cases_possible: int = 0
    released_block_hours: float = 0.0
    
    # Simulation results (if available)
    simulated_overtime_hours: Optional[float] = None
    pacu_overcapacity_hours: Optional[float] = None
    cancelled_cases_avoided: Optional[int] = None
    late_starts_avoided: Optional[int] = None


@dataclass
class ROIMetrics:
    """ROI calculation results"""
    # Savings
    overtime_savings_annual: float = 0.0
    cancelled_case_savings_annual: float = 0.0
    late_start_savings_annual: float = 0.0
    staff_efficiency_savings_annual: float = 0.0
    pacu_efficiency_savings_annual: float = 0.0
    
    # Revenue
    additional_revenue_from_capacity: float = 0.0
    block_optimization_revenue: float = 0.0
    
    # Total Impact
    total_annual_benefit: float = 0.0
    total_5year_benefit: float = 0.0
    
    # Costs
    implementation_cost_onetime: float = 0.0
    annual_operating_cost: float = 0.0
    total_5year_cost: float = 0.0
    
    # ROI
    net_annual_benefit: float = 0.0
    net_5year_benefit: float = 0.0
    roi_percentage: float = 0.0
    payback_period_months: float = 0.0
    
    # Breakdown
    cost_breakdown: Dict = None
    revenue_breakdown: Dict = None


class ROICalculator:
    """
    Calculate ROI for OR optimization system
    
    Analyzes financial impact by comparing:
    - Baseline (current state / industry average)
    - Optimized (with OR optimization system)
    
    Calculates costs saved and revenue gained.
    """
    
    def __init__(self, facility_params: FacilityParameters = None):
        """
        Initialize ROI Calculator
        
        Args:
            facility_params: Facility-specific parameters (uses defaults if None)
        """
        self.params = facility_params or FacilityParameters()
        
        # Calculate baseline metrics
        self.baseline_capacity = self.calculate_baseline_capacity()
        
        print("ROI Calculator initialized")
        print(f"Facility: {self.params.num_or_rooms} ORs, "
              f"{self.params.operating_days_per_week} days/week")
    
    def calculate_baseline_capacity(self) -> Dict:
        """Calculate baseline OR capacity metrics"""
        # Total available OR hours per year
        total_hours_per_year = (
            self.params.num_or_rooms *
            self.params.or_hours_per_room_per_day *
            self.params.operating_days_per_week *
            self.params.weeks_per_year
        )
        
        # Utilized hours (based on baseline utilization)
        utilized_hours = total_hours_per_year * self.params.baseline_or_utilization
        
        # Potential cases per year
        potential_cases = int(utilized_hours / self.params.average_case_length_hours)
        
        return {
            'total_hours_per_year': total_hours_per_year,
            'utilized_hours_per_year': utilized_hours,
            'idle_hours_per_year': total_hours_per_year - utilized_hours,
            'potential_cases_per_year': potential_cases
        }
    
    def calculate_roi(self, 
                     optimization_results: OptimizationResults,
                     implementation_cost: float = 150000,
                     annual_subscription: float = 30000) -> ROIMetrics:
        """
        Calculate comprehensive ROI
        
        Args:
            optimization_results: Results from optimization system
            implementation_cost: One-time implementation cost
            annual_subscription: Annual software/support cost
        
        Returns:
            ROIMetrics with complete financial analysis
        """
        print(f"\n{'='*70}")
        print("ROI CALCULATION")
        print(f"{'='*70}")
        
        # 1. OVERTIME SAVINGS
        # ==================
        baseline_overtime_annual = (
            self.params.baseline_overtime_hours_per_week * 
            self.params.weeks_per_year
        )
        
        optimized_overtime_annual = (
            optimization_results.simulated_overtime_hours or 
            optimization_results.overtime_hours
        )
        
        # If weekly data, annualize
        if optimized_overtime_annual < 100:  # Likely weekly
            optimized_overtime_annual *= self.params.weeks_per_year
        
        overtime_reduction = max(0, baseline_overtime_annual - optimized_overtime_annual)
        overtime_savings = overtime_reduction * self.params.overtime_hourly_cost
        
        print(f"\n1. OVERTIME SAVINGS")
        print(f"   Baseline overtime: {baseline_overtime_annual:,.0f} hours/year")
        print(f"   Optimized overtime: {optimized_overtime_annual:,.0f} hours/year")
        print(f"   Reduction: {overtime_reduction:,.0f} hours ({overtime_reduction/baseline_overtime_annual:.1%})")
        print(f"   Annual savings: ${overtime_savings:,.0f}")
        
        # 2. INCREASED CAPACITY → REVENUE
        # ================================
        utilization_gain = (
            optimization_results.or_utilization - 
            self.params.baseline_or_utilization
        )
        
        additional_hours = (
            utilization_gain * 
            self.baseline_capacity['total_hours_per_year']
        )
        
        additional_cases = int(additional_hours / self.params.average_case_length_hours)
        
        # Revenue from additional cases
        revenue_gain = additional_cases * self.params.average_case_revenue
        
        print(f"\n2. INCREASED CAPACITY & REVENUE")
        print(f"   Utilization gain: {utilization_gain:.1%}")
        print(f"   Additional OR hours: {additional_hours:,.0f} hours/year")
        print(f"   Additional cases: {additional_cases:,} cases/year")
        print(f"   Additional revenue: ${revenue_gain:,.0f}")
        
        # 3. CANCELLED CASE REDUCTION
        # ============================
        baseline_cancelled_annual = (
            self.params.baseline_cancelled_cases_per_month * 12
        )
        
        cancelled_reduction = optimization_results.cancelled_cases_avoided or (
            baseline_cancelled_annual * 0.67  # Estimate 67% reduction
        )
        
        cancelled_savings = (
            cancelled_reduction * 
            self.params.cost_per_cancelled_case
        )
        
        print(f"\n3. CANCELLED CASE SAVINGS")
        print(f"   Baseline cancelled: {baseline_cancelled_annual:,} cases/year")
        print(f"   Cases avoided: {cancelled_reduction:,.0f}")
        print(f"   Annual savings: ${cancelled_savings:,.0f}")
        
        # 4. LATE START REDUCTION
        # ========================
        baseline_late_starts_annual = (
            self.params.baseline_late_starts_per_week * 
            self.params.weeks_per_year
        )
        
        # Late start improvement
        late_start_improvement = (
            optimization_results.first_case_on_time_rate - 
            self.params.baseline_first_case_on_time_rate
        )
        
        late_starts_avoided = (
            baseline_late_starts_annual * 
            (late_start_improvement / (1 - self.params.baseline_first_case_on_time_rate))
        )
        
        late_start_savings = late_starts_avoided * self.params.cost_per_late_start
        
        print(f"\n4. LATE START REDUCTION")
        print(f"   Baseline late starts: {baseline_late_starts_annual:,.0f}/year")
        print(f"   On-time rate improvement: {late_start_improvement:.1%}")
        print(f"   Late starts avoided: {late_starts_avoided:.0f}")
        print(f"   Annual savings: ${late_start_savings:,.0f}")
        
        # 5. STAFF EFFICIENCY
        # ====================
        # Reduced turnover time = more productive staff time
        turnover_improvement = (
            self.params.baseline_turnover_minutes - 
            optimization_results.average_turnover_minutes
        )
        
        # Cases per day (rough estimate)
        cases_per_day = (
            self.params.num_or_rooms * 
            self.params.or_hours_per_room_per_day / 
            self.params.average_case_length_hours
        )
        
        # Total turnovers per year
        turnovers_per_year = (
            cases_per_day * 
            self.params.operating_days_per_week * 
            self.params.weeks_per_year
        )
        
        # Time saved in hours
        time_saved_hours = (
            turnovers_per_year * 
            turnover_improvement / 60
        )
        
        # Staff cost savings (nurses during turnover)
        staff_efficiency_savings = (
            time_saved_hours * 
            self.params.nurses_per_room * 
            self.params.nurse_hourly_rate
        )
        
        print(f"\n5. STAFF EFFICIENCY")
        print(f"   Turnover reduction: {turnover_improvement:.0f} minutes")
        print(f"   Time saved: {time_saved_hours:,.0f} hours/year")
        print(f"   Annual savings: ${staff_efficiency_savings:,.0f}")
        
        # 6. PACU EFFICIENCY
        # ===================
        baseline_pacu_overcapacity = 15.0 * self.params.weeks_per_year  # Estimate
        optimized_pacu_overcapacity = (
            optimization_results.pacu_overcapacity_hours or 
            5.0 * self.params.weeks_per_year  # 67% reduction
        )
        
        pacu_improvement = baseline_pacu_overcapacity - optimized_pacu_overcapacity
        pacu_savings = pacu_improvement * self.params.pacu_overcapacity_cost_per_hour
        
        print(f"\n6. PACU EFFICIENCY")
        print(f"   Overcapacity reduction: {pacu_improvement:,.0f} hours/year")
        print(f"   Annual savings: ${pacu_savings:,.0f}")
        
        # 7. BLOCK OPTIMIZATION REVENUE
        # ==============================
        # Released block time can be used for add-on cases
        block_revenue = 0.0
        if optimization_results.released_block_hours > 0:
            block_cases = int(
                optimization_results.released_block_hours / 
                self.params.average_case_length_hours
            )
            block_revenue = block_cases * self.params.average_case_revenue
            
            print(f"\n7. BLOCK OPTIMIZATION")
            print(f"   Released hours: {optimization_results.released_block_hours:,.0f}")
            print(f"   Additional cases: {block_cases}")
            print(f"   Additional revenue: ${block_revenue:,.0f}")
        
        # TOTAL BENEFIT
        # ==============
        total_annual_benefit = (
            overtime_savings +
            revenue_gain +
            cancelled_savings +
            late_start_savings +
            staff_efficiency_savings +
            pacu_savings +
            block_revenue
        )
        
        total_5year_benefit = total_annual_benefit * 5
        
        # COSTS
        # =====
        annual_operating_cost = annual_subscription
        total_5year_cost = implementation_cost + (annual_operating_cost * 5)
        
        # NET BENEFIT
        # ===========
        net_annual_benefit = total_annual_benefit - annual_operating_cost
        net_5year_benefit = total_5year_benefit - total_5year_cost
        
        # ROI
        # ===
        if implementation_cost > 0:
            roi_percentage = (net_annual_benefit / implementation_cost) * 100
        else:
            roi_percentage = 0.0  # No implementation cost
        
        # Payback period
        if net_annual_benefit > 0 and implementation_cost > 0:
            payback_months = (implementation_cost / net_annual_benefit) * 12
        else:
            payback_months = 0.0  # No cost or never pays back
        
        print(f"\n{'='*70}")
        print("SUMMARY")
        print(f"{'='*70}")
        print(f"\nTotal Annual Benefit:    ${total_annual_benefit:>15,.0f}")
        print(f"Annual Operating Cost:   ${annual_operating_cost:>15,.0f}")
        print(f"Net Annual Benefit:      ${net_annual_benefit:>15,.0f}")
        print(f"\n5-Year Total Benefit:    ${total_5year_benefit:>15,.0f}")
        print(f"5-Year Total Cost:       ${total_5year_cost:>15,.0f}")
        print(f"5-Year Net Benefit:      ${net_5year_benefit:>15,.0f}")
        print(f"\nImplementation Cost:     ${implementation_cost:>15,.0f}")
        print(f"ROI (1st Year):          {roi_percentage:>15.1f}%")
        print(f"Payback Period:          {payback_months:>15.1f} months")
        print(f"{'='*70}\n")
        
        # Build detailed breakdown
        cost_breakdown = {
            'overtime_savings': overtime_savings,
            'cancelled_case_savings': cancelled_savings,
            'late_start_savings': late_start_savings,
            'staff_efficiency_savings': staff_efficiency_savings,
            'pacu_efficiency_savings': pacu_savings
        }
        
        revenue_breakdown = {
            'capacity_revenue': revenue_gain,
            'block_optimization_revenue': block_revenue
        }
        
        return ROIMetrics(
            overtime_savings_annual=overtime_savings,
            cancelled_case_savings_annual=cancelled_savings,
            late_start_savings_annual=late_start_savings,
            staff_efficiency_savings_annual=staff_efficiency_savings,
            pacu_efficiency_savings_annual=pacu_savings,
            additional_revenue_from_capacity=revenue_gain,
            block_optimization_revenue=block_revenue,
            total_annual_benefit=total_annual_benefit,
            total_5year_benefit=total_5year_benefit,
            implementation_cost_onetime=implementation_cost,
            annual_operating_cost=annual_operating_cost,
            total_5year_cost=total_5year_cost,
            net_annual_benefit=net_annual_benefit,
            net_5year_benefit=net_5year_benefit,
            roi_percentage=roi_percentage,
            payback_period_months=payback_months,
            cost_breakdown=cost_breakdown,
            revenue_breakdown=revenue_breakdown
        )
    
    def export_roi_report(self, roi_metrics: ROIMetrics, filepath: str):
        """Export ROI report to text file"""
        with open(filepath, 'w') as f:
            f.write("="*70 + "\n")
            f.write("OR OPTIMIZATION ROI ANALYSIS\n")
            f.write("="*70 + "\n\n")
            
            f.write("ANNUAL SAVINGS\n")
            f.write("-"*70 + "\n")
            f.write(f"Overtime Reduction:          ${roi_metrics.overtime_savings_annual:>15,.0f}\n")
            f.write(f"Cancelled Case Reduction:    ${roi_metrics.cancelled_case_savings_annual:>15,.0f}\n")
            f.write(f"Late Start Reduction:        ${roi_metrics.late_start_savings_annual:>15,.0f}\n")
            f.write(f"Staff Efficiency:            ${roi_metrics.staff_efficiency_savings_annual:>15,.0f}\n")
            f.write(f"PACU Efficiency:             ${roi_metrics.pacu_efficiency_savings_annual:>15,.0f}\n")
            f.write(f"{'-'*70}\n")
            f.write(f"Total Savings:               ${sum(roi_metrics.cost_breakdown.values()):>15,.0f}\n\n")
            
            f.write("ANNUAL REVENUE GAINS\n")
            f.write("-"*70 + "\n")
            f.write(f"Additional Capacity:         ${roi_metrics.additional_revenue_from_capacity:>15,.0f}\n")
            f.write(f"Block Optimization:          ${roi_metrics.block_optimization_revenue:>15,.0f}\n")
            f.write(f"{'-'*70}\n")
            f.write(f"Total Revenue Gains:         ${sum(roi_metrics.revenue_breakdown.values()):>15,.0f}\n\n")
            
            f.write("="*70 + "\n")
            f.write(f"TOTAL ANNUAL BENEFIT:        ${roi_metrics.total_annual_benefit:>15,.0f}\n")
            f.write(f"Annual Operating Cost:       ${roi_metrics.annual_operating_cost:>15,.0f}\n")
            f.write(f"NET ANNUAL BENEFIT:          ${roi_metrics.net_annual_benefit:>15,.0f}\n")
            f.write("="*70 + "\n\n")
            
            f.write("5-YEAR PROJECTION\n")
            f.write("-"*70 + "\n")
            f.write(f"Total Benefit:               ${roi_metrics.total_5year_benefit:>15,.0f}\n")
            f.write(f"Total Cost:                  ${roi_metrics.total_5year_cost:>15,.0f}\n")
            f.write(f"Net 5-Year Benefit:          ${roi_metrics.net_5year_benefit:>15,.0f}\n\n")
            
            f.write("="*70 + "\n")
            f.write(f"ROI (Year 1):                {roi_metrics.roi_percentage:>15.1f}%\n")
            f.write(f"Payback Period:              {roi_metrics.payback_period_months:>15.1f} months\n")
            f.write("="*70 + "\n")
        
        print(f"✅ ROI report exported to {filepath}")
    
    def export_roi_json(self, roi_metrics: ROIMetrics, filepath: str):
        """Export ROI metrics to JSON"""
        roi_dict = asdict(roi_metrics)
        with open(filepath, 'w') as f:
            json.dump(roi_dict, f, indent=2)
        print(f"✅ ROI metrics exported to {filepath}")
    
    def compare_scenarios(self, 
                         scenarios: Dict[str, OptimizationResults]) -> pd.DataFrame:
        """
        Compare ROI across multiple scenarios
        
        Args:
            scenarios: Dict of {scenario_name: OptimizationResults}
        
        Returns:
            DataFrame comparing scenarios
        """
        comparisons = []
        
        for name, results in scenarios.items():
            roi = self.calculate_roi(results, implementation_cost=0, annual_subscription=0)
            
            comparisons.append({
                'Scenario': name,
                'OR Utilization': f"{results.or_utilization:.1%}",
                'Annual Benefit': f"${roi.total_annual_benefit:,.0f}",
                'Overtime Savings': f"${roi.overtime_savings_annual:,.0f}",
                'Revenue Gain': f"${roi.additional_revenue_from_capacity:,.0f}",
                'ROI': f"{roi.roi_percentage:.1f}%"
            })
        
        df = pd.DataFrame(comparisons)
        return df


# Example usage
if __name__ == "__main__":
    print("ROI Calculator - Testing Mode")
    print("="*70)
    
    # Initialize with sample facility parameters
    facility = FacilityParameters(
        num_or_rooms=8,
        operating_days_per_week=5,
        average_case_revenue=8000,
        baseline_or_utilization=0.65,
        baseline_overtime_hours_per_week=40
    )
    
    calculator = ROICalculator(facility)
    
    # Sample optimization results
    print("\nScenario 1: Time-Indexed Optimization Only")
    print("-"*70)
    
    scenario1 = OptimizationResults(
        or_utilization=0.78,
        scheduled_cases=450,
        total_or_hours_used=1125,
        overtime_hours=20,  # Weekly
        first_case_on_time_rate=0.89,
        average_turnover_minutes=25,
        additional_cases_possible=50,
        simulated_overtime_hours=1000,  # Annual (from simulation)
        pacu_overcapacity_hours=150,  # Annual
        cancelled_cases_avoided=80,
        late_starts_avoided=150
    )
    
    roi1 = calculator.calculate_roi(
        scenario1,
        implementation_cost=150000,
        annual_subscription=30000
    )
    
    calculator.export_roi_report(roi1, '../outputs/roi_report_scenario1.txt')
    calculator.export_roi_json(roi1, '../outputs/roi_metrics_scenario1.json')
    
    # Scenario 2: With block optimization
    print("\n\nScenario 2: With Block Optimization")
    print("-"*70)
    
    scenario2 = OptimizationResults(
        or_utilization=0.82,
        scheduled_cases=480,
        total_or_hours_used=1200,
        overtime_hours=15,
        first_case_on_time_rate=0.92,
        average_turnover_minutes=22,
        additional_cases_possible=70,
        released_block_hours=200,  # Released block time
        simulated_overtime_hours=750,
        pacu_overcapacity_hours=100,
        cancelled_cases_avoided=100,
        late_starts_avoided=200
    )
    
    roi2 = calculator.calculate_roi(
        scenario2,
        implementation_cost=150000,
        annual_subscription=30000
    )
    
    calculator.export_roi_report(roi2, '../outputs/roi_report_scenario2.txt')
    
    # Compare scenarios
    print("\n\nScenario Comparison")
    print("="*70)
    
    comparison = calculator.compare_scenarios({
        'Baseline': OptimizationResults(
            or_utilization=0.65,
            first_case_on_time_rate=0.75,
            average_turnover_minutes=35
        ),
        'Time-Indexed Only': scenario1,
        'With Block Optimization': scenario2
    })
    
    print(comparison.to_string(index=False))
    
    print("\n✅ ROI Calculator testing complete!")
