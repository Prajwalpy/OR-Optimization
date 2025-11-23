"""
Main Runner Script for OR Scheduling Optimization
Complete end-to-end execution
"""

import sys
import os
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(__file__))

from data_generator import ORDataGenerator
from optimizer import ORScheduleOptimizer
from visualizer import ORVisualizer
from utils import generate_summary_report, save_report_to_file


def run_complete_optimization(num_surgeries=50, num_rooms=6, num_days=7, 
                              start_date='2024-01-15', time_limit=120):
    """
    Run complete optimization pipeline
    
    Parameters:
    -----------
    num_surgeries : int
        Number of surgeries to schedule
    num_rooms : int
        Number of operating rooms
    num_days : int
        Number of days to schedule
    start_date : str
        Start date for scheduling
    time_limit : int
        Optimization time limit in seconds
    """
    print("="*70)
    print("OR SCHEDULING OPTIMIZATION - COMPLETE RUN")
    print("="*70)
    print(f"\nParameters:")
    print(f"  Surgeries: {num_surgeries}")
    print(f"  Operating Rooms: {num_rooms}")
    print(f"  Scheduling Days: {num_days}")
    print(f"  Start Date: {start_date}")
    print(f"  Time Limit: {time_limit}s")
    print("\n" + "="*70)
    
    # Step 1: Generate Data
    print("\n[STEP 1/5] Generating Data...")
    print("-"*70)
    
    generator = ORDataGenerator(seed=42)
    data = generator.generate_all_data(
        num_surgeries=num_surgeries,
        num_rooms=num_rooms,
        num_days=num_days,
        start_date=start_date,
        save_to_csv=True
    )
    generator.print_summary(data)
    
    # Step 2: Build Optimization Model
    print("\n[STEP 2/5] Building Optimization Model...")
    print("-"*70)
    
    optimizer = ORScheduleOptimizer(
        data['surgeries'],
        data['or_availability'],
        data['surgeon_availability']
    )
    
    optimizer.build_model()
    
    # Step 3: Solve Optimization
    print("\n[STEP 3/5] Solving Optimization Problem...")
    print("-"*70)
    
    status = optimizer.solve(time_limit=time_limit, verbose=False)
    
    if status != 'Optimal':
        print(f"\n⚠️  Warning: Solution status is '{status}' (not Optimal)")
        print("The schedule may be suboptimal or infeasible.")
    
    optimizer.print_metrics()
    
    # Step 4: Save Results
    print("\n[STEP 4/5] Saving Results...")
    print("-"*70)
    
    schedule = optimizer.get_schedule()
    if schedule is not None:
        optimizer.save_schedule()
        
        # Generate and save report
        metrics = optimizer.get_metrics()
        report = generate_summary_report(schedule, metrics)
        save_report_to_file(report)
        print(f"✓ Report saved")
    else:
        print("✗ No schedule generated")
        return False
    
    # Step 5: Generate Visualizations
    print("\n[STEP 5/5] Generating Visualizations...")
    print("-"*70)
    
    visualizer = ORVisualizer(
        schedule,
        data['or_availability'],
        metrics
    )
    
    visualizer.generate_all_visualizations()
    
    # Final Summary
    print("\n" + "="*70)
    print("OPTIMIZATION COMPLETE!")
    print("="*70)
    print(f"\n✓ Schedule saved to: outputs/optimized_schedule.csv")
    print(f"✓ Report saved to: outputs/optimization_report.txt")
    print(f"✓ Visualizations saved to: outputs/")
    
    print(f"\nKey Results:")
    print(f"  • Scheduled: {metrics['scheduled_surgeries']}/{metrics['total_surgeries']} "
          f"({metrics['scheduled_percentage']:.1f}%)")
    print(f"  • OR Utilization: {metrics['or_utilization_percentage']:.1f}%")
    print(f"  • Average Delay: {metrics['avg_delay_days']:.1f} days")
    print(f"  • Emergency Success: "
          f"{metrics.get('Emergency_percentage', 0):.0f}%")
    
    print("\n" + "="*70)
    
    return True


def quick_test():
    """Run a quick test with minimal data"""
    print("\n🧪 Running Quick Test...")
    print("="*70)
    
    return run_complete_optimization(
        num_surgeries=20,
        num_rooms=4,
        num_days=3,
        start_date='2024-01-15',
        time_limit=60
    )


def full_test():
    """Run a full test with realistic data"""
    print("\n🏥 Running Full Test...")
    print("="*70)
    
    return run_complete_optimization(
        num_surgeries=50,
        num_rooms=6,
        num_days=7,
        start_date='2024-01-15',
        time_limit=120
    )


def stress_test():
    """Run a stress test with large data"""
    print("\n⚡ Running Stress Test...")
    print("="*70)
    
    return run_complete_optimization(
        num_surgeries=100,
        num_rooms=10,
        num_days=14,
        start_date='2024-01-15',
        time_limit=300
    )


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='OR Scheduling Optimization')
    parser.add_argument('--mode', type=str, default='full',
                       choices=['quick', 'full', 'stress', 'custom'],
                       help='Test mode to run')
    parser.add_argument('--surgeries', type=int, default=50,
                       help='Number of surgeries (custom mode)')
    parser.add_argument('--rooms', type=int, default=6,
                       help='Number of ORs (custom mode)')
    parser.add_argument('--days', type=int, default=7,
                       help='Number of days (custom mode)')
    parser.add_argument('--start-date', type=str, default='2024-01-15',
                       help='Start date (YYYY-MM-DD)')
    parser.add_argument('--time-limit', type=int, default=120,
                       help='Optimization time limit (seconds)')
    
    args = parser.parse_args()
    
    try:
        if args.mode == 'quick':
            success = quick_test()
        elif args.mode == 'full':
            success = full_test()
        elif args.mode == 'stress':
            success = stress_test()
        else:  # custom
            success = run_complete_optimization(
                num_surgeries=args.surgeries,
                num_rooms=args.rooms,
                num_days=args.days,
                start_date=args.start_date,
                time_limit=args.time_limit
            )
        
        if success:
            print("\n✅ All tasks completed successfully!")
            print("\nNext steps:")
            print("  1. Review the optimized schedule in outputs/optimized_schedule.csv")
            print("  2. Check the detailed report in outputs/optimization_report.txt")
            print("  3. View visualizations in the outputs/ folder")
            print("  4. Run the Streamlit dashboard: streamlit run app.py")
            sys.exit(0)
        else:
            print("\n❌ Optimization failed!")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
