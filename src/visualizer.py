"""
Visualization Module for OR Scheduling
Creates Gantt charts, utilization reports, and performance dashboards
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle
import seaborn as sns
from datetime import datetime, timedelta
import plotly.figure_factory as ff
import plotly.graph_objects as go
import plotly.express as px


class ORVisualizer:
    """Visualize OR scheduling results"""
    
    def __init__(self, schedule_df, or_availability_df=None, metrics=None):
        """
        Initialize visualizer with schedule data
        
        Parameters:
        -----------
        schedule_df : pd.DataFrame
            Optimized schedule from optimizer
        or_availability_df : pd.DataFrame, optional
            OR availability data
        metrics : dict, optional
            Performance metrics from optimizer
        """
        self.schedule = schedule_df.copy()
        self.or_availability = or_availability_df
        self.metrics = metrics if metrics is not None else {}
        
        # Ensure required metrics are available
        if 'total_surgeries' in self.metrics and 'scheduled_surgeries' in self.metrics:
            if 'unscheduled_surgeries' not in self.metrics:
                self.metrics['unscheduled_surgeries'] = (
                    self.metrics['total_surgeries'] - self.metrics['scheduled_surgeries']
                )
        
        # Set style
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (14, 8)
    
    def create_gantt_chart(self, save_path='../outputs/gantt_chart.png'):
        """
        Create a Gantt chart showing surgery schedule by OR
        
        Parameters:
        -----------
        save_path : str
            Path to save the chart
        """
        if self.schedule is None or len(self.schedule) == 0:
            print("No schedule data available for Gantt chart")
            return
        
        fig, ax = plt.subplots(figsize=(16, 10))
        
        # Get unique rooms and dates
        rooms = sorted(self.schedule['room_id'].unique())
        dates = sorted(self.schedule['scheduled_date'].unique())
        
        # Color map for priority
        priority_colors = {1: '#d62728', 2: '#ff7f0e', 3: '#2ca02c'}
        priority_names = {1: 'Emergency', 2: 'Urgent', 3: 'Elective'}
        
        # Y-axis positions for rooms
        room_positions = {room: i for i, room in enumerate(rooms)}
        
        # Plot each surgery
        for _, surgery in self.schedule.iterrows():
            room = surgery['room_id']
            date = surgery['scheduled_date']
            duration = surgery['total_time']
            priority = surgery['priority']
            
            # Y position
            y_pos = room_positions[room]
            
            # For simplicity, assume surgeries start at different times sequentially
            # In a real scenario, you'd calculate actual start times
            # Here we'll just stack them visually
            x_pos = dates.index(date)
            
            # Draw rectangle
            color = priority_colors.get(priority, '#1f77b4')
            rect = Rectangle((x_pos - 0.4, y_pos - 0.3), 
                           0.8, 0.6, 
                           facecolor=color, 
                           edgecolor='black', 
                           alpha=0.7,
                           linewidth=1.5)
            ax.add_patch(rect)
            
            # Add text label
            label = f"{surgery['surgery_id']}\n{surgery['surgery_type'][:10]}\n{duration}min"
            ax.text(x_pos, y_pos, label, 
                   ha='center', va='center', 
                   fontsize=7, weight='bold')
        
        # Set axis properties
        ax.set_yticks(range(len(rooms)))
        ax.set_yticklabels(rooms)
        ax.set_xticks(range(len(dates)))
        ax.set_xticklabels(dates, rotation=45)
        
        ax.set_xlabel('Date', fontsize=12, weight='bold')
        ax.set_ylabel('Operating Room', fontsize=12, weight='bold')
        ax.set_title('OR Scheduling Gantt Chart', fontsize=16, weight='bold', pad=20)
        
        # Add legend
        legend_elements = [mpatches.Patch(facecolor=priority_colors[p], 
                                         edgecolor='black',
                                         label=priority_names[p]) 
                          for p in sorted(priority_colors.keys())]
        ax.legend(handles=legend_elements, loc='upper right', fontsize=10)
        
        # Grid
        ax.grid(True, alpha=0.3)
        ax.set_xlim(-0.5, len(dates) - 0.5)
        ax.set_ylim(-0.5, len(rooms) - 0.5)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Gantt chart saved to {save_path}")
        plt.close()
    
    def create_interactive_gantt(self, save_path='../outputs/interactive_gantt.html'):
        """
        Create an interactive Gantt chart using Plotly
        
        Parameters:
        -----------
        save_path : str
            Path to save the HTML chart
        """
        if self.schedule is None or len(self.schedule) == 0:
            print("No schedule data available")
            return
        
        # Prepare data for Plotly Gantt
        gantt_data = []
        
        for _, surgery in self.schedule.iterrows():
            # Create datetime objects (using arbitrary times for visualization)
            start_time = datetime.strptime(surgery['scheduled_date'], '%Y-%m-%d')
            # Stagger surgeries within the day based on their index
            start_time = start_time + timedelta(hours=7)  # Start at 7 AM
            end_time = start_time + timedelta(minutes=int(surgery['total_time']))
            
            priority_names = {1: 'Emergency', 2: 'Urgent', 3: 'Elective'}
            
            gantt_data.append(dict(
                Task=surgery['room_id'],
                Start=start_time,
                Finish=end_time,
                Resource=priority_names[surgery['priority']],
                Description=f"{surgery['surgery_id']}: {surgery['surgery_type']}<br>" +
                           f"Surgeon: {surgery['surgeon']}<br>" +
                           f"Duration: {surgery['total_time']} min"
            ))
        
        # Sort by room and start time
        gantt_df = pd.DataFrame(gantt_data)
        gantt_df = gantt_df.sort_values(['Task', 'Start'])
        
        # Create figure
        colors = {'Emergency': 'rgb(214, 39, 40)',
                 'Urgent': 'rgb(255, 127, 14)',
                 'Elective': 'rgb(44, 160, 44)'}
        
        fig = ff.create_gantt(gantt_df, colors=colors, index_col='Resource',
                             show_colorbar=True, group_tasks=True,
                             showgrid_x=True, showgrid_y=True,
                             title='Interactive OR Scheduling Gantt Chart')
        
        fig.update_layout(
            xaxis_title='Time',
            yaxis_title='Operating Room',
            height=600,
            font=dict(size=12)
        )
        
        fig.write_html(save_path)
        print(f"✓ Interactive Gantt chart saved to {save_path}")
    
    def create_utilization_chart(self, save_path='../outputs/utilization_chart.png'):
        """
        Create OR utilization chart
        
        Parameters:
        -----------
        save_path : str
            Path to save the chart
        """
        if self.schedule is None or len(self.schedule) == 0:
            print("No schedule data available")
            return
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        
        # Chart 1: Utilization by OR
        room_usage = self.schedule.groupby('room_id')['total_time'].sum()
        
        # Get available time per room if available
        if self.or_availability is not None:
            room_capacity = self.or_availability.groupby('room_id')['available_minutes'].sum()
            utilization = (room_usage / room_capacity * 100).fillna(0)
        else:
            utilization = room_usage
        
        colors = ['#2ca02c' if u >= 70 else '#ff7f0e' if u >= 50 else '#d62728' 
                 for u in utilization.values]
        
        bars = ax1.bar(range(len(utilization)), utilization.values, color=colors, alpha=0.7, edgecolor='black')
        ax1.set_xticks(range(len(utilization)))
        ax1.set_xticklabels(utilization.index, rotation=45)
        ax1.set_xlabel('Operating Room', fontsize=12, weight='bold')
        ax1.set_ylabel('Utilization (%)', fontsize=12, weight='bold')
        ax1.set_title('OR Utilization by Room', fontsize=14, weight='bold')
        ax1.grid(True, alpha=0.3, axis='y')
        ax1.axhline(y=70, color='g', linestyle='--', alpha=0.5, label='Target: 70%')
        ax1.legend()
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}%',
                    ha='center', va='bottom', fontsize=10)
        
        # Chart 2: Surgeries by Priority
        priority_counts = self.schedule['priority'].value_counts().sort_index()
        priority_names = {1: 'Emergency', 2: 'Urgent', 3: 'Elective'}
        priority_labels = [priority_names[p] for p in priority_counts.index]
        priority_colors = ['#d62728', '#ff7f0e', '#2ca02c']
        
        wedges, texts, autotexts = ax2.pie(priority_counts.values, 
                                           labels=priority_labels,
                                           colors=priority_colors,
                                           autopct='%1.1f%%',
                                           startangle=90,
                                           explode=(0.1, 0.05, 0))
        
        ax2.set_title('Scheduled Surgeries by Priority', fontsize=14, weight='bold')
        
        # Make percentage text bold
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_weight('bold')
            autotext.set_fontsize(11)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Utilization chart saved to {save_path}")
        plt.close()
    
    def create_surgeon_workload_chart(self, save_path='../outputs/surgeon_workload.png'):
        """
        Create surgeon workload chart
        
        Parameters:
        -----------
        save_path : str
            Path to save the chart
        """
        if self.schedule is None or len(self.schedule) == 0:
            print("No schedule data available")
            return
        
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Calculate workload per surgeon
        surgeon_workload = self.schedule.groupby('surgeon').agg({
            'total_time': 'sum',
            'surgery_id': 'count'
        }).rename(columns={'surgery_id': 'num_surgeries'})
        
        surgeon_workload['hours'] = surgeon_workload['total_time'] / 60
        surgeon_workload = surgeon_workload.sort_values('hours', ascending=True)
        
        # Create horizontal bar chart
        y_pos = np.arange(len(surgeon_workload))
        bars = ax.barh(y_pos, surgeon_workload['hours'], alpha=0.7, 
                      color='steelblue', edgecolor='black')
        
        ax.set_yticks(y_pos)
        ax.set_yticklabels(surgeon_workload.index)
        ax.set_xlabel('Total Hours', fontsize=12, weight='bold')
        ax.set_ylabel('Surgeon', fontsize=12, weight='bold')
        ax.set_title('Surgeon Workload Distribution', fontsize=14, weight='bold')
        ax.grid(True, alpha=0.3, axis='x')
        
        # Add value labels
        for i, (bar, hours, count) in enumerate(zip(bars, 
                                                     surgeon_workload['hours'],
                                                     surgeon_workload['num_surgeries'])):
            width = bar.get_width()
            ax.text(width, bar.get_y() + bar.get_height()/2.,
                   f'{hours:.1f}h ({count} surgeries)',
                   ha='left', va='center', fontsize=9, 
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7))
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Surgeon workload chart saved to {save_path}")
        plt.close()
    
    def create_metrics_dashboard(self, save_path='../outputs/metrics_dashboard.png'):
        """
        Create a comprehensive metrics dashboard
        
        Parameters:
        -----------
        save_path : str
            Path to save the chart
        """
        if self.metrics is None:
            print("No metrics available")
            return
        
        fig = plt.figure(figsize=(16, 10))
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
        
        # Title
        fig.suptitle('OR Scheduling Optimization Dashboard', 
                    fontsize=18, weight='bold', y=0.98)
        
        # 1. Overall Performance (top left)
        ax1 = fig.add_subplot(gs[0, :2])
        
        # Calculate unscheduled surgeries from available metrics
        total_surgeries = self.metrics.get('total_surgeries', 0)
        scheduled_surgeries = self.metrics.get('scheduled_surgeries', 0)
        unscheduled_surgeries = total_surgeries - scheduled_surgeries
        
        categories = ['Total\nSurgeries', 'Scheduled', 'Unscheduled']
        values = [total_surgeries, scheduled_surgeries, unscheduled_surgeries]
        colors = ['#1f77b4', '#2ca02c', '#d62728']
        
        bars = ax1.bar(categories, values, color=colors, alpha=0.7, edgecolor='black')
        ax1.set_ylabel('Count', fontsize=11, weight='bold')
        ax1.set_title('Scheduling Performance', fontsize=12, weight='bold')
        ax1.grid(True, alpha=0.3, axis='y')
        
        for bar, val in zip(bars, values):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(val)}',
                    ha='center', va='bottom', fontsize=11, weight='bold')
        
        # 2. Scheduling Rate (top right)
        ax2 = fig.add_subplot(gs[0, 2])
        ax2.axis('off')
        
        scheduled_pct = self.metrics.get('scheduled_percentage', 0)
        color = '#2ca02c' if scheduled_pct >= 80 else '#ff7f0e' if scheduled_pct >= 60 else '#d62728'
        
        # Create a simple gauge
        ax2.text(0.5, 0.5, f"{scheduled_pct:.1f}%", 
                ha='center', va='center',
                fontsize=48, weight='bold', color=color)
        ax2.text(0.5, 0.2, 'Scheduled',
                ha='center', va='center',
                fontsize=14, weight='bold')
        ax2.set_xlim(0, 1)
        ax2.set_ylim(0, 1)
        
        # 3. Priority-based scheduling (middle row)
        ax3 = fig.add_subplot(gs[1, :])
        
        priorities = ['Emergency', 'Urgent', 'Elective']
        scheduled_vals = [self.metrics.get(f'{p}_scheduled', 0) for p in priorities]
        total_vals = [self.metrics.get(f'{p}_total', 0) for p in priorities]
        
        x = np.arange(len(priorities))
        width = 0.35
        
        bars1 = ax3.bar(x - width/2, total_vals, width, label='Total', 
                       color='lightgray', edgecolor='black')
        bars2 = ax3.bar(x + width/2, scheduled_vals, width, label='Scheduled',
                       color=['#d62728', '#ff7f0e', '#2ca02c'], edgecolor='black')
        
        ax3.set_ylabel('Count', fontsize=11, weight='bold')
        ax3.set_title('Scheduling by Priority', fontsize=12, weight='bold')
        ax3.set_xticks(x)
        ax3.set_xticklabels(priorities)
        ax3.legend()
        ax3.grid(True, alpha=0.3, axis='y')
        
        # Add percentage labels
        for i, (bar, scheduled, total) in enumerate(zip(bars2, scheduled_vals, total_vals)):
            height = bar.get_height()
            pct = (scheduled / total * 100) if total > 0 else 0
            ax3.text(bar.get_x() + bar.get_width()/2., height,
                    f'{pct:.0f}%',
                    ha='center', va='bottom', fontsize=10, weight='bold')
        
        # 4. OR Utilization (bottom left)
        ax4 = fig.add_subplot(gs[2, 0])
        
        or_util = self.metrics.get('or_utilization_percentage', 0)
        used_minutes = self.metrics.get('used_or_minutes', 0)
        total_minutes = self.metrics.get('total_or_minutes', 1)  # Avoid division by zero
        used_hours = used_minutes / 60
        total_hours = total_minutes / 60
        
        ax4.barh(['OR Time'], [or_util], color='steelblue', alpha=0.7, edgecolor='black')
        ax4.set_xlim(0, 100)
        ax4.set_xlabel('Utilization (%)', fontsize=11, weight='bold')
        ax4.set_title('OR Utilization', fontsize=12, weight='bold')
        ax4.grid(True, alpha=0.3, axis='x')
        ax4.text(or_util/2, 0, f'{or_util:.1f}%\n({used_hours:.1f}/{total_hours:.1f} hrs)',
                ha='center', va='center', fontsize=10, weight='bold', color='white')
        
        # 5. Scheduling Delays (bottom middle)
        ax5 = fig.add_subplot(gs[2, 1])
        
        avg_delay = self.metrics.get('avg_delay_days', 0)
        max_delay = self.metrics.get('max_delay_days', 0)
        
        delays = ['Avg\nDelay', 'Max\nDelay']
        delay_vals = [avg_delay, max_delay]
        colors_delay = ['#ff7f0e', '#d62728']
        
        bars = ax5.bar(delays, delay_vals, color=colors_delay, alpha=0.7, edgecolor='black')
        ax5.set_ylabel('Days', fontsize=11, weight='bold')
        ax5.set_title('Scheduling Delays', fontsize=12, weight='bold')
        ax5.grid(True, alpha=0.3, axis='y')
        
        for bar, val in zip(bars, delay_vals):
            height = bar.get_height()
            ax5.text(bar.get_x() + bar.get_width()/2., height,
                    f'{val:.1f}',
                    ha='center', va='bottom', fontsize=11, weight='bold')
        
        # 6. Key Statistics (bottom right)
        ax6 = fig.add_subplot(gs[2, 2])
        ax6.axis('off')
        
        stats_text = f"""
        KEY STATISTICS
        
        Total Surgeries: {self.metrics.get('total_surgeries', 0)}
        Scheduled: {self.metrics.get('scheduled_surgeries', 0)}
        Success Rate: {self.metrics.get('scheduled_percentage', 0):.1f}%
        
        OR Utilization: {or_util:.1f}%
        Avg Delay: {avg_delay:.1f} days
        Max Delay: {max_delay:.0f} days
        """
        
        ax6.text(0.1, 0.5, stats_text, 
                fontsize=11, verticalalignment='center',
                family='monospace',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3))
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Metrics dashboard saved to {save_path}")
        plt.close()
    
    
    def create_advanced_gantt(self):
        """Create a modern, interactive Gantt chart using Plotly Express"""
        if self.schedule is None or len(self.schedule) == 0:
            return None

        # Prepare data
        df = self.schedule.copy()
        
        plot_data = []
        for _, row in df.iterrows():
            date_str = row.get('scheduled_date', '2024-01-01')
            start_str = row.get('start_time', '07:00')  # Default if not time-indexed
            
            try:
                start_dt = datetime.strptime(f"{date_str} {start_str}", "%Y-%m-%d %H:%M")
            except:
                start_dt = datetime.strptime(f"{date_str} 07:00", "%Y-%m-%d %H:%M")
            
            end_dt = start_dt + timedelta(minutes=float(row.get('total_time', row.get('duration_minutes', 60))))
            
            plot_data.append({
                'Surgery ID': row.get('surgery_id', row.get('case_id', 'Unknown')),
                'Room': row.get('room_id', row.get('room', 'Unknown')),
                'Start': start_dt,
                'Finish': end_dt,
                'Surgeon': row.get('surgeon', 'Unknown'),
                'Procedure': row.get('surgery_type', row.get('procedure', 'Unknown')),
                'Priority': row.get('priority', 3),
                'Duration': f"{int(row.get('total_time', row.get('duration_minutes', 60)))} min"
            })
            
        plot_df = pd.DataFrame(plot_data)
        
        # Sort by Room to keep y-axis orderly
        plot_df = plot_df.sort_values('Room')

        fig = px.timeline(
            plot_df, 
            x_start="Start", 
            x_end="Finish", 
            y="Room", 
            color="Surgeon",  # Color by Surgeon to see allocation
            hover_data=["Surgery ID", "Procedure", "Priority", "Duration"],
            title="<b>Interactive OR Schedule</b>",
            color_discrete_sequence=px.colors.qualitative.Prism
        )

        fig.update_yaxes(autorange="reversed")  # Top room at top
        fig.update_layout(
            xaxis_title="Time of Day",
            height=400 + (len(plot_df['Room'].unique()) * 40),  # Dynamic height
            font=dict(family="Inter, sans-serif"),
            hoverlabel=dict(bgcolor="white", font_size=12),
            margin=dict(l=10, r=10, t=50, b=10),
            legend=dict(orientation="h", y=1.1)
        )
        
        return fig
    
    def create_occupancy_heatmap(self):
        """Create a heatmap of Room usage by 15-minute intervals"""
        if self.schedule is None or len(self.schedule) == 0:
            return None

        # Create 15-min slots from 07:00 to 19:00
        room_col = 'room_id' if 'room_id' in self.schedule.columns else 'room'
        rooms = sorted(self.schedule[room_col].unique())
        slots = [datetime(2000, 1, 1, 7, 0) + timedelta(minutes=15*i) for i in range(48)]
        slot_labels = [s.strftime('%H:%M') for s in slots]
        
        # Initialize grid (Rooms x Slots)
        heatmap_data = np.zeros((len(rooms), len(slots)))
        
        # Fill grid
        for _, row in self.schedule.iterrows():
            room_val = row.get('room_id', row.get('room', None))
            if room_val not in rooms:
                continue
                
            r_idx = rooms.index(room_val)
            
            # Parse times
            start_str = row.get('start_time', '07:00')
            try:
                start_dt = datetime.strptime(start_str, "%H:%M")
            except:
                start_dt = datetime.strptime("07:00", "%H:%M")
            
            duration = int(row.get('total_time', row.get('duration_minutes', 60)))
            
            # Find start slot index (relative to 7:00)
            start_min = (start_dt.hour * 60 + start_dt.minute) - (7 * 60)
            start_slot = max(0, int(start_min / 15))
            
            # Calculate duration in slots
            duration_slots = int(np.ceil(duration / 15))
            
            # Fill slots
            for i in range(start_slot, min(len(slots), start_slot + duration_slots)):
                # 1 = Occupied, 2 = Emergency
                val = 2 if row.get('priority', 3) == 1 else 1 
                heatmap_data[r_idx, i] = val

        # Create Plotly Heatmap
        fig = go.Figure(data=go.Heatmap(
            z=heatmap_data,
            x=slot_labels,
            y=rooms,
            colorscale=[[0, '#F5FAFB'], [0.5, '#4F46E5'], [1, '#EF4444']],
            showscale=False,
            xgap=1,
            ygap=1
        ))

        fig.update_layout(
            title="<b>Room Occupancy Heatmap</b> (15-min intervals)",
            xaxis_title="Time",
            yaxis_title="Room",
            height=300 + (len(rooms) * 30),
            font=dict(family="Inter, sans-serif")
        )
        
        return fig
    
    def generate_all_visualizations(self):
        """Generate all visualization charts"""
        print("\nGenerating visualizations...")
        
        self.create_gantt_chart()
        self.create_utilization_chart()
        self.create_surgeon_workload_chart()
        
        if self.metrics:
            self.create_metrics_dashboard()
        
        try:
            self.create_interactive_gantt()
        except Exception as e:
            print(f"Note: Interactive Gantt chart generation skipped: {e}")
        
        print("\n✓ All visualizations generated successfully")


if __name__ == "__main__":
    # Example usage
    print("Loading schedule data...")
    schedule = pd.read_csv('../outputs/optimized_schedule.csv')
    or_availability = pd.read_csv('../data/or_availability.csv')
    
    # Sample metrics (would normally come from optimizer)
    metrics = {
        'total_surgeries': 50,
        'scheduled_surgeries': 42,
        'unscheduled_surgeries': 8,
        'scheduled_percentage': 84.0,
        'Emergency_scheduled': 5,
        'Emergency_total': 5,
        'Emergency_percentage': 100.0,
        'Urgent_scheduled': 18,
        'Urgent_total': 20,
        'Urgent_percentage': 90.0,
        'Elective_scheduled': 19,
        'Elective_total': 25,
        'Elective_percentage': 76.0,
        'or_utilization_percentage': 72.5,
        'total_or_minutes': 25200,
        'used_or_minutes': 18270,
        'avg_delay_days': 1.2,
        'max_delay_days': 4.0
    }
    
    visualizer = ORVisualizer(schedule, or_availability, metrics)
    visualizer.generate_all_visualizations()

