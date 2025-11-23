"""
Digital Twin Simulation for OR Scheduling
SimPy-based discrete event simulation for Pre-Op → OR → PACU flow
Runs Monte Carlo simulations to generate KPIs with confidence intervals
"""

import simpy
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from scipy import stats
import json


class ORDigitalTwin:
    """
    Digital twin simulation of OR operations
    
    Simulates:
    - Pre-Op preparation
    - OR procedure
    - PACU recovery
    - Resource constraints (rooms, staff, beds)
    """
    
    def __init__(self, schedule_df, config=None):
        """
        Initialize digital twin
        
        Parameters:
        -----------
        schedule_df : pd.DataFrame
            Optimized schedule with start times
        config : dict
            Simulation configuration
        """
        self.schedule = schedule_df.copy()
        self.config = config or self._default_config()
        
        # Resources
        self.num_or_rooms = self.config.get('num_or_rooms', 6)
        self.num_pacu_beds = self.config.get('num_pacu_beds', 12)
        self.num_anesthesia_teams = self.config.get('num_anesthesia_teams', 8)
        
        # Duration variability (coefficient of variation)
        self.duration_cv = self.config.get('duration_cv', 0.20)  # 20% CV
        
        # PACU recovery times by surgery type (mean ± std in minutes)
        self.pacu_recovery_times = self.config.get('pacu_recovery_times', {
            'Cardiac': {'mean': 120, 'std': 30},
            'Orthopedic': {'mean': 90, 'std': 20},
            'General': {'mean': 60, 'std': 15},
            'Neurosurgery': {'mean': 150, 'std': 40},
            'Plastic': {'mean': 75, 'std': 18},
            'Vascular': {'mean': 100, 'std': 25},
            'Thoracic': {'mean': 110, 'std': 28},
            'ENT': {'mean': 45, 'std': 12},
            'Ophthalmology': {'mean': 30, 'std': 8},
            'Urology': {'mean': 70, 'std': 18}
        })
        
        # Metrics storage
        self.metrics = []
        
    def _default_config(self):
        """Default simulation configuration"""
        return {
            'num_or_rooms': 6,
            'num_pacu_beds': 12,
            'num_anesthesia_teams': 8,
            'duration_cv': 0.20,
            'pre_op_duration_mean': 30,
            'pre_op_duration_std': 10
        }
    
    def _sample_duration(self, mean_duration, cv=None):
        """
        Sample actual duration from lognormal distribution
        
        Parameters:
        -----------
        mean_duration : float
            Mean duration in minutes
        cv : float
            Coefficient of variation (default from config)
            
        Returns:
        --------
        float
            Sampled duration
        """
        if cv is None:
            cv = self.duration_cv
        
        # Lognormal parameters
        sigma = np.sqrt(np.log(1 + cv**2))
        mu = np.log(mean_duration) - 0.5 * sigma**2
        
        return np.random.lognormal(mu, sigma)
    
    def _sample_pacu_time(self, surgery_type):
        """Sample PACU recovery time"""
        params = self.pacu_recovery_times.get(surgery_type, {'mean': 60, 'std': 15})
        # Use gamma distribution (positive, right-skewed)
        mean = params['mean']
        std = params['std']
        
        # Gamma parameters
        shape = (mean / std) ** 2
        scale = std ** 2 / mean
        
        return np.random.gamma(shape, scale)
    
    def surgery_process(self, env, surgery, or_rooms, anesthesia_teams, pacu_beds, metrics):
        """
        Simulate a single surgery process
        
        Process flow:
        1. Pre-Op preparation
        2. Acquire resources (OR room, anesthesia team)
        3. Perform surgery
        4. Release OR and anesthesia
        5. PACU recovery
        6. Release PACU bed
        """
        surgery_id = surgery['surgery_id']
        scheduled_start_str = surgery.get('start_datetime', surgery.get('scheduled_date', ''))
        
        # Parse scheduled start time
        try:
            if 'start_datetime' in surgery and surgery['start_datetime']:
                scheduled_start = datetime.strptime(str(surgery['start_datetime']), '%Y-%m-%d %H:%M')
            else:
                # Fallback to date only
                scheduled_start = datetime.strptime(str(surgery['scheduled_date']), '%Y-%m-%d')
                scheduled_start = scheduled_start.replace(hour=7, minute=0)
        except:
            scheduled_start = datetime.now().replace(hour=7, minute=0)
        
        # Convert to simulation time (minutes from start of day)
        day_start = scheduled_start.replace(hour=0, minute=0, second=0)
        scheduled_time = (scheduled_start - day_start).total_seconds() / 60
        
        # Wait until scheduled time
        yield env.timeout(max(0, scheduled_time - env.now))
        
        # Record actual start
        actual_start = env.now
        
        # Pre-Op preparation
        pre_op_duration = max(5, np.random.normal(
            self.config.get('pre_op_duration_mean', 30),
            self.config.get('pre_op_duration_std', 10)
        ))
        yield env.timeout(pre_op_duration)
        
        # Request OR room and anesthesia team
        or_request_time = env.now
        
        with or_rooms.request() as or_req, anesthesia_teams.request() as anes_req:
            yield or_req & anes_req
            
            or_acquired_time = env.now
            or_wait_time = or_acquired_time - or_request_time
            
            # Sample actual surgery duration
            planned_duration = surgery['total_time']
            actual_duration = self._sample_duration(planned_duration)
            
            # Perform surgery
            yield env.timeout(actual_duration)
            
            or_end_time = env.now
        
        # Request PACU bed
        pacu_request_time = env.now
        
        with pacu_beds.request() as pacu_req:
            yield pacu_req
            
            pacu_acquired_time = env.now
            pacu_wait_time = pacu_acquired_time - pacu_request_time
            
            # PACU recovery
            pacu_duration = self._sample_pacu_time(surgery['surgery_type'])
            yield env.timeout(pacu_duration)
            
            pacu_end_time = env.now
        
        # Record metrics
        metrics.append({
            'surgery_id': surgery_id,
            'surgery_type': surgery['surgery_type'],
            'scheduled_start': scheduled_time,
            'actual_start': actual_start,
            'or_wait_time': or_wait_time,
            'or_start': or_acquired_time,
            'or_end': or_end_time,
            'planned_duration': planned_duration,
            'actual_duration': actual_duration,
            'pacu_wait_time': pacu_wait_time,
            'pacu_start': pacu_acquired_time,
            'pacu_end': pacu_end_time,
            'pacu_duration': pacu_duration,
            'total_time': pacu_end_time - actual_start,
            'priority': surgery['priority']
        })
    
    def run_simulation(self, random_seed=None):
        """
        Run a single simulation replication
        
        Parameters:
        -----------
        random_seed : int
            Random seed for reproducibility
            
        Returns:
        --------
        dict
            Simulation metrics
        """
        if random_seed is not None:
            np.random.seed(random_seed)
        
        # Create SimPy environment
        env = simpy.Environment()
        
        # Create resources
        or_rooms = simpy.Resource(env, capacity=self.num_or_rooms)
        anesthesia_teams = simpy.Resource(env, capacity=self.num_anesthesia_teams)
        pacu_beds = simpy.Resource(env, capacity=self.num_pacu_beds)
        
        # Metrics storage for this replication
        replication_metrics = []
        
        # Schedule all surgeries
        for _, surgery in self.schedule.iterrows():
            env.process(self.surgery_process(
                env, surgery, or_rooms, anesthesia_teams, pacu_beds, replication_metrics
            ))
        
        # Run simulation (24 hours = 1440 minutes)
        env.run(until=1440)
        
        # Calculate summary metrics for this replication
        if not replication_metrics:
            return self._empty_metrics()
        
        df_metrics = pd.DataFrame(replication_metrics)
        
        # Calculate KPIs
        kpis = self._calculate_kpis(df_metrics)
        
        return kpis
    
    def _calculate_kpis(self, df_metrics):
        """Calculate KPIs from simulation metrics"""
        kpis = {}
        
        # On-time first-case starts (within 15 minutes of scheduled)
        first_cases = df_metrics.groupby('surgery_type').first()
        on_time = np.abs(first_cases['actual_start'] - first_cases['scheduled_start']) <= 15
        kpis['on_time_first_case_rate'] = on_time.mean() if len(on_time) > 0 else 0
        
        # Throughput
        kpis['total_cases_completed'] = len(df_metrics)
        
        # OR utilization
        total_or_time = df_metrics['actual_duration'].sum()
        available_or_time = self.num_or_rooms * 10 * 60  # 10 hours per room
        kpis['or_utilization'] = (total_or_time / available_or_time) if available_or_time > 0 else 0
        
        # Average wait times
        kpis['avg_or_wait_minutes'] = df_metrics['or_wait_time'].mean()
        kpis['avg_pacu_wait_minutes'] = df_metrics['pacu_wait_time'].mean()
        
        # Overtime (cases finishing after 17:00 = 600 minutes from 7am)
        shift_end = 10 * 60  # 17:00 in minutes from 07:00
        overtime_cases = df_metrics[df_metrics['or_end'] > shift_end]
        kpis['overtime_minutes'] = (overtime_cases['or_end'] - shift_end).sum() if len(overtime_cases) > 0 else 0
        kpis['num_overtime_cases'] = len(overtime_cases)
        
        # PACU metrics
        # Approximate peak PACU occupancy by sampling
        pacu_occupancy = []
        for t in range(0, 1440, 15):  # Sample every 15 minutes
            occupied = ((df_metrics['pacu_start'] <= t) & (df_metrics['pacu_end'] > t)).sum()
            pacu_occupancy.append(occupied)
        
        kpis['pacu_peak_occupancy'] = max(pacu_occupancy) if pacu_occupancy else 0
        kpis['pacu_avg_occupancy'] = np.mean(pacu_occupancy) if pacu_occupancy else 0
        kpis['pacu_over_capacity'] = max(0, kpis['pacu_peak_occupancy'] - self.num_pacu_beds)
        
        # Idle time (simplified)
        kpis['idle_time_minutes'] = max(0, available_or_time - total_or_time)
        
        return kpis
    
    def _empty_metrics(self):
        """Return empty metrics structure"""
        return {
            'on_time_first_case_rate': 0,
            'total_cases_completed': 0,
            'or_utilization': 0,
            'avg_or_wait_minutes': 0,
            'avg_pacu_wait_minutes': 0,
            'overtime_minutes': 0,
            'num_overtime_cases': 0,
            'pacu_peak_occupancy': 0,
            'pacu_avg_occupancy': 0,
            'pacu_over_capacity': 0,
            'idle_time_minutes': 0
        }
    
    def run_monte_carlo(self, num_replications=1000, parallel=False):
        """
        Run Monte Carlo simulation with multiple replications
        
        Parameters:
        -----------
        num_replications : int
            Number of simulation replications
        parallel : bool
            Whether to run in parallel (future enhancement)
            
        Returns:
        --------
        dict
            Aggregated KPIs with mean and 95% confidence intervals
        """
        print(f"\nRunning Monte Carlo simulation with {num_replications} replications...")
        
        all_kpis = []
        
        for rep in range(num_replications):
            if rep % 100 == 0:
                print(f"  Replication {rep}/{num_replications}...")
            
            kpis = self.run_simulation(random_seed=rep)
            all_kpis.append(kpis)
        
        # Aggregate results
        df_kpis = pd.DataFrame(all_kpis)
        
        results = {}
        for col in df_kpis.columns:
            values = df_kpis[col].values
            mean = np.mean(values)
            std = np.std(values)
            ci_95 = stats.t.interval(0.95, len(values)-1, loc=mean, scale=stats.sem(values))
            
            results[col] = {
                'mean': float(mean),
                'std': float(std),
                'ci_95_lower': float(ci_95[0]),
                'ci_95_upper': float(ci_95[1]),
                'p10': float(np.percentile(values, 10)),
                'p50': float(np.percentile(values, 50)),
                'p90': float(np.percentile(values, 90))
            }
        
        print(f"\n✓ Simulation complete!")
        return results
    
    def save_results(self, results, filename='../outputs/simulation_kpis.json'):
        """Save simulation results to JSON"""
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"✓ Simulation results saved to {filename}")
    
    def print_results(self, results):
        """Print formatted simulation results"""
        print("\n" + "="*70)
        print("SIMULATION RESULTS (1000 replications)")
        print("="*70)
        
        print("\n📊 Throughput & Utilization:")
        print(f"  Cases Completed: {results['total_cases_completed']['mean']:.1f} "
              f"(95% CI: [{results['total_cases_completed']['ci_95_lower']:.1f}, "
              f"{results['total_cases_completed']['ci_95_upper']:.1f}])")
        print(f"  OR Utilization: {results['or_utilization']['mean']*100:.1f}% "
              f"(95% CI: [{results['or_utilization']['ci_95_lower']*100:.1f}%, "
              f"{results['or_utilization']['ci_95_upper']*100:.1f}%])")
        
        print("\n⏱️  Timing Metrics:")
        print(f"  On-Time First Case: {results['on_time_first_case_rate']['mean']*100:.1f}% "
              f"(95% CI: [{results['on_time_first_case_rate']['ci_95_lower']*100:.1f}%, "
              f"{results['on_time_first_case_rate']['ci_95_upper']*100:.1f}%])")
        print(f"  Avg OR Wait: {results['avg_or_wait_minutes']['mean']:.1f} min "
              f"(95% CI: [{results['avg_or_wait_minutes']['ci_95_lower']:.1f}, "
              f"{results['avg_or_wait_minutes']['ci_95_upper']:.1f}])")
        
        print("\n⚠️  Overtime:")
        print(f"  Overtime Minutes: {results['overtime_minutes']['mean']:.1f} "
              f"(95% CI: [{results['overtime_minutes']['ci_95_lower']:.1f}, "
              f"{results['overtime_minutes']['ci_95_upper']:.1f}])")
        print(f"  Overtime Cases: {results['num_overtime_cases']['mean']:.1f}")
        
        print("\n🛏️  PACU Metrics:")
        print(f"  Peak Occupancy: {results['pacu_peak_occupancy']['mean']:.1f} beds "
              f"(95% CI: [{results['pacu_peak_occupancy']['ci_95_lower']:.1f}, "
              f"{results['pacu_peak_occupancy']['ci_95_upper']:.1f}])")
        print(f"  Over Capacity: {results['pacu_over_capacity']['mean']:.2f} bed-hours "
              f"(p90: {results['pacu_over_capacity']['p90']:.2f})")
        print(f"  Avg Wait for PACU: {results['avg_pacu_wait_minutes']['mean']:.1f} min")
        
        print("\n💤 Idle Time:")
        print(f"  Total Idle: {results['idle_time_minutes']['mean']:.1f} min "
              f"(95% CI: [{results['idle_time_minutes']['ci_95_lower']:.1f}, "
              f"{results['idle_time_minutes']['ci_95_upper']:.1f}])")
        
        print("="*70)


