"""
Run OR Scheduling Optimization with Custom CSV Files
Simple command-line interface for uploading and running your own data
"""

import sys
import argparse
import pandas as pd
from pathlib import Path

from opt_daily_times import TimeIndexedOROptimizer
from sim_engine import ORDigitalTwin
from turnover_config import load_turnover_config
from csv_adapter import validate_and_adapt_csvs
import json


def validate_csv_files(surgeries_path, or_avail_path, surgeon_avail_path):
    """Validate that CSV files exist and have required columns"""
    
    errors = []
    
    # Check surgeries CSV
    if not Path(surgeries_path).exists():
        errors.append(f"Surgeries file not found: {surgeries_path}")
    else:
        try:
            surgeries = pd.read_csv(surgeries_path)
            required_cols = ['surgery_id', 'patient_id', 'surgery_type', 'surgeon', 
                           'expected_duration', 'priority', 'requested_date']
            missing = [col for col in required_cols if col not in surgeries.columns]
            if missing:
                errors.append(f"Surgeries CSV missing columns: {missing}")
        except Exception as e:
            errors.append(f"Error reading surgeries CSV: {e}")
    
    # Check OR availability CSV
    if not Path(or_avail_path).exists():
        errors.append(f"OR availability file not found: {or_avail_path}")
    else:
        try:
            or_avail = pd.read_csv(or_avail_path)
            required_cols = ['room_id', 'date', 'start_time', 'end_time', 'available_minutes']
            missing = [col for col in required_cols if col not in or_avail.columns]
            if missing:
                errors.append(f"OR availability CSV missing columns: {missing}")
        except Exception as e:
            errors.append(f"Error reading OR availability CSV: {e}")
    
    # Check surgeon availability CSV
    if not Path(surgeon_avail_path).exists():
        errors.append(f"Surgeon availability file not found: {surgeon_avail_path}")
    else:
        try:
            surgeon_avail = pd.read_csv(surgeon_avail_path)
            required_cols = ['surgeon', 'date', 'available_hours']
            missing = [col for col in required_cols if col not in surgeon_avail.columns]
            if missing:
                errors.append(f"Surgeon availability CSV missing columns: {missing}")
        except Exception as e:
            errors.append(f"Error reading surgeon availability CSV: {e}")
    
    return errors