def simulate_day(schedule_file, config=None, replications=1000):
    """
    CLI function to simulate a day from schedule file
    
    Parameters:
    -----------
    schedule_file : str
        Path to schedule CSV file
    config : dict
        Simulation configuration
    replications : int
        Number of Monte Carlo replications
    """
    # Load schedule
    schedule = pd.read_csv(schedule_file)
    
    # Create simulator
    simulator = ORDigitalTwin(schedule, config)
    
    # Run Monte Carlo
    results = simulator.run_monte_carlo(num_replications=replications)
    
    # Print and save results
    simulator.print_results(results)
    simulator.save_results(results)
    
    return results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='OR Digital Twin Simulation')
    parser.add_argument('--schedule', type=str, 
                       default='../outputs/optimized_schedule.csv',
                       help='Schedule CSV file')
    parser.add_argument('--replications', type=int, default=1000,
                       help='Number of Monte Carlo replications')
    parser.add_argument('--pacu-beds', type=int, default=12,
                       help='Number of PACU beds')
    parser.add_argument('--or-rooms', type=int, default=6,
                       help='Number of OR rooms')
    
    args = parser.parse_args()
    
    config = {
        'num_or_rooms': args.or_rooms,
        'num_pacu_beds': args.pacu_beds,
        'num_anesthesia_teams': 8,
        'duration_cv': 0.20
    }
    
    try:
        results = simulate_day(args.schedule, config, args.replications)
        print("\n✅ Simulation completed successfully!")
    except FileNotFoundError:
        print(f"\n❌ Error: Schedule file '{args.schedule}' not found")
        print("Please run optimization first to generate a schedule.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