def run_optimization_from_csv(
    surgeries_csv,
    or_availability_csv,
    surgeon_availability_csv,
    output_schedule='../outputs/custom_schedule.csv',
    output_kpis='../outputs/custom_kpis.json',
    slot_minutes=15,
    opt_time_limit=300,
    run_simulation=False,
    sim_replications=1000,
    pacu_beds=12
):
    """
    Run optimization with custom CSV files
    
    Parameters:
    -----------
    surgeries_csv : str
        Path to surgeries CSV file
    or_availability_csv : str
        Path to OR availability CSV file
    surgeon_availability_csv : str
        Path to surgeon availability CSV file
    output_schedule : str
        Path to save optimized schedule
    output_kpis : str
        Path to save KPIs (JSON)
    slot_minutes : int
        Time slot size (15 or 30 minutes)
    opt_time_limit : int
        Optimization time limit in seconds
    run_simulation : bool
        Whether to run Monte Carlo simulation validation
    sim_replications : int
        Number of simulation replications
    pacu_beds : int
        Number of PACU beds for simulation
    """
    
    print("="*80)
    print("OR SCHEDULING OPTIMIZATION WITH CUSTOM DATA")
    print("="*80)
    
    # Validate CSV files
    print("\n[Step 1/4] Validating CSV files...")
    errors = validate_csv_files(surgeries_csv, or_availability_csv, surgeon_availability_csv)
    
    if errors:
        print("\n❌ Validation errors:")
        for error in errors:
            print(f"  • {error}")
        return None
    
    print("✅ All CSV files validated")
    
    # Load data
    print("\n[Step 2/4] Loading and adapting data from CSV files...")
    raw_surgeries = pd.read_csv(surgeries_csv)
    raw_or_availability = pd.read_csv(or_availability_csv)
    raw_surgeon_availability = pd.read_csv(surgeon_availability_csv)
    
    print(f"  Loaded {len(raw_surgeries)} surgeries")
    print(f"  Loaded {len(raw_or_availability)} OR availability records")
    print(f"  Loaded {len(raw_surgeon_availability)} surgeon availability records")
    
    # Try to adapt schema if needed
    print("\n  Checking CSV schema...")
    if 'case_id' in raw_surgeries.columns:
        print("  Detected custom schema - adapting to optimizer format...")
        surgeries, or_availability, surgeon_availability, adapt_errors = validate_and_adapt_csvs(
            raw_surgeries, raw_or_availability, raw_surgeon_availability
        )
        
        if adapt_errors:
            print("\n❌ Schema adaptation errors:")
            for error in adapt_errors:
                print(f"  • {error}")
            return None
        
        print("  ✅ Schema adapted successfully")
    else:
        print("  Standard schema detected - using as-is")
        surgeries = raw_surgeries
        or_availability = raw_or_availability
        surgeon_availability = raw_surgeon_availability
    
    # Run optimization
    print("\n[Step 3/4] Running optimization...")
    print(f"  Slot size: {slot_minutes} minutes")
    print(f"  Time limit: {opt_time_limit} seconds")
    
    # Load configuration
    turnover_config = load_turnover_config()
    
    opt_config = {
        'slot_minutes': slot_minutes,
        'turnover_by_specialty': turnover_config.get('turnover_matrix', {}),
        'shift_end_by_room': turnover_config.get('shift_end_by_room', {}),
        'alpha_overtime': 100.0,
        'beta_idle': 10.0,
        'gamma_tardiness': 50.0
    }
    
    optimizer = TimeIndexedOROptimizer(
        surgeries,
        or_availability,
        surgeon_availability,
        opt_config
    )
    
    optimizer.build_model()
    status = optimizer.solve(time_limit=opt_time_limit, verbose=False)
    
    if status not in ['Optimal', 'Feasible']:
        print(f"\n⚠️  Warning: Optimization status is '{status}'")
    
    schedule = optimizer.get_schedule()
    metrics = optimizer.get_detailed_metrics()
    
    if schedule is None or len(schedule) == 0:
        print("\n❌ No schedule generated")
        return None
    
    # Save results
    optimizer.save_schedule(output_schedule)
    
    print(f"\n📊 Optimization Results:")
    print(f"  Scheduled: {metrics['scheduled_surgeries']}/{metrics['total_surgeries']} "
          f"({metrics['scheduled_percentage']:.1f}%)")
    print(f"  Deterministic Overtime: {metrics['total_overtime_hours']:.1f} hours")
    print(f"  OR Utilization: {metrics['or_utilization_percentage']:.1f}%")
    print(f"\n✅ Schedule saved to: {output_schedule}")
    
    # Optional: Run simulation
    if run_simulation:
        print("\n[Step 4/4] Running Monte Carlo simulation...")
        print(f"  Replications: {sim_replications}")
        print(f"  PACU beds: {pacu_beds}")
        
        num_rooms = or_availability['room_id'].nunique()
        
        sim_config = {
            'num_or_rooms': num_rooms,
            'num_pacu_beds': pacu_beds,
            'num_anesthesia_teams': min(8, num_rooms + 2),
            'duration_cv': 0.20,
            'pre_op_duration_mean': 30,
            'pre_op_duration_std': 10
        }
        
        simulator = ORDigitalTwin(schedule, sim_config)
        sim_results = simulator.run_monte_carlo(num_replications=sim_replications)
        
        # Save simulation results
        simulator.save_results(sim_results, output_kpis)
        
        print(f"\n📊 Simulation Results:")
        print(f"  Overtime: {sim_results['overtime_minutes']['mean']:.1f} min "
              f"(95% CI: [{sim_results['overtime_minutes']['ci_95_lower']:.1f}, "
              f"{sim_results['overtime_minutes']['ci_95_upper']:.1f}])")
        print(f"  On-Time First Case: {sim_results['on_time_first_case_rate']['mean']*100:.1f}%")
        print(f"  PACU Peak: {sim_results['pacu_peak_occupancy']['mean']:.1f} / {pacu_beds} beds")
        print(f"\n✅ KPIs saved to: {output_kpis}")
    
    print("\n" + "="*80)
    print("✅ Complete!")
    print("="*80)
    
    return {
        'schedule': schedule,
        'metrics': metrics,
        'simulation': sim_results if run_simulation else None
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Run OR Scheduling Optimization with Custom CSV Files',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example usage:
  # Basic optimization only
  python run_with_csv.py surgeries.csv or_availability.csv surgeon_availability.csv
  
  # With simulation validation
  python run_with_csv.py surgeries.csv or_availability.csv surgeon_availability.csv --simulate
  
  # Custom parameters
  python run_with_csv.py surgeries.csv or_availability.csv surgeon_availability.csv \\
    --slot-minutes 30 \\
    --opt-time-limit 600 \\
    --simulate \\
    --sim-reps 2000 \\
    --pacu-beds 15

CSV File Requirements:
  
  surgeries.csv must have columns:
    - surgery_id, patient_id, surgery_type, surgeon, expected_duration, 
      priority, requested_date, total_time
  
  or_availability.csv must have columns:
    - room_id, date, start_time, end_time, available_minutes
  
  surgeon_availability.csv must have columns:
    - surgeon, date, available_hours
        """
    )
    
    parser.add_argument('surgeries', help='Path to surgeries CSV file')
    parser.add_argument('or_availability', help='Path to OR availability CSV file')
    parser.add_argument('surgeon_availability', help='Path to surgeon availability CSV file')
    
    parser.add_argument('--output-schedule', default='../outputs/custom_schedule.csv',
                       help='Path to save optimized schedule (default: ../outputs/custom_schedule.csv)')
    parser.add_argument('--output-kpis', default='../outputs/custom_kpis.json',
                       help='Path to save KPIs (default: ../outputs/custom_kpis.json)')
    
    parser.add_argument('--slot-minutes', type=int, default=15, choices=[15, 30],
                       help='Time slot size in minutes (default: 15)')
    parser.add_argument('--opt-time-limit', type=int, default=300,
                       help='Optimization time limit in seconds (default: 300)')
    
    parser.add_argument('--simulate', action='store_true',
                       help='Run Monte Carlo simulation validation')
    parser.add_argument('--sim-reps', type=int, default=1000,
                       help='Number of simulation replications (default: 1000)')
    parser.add_argument('--pacu-beds', type=int, default=12,
                       help='Number of PACU beds for simulation (default: 12)')
    
    args = parser.parse_args()
    
    try:
        results = run_optimization_from_csv(
            surgeries_csv=args.surgeries,
            or_availability_csv=args.or_availability,
            surgeon_availability_csv=args.surgeon_availability,
            output_schedule=args.output_schedule,
            output_kpis=args.output_kpis,
            slot_minutes=args.slot_minutes,
            opt_time_limit=args.opt_time_limit,
            run_simulation=args.simulate,
            sim_replications=args.sim_reps,
            pacu_beds=args.pacu_beds
        )
        
        if results:
            print("\n✅ Success! Check output files for results.")
        else:
            print("\n❌ Failed to generate schedule.")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
