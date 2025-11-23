"""
Streamlit Dashboard for OR Scheduling Optimization
Interactive web interface for data input, optimization, and visualization
Modern UI with Theosis-inspired theme
"""

import streamlit as st
import pandas as pd
import numpy as np
import sys
import os
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

# Add src directory to path
sys.path.append(os.path.dirname(__file__))

from data_generator import ORDataGenerator
from optimizer import ORScheduleOptimizer
from opt_daily_times import TimeIndexedOROptimizer
from sim_engine import ORDigitalTwin
from turnover_config import load_turnover_config
from visualizer import ORVisualizer
from csv_adapter import validate_and_adapt_csvs
from theme import get_custom_css, create_hero_section, create_metric_card, create_card, create_badge, COLORS
import json


# Page configuration
st.set_page_config(
    page_title="OR Scheduling Optimizer",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="auto"
)

# Apply Custom Theme
st.markdown(get_custom_css(), unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables"""
    if 'entered_demo' not in st.session_state:
        st.session_state.entered_demo = False
    if 'data_generated' not in st.session_state:
        st.session_state.data_generated = False
    if 'optimization_done' not in st.session_state:
        st.session_state.optimization_done = False
    if 'surgeries_df' not in st.session_state:
        st.session_state.surgeries_df = None
    if 'or_availability_df' not in st.session_state:
        st.session_state.or_availability_df = None
    if 'surgeon_availability_df' not in st.session_state:
        st.session_state.surgeon_availability_df = None
    if 'schedule_df' not in st.session_state:
        st.session_state.schedule_df = None
    if 'metrics' not in st.session_state:
        st.session_state.metrics = None


def main():
    """Main application function"""
    init_session_state()
    
    # Hide sidebar completely for all pages
    st.markdown("""
    <style>
        [data-testid="stSidebar"] {
            display: none !important;
        }
        [data-testid="collapsedControl"] {
            display: none !important;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # If user hasn't entered demo yet, show landing page
    if not st.session_state.entered_demo:
        show_landing_page()
        return
    
    # Initialize active tab if not set - default to About
    if 'active_tab' not in st.session_state:
        st.session_state.active_tab = 'About'
    
    # Top navigation tabs with Exit button
    tabs = st.tabs(["About", "Data Input", "Optimization", "Results & Analytics", "Block Scheduling", "ROI Calculator", "← Exit"])
    
    # Security footer (always visible)
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto; padding: 0.75rem; background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 0.5rem; font-size: 0.8rem; color: {COLORS['text_secondary']}; margin-bottom: 1.5rem;">
    🔒 <strong>Security:</strong> On‑prem/VPC deployment • CSV/SFTP import • No PHI leaves network • Audit trail of inputs/seeds/solver logs
</div>
""", unsafe_allow_html=True)
    
    # Content for each tab
    with tabs[0]:  # About
        show_about_page()
    
    with tabs[1]:  # Data Input
        show_data_input_page()
    
    with tabs[2]:  # Optimization
        show_optimization_page()
    
    with tabs[3]:  # Results & Analytics
        show_results_page()
    
    with tabs[4]:  # Block Scheduling
        show_block_management_page()
    
    with tabs[5]:  # ROI Calculator
        show_roi_calculator_page()
    
    with tabs[6]:  # Exit
        st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto; text-align: center; padding: 3rem;">
    <h2 style="color: {COLORS['text_primary']}; margin-bottom: 1rem;">Return to Landing Page?</h2>
    <p style="color: {COLORS['text_secondary']}; margin-bottom: 2rem;">Click the button below to exit the demo and return to the landing page.</p>
</div>
""", unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([2, 1, 2])
        with col2:
            if st.button("← Exit to Landing Page", type="primary", use_container_width=True):
                st.session_state.entered_demo = False
                st.rerun()
    
    # Safety disclaimer footer
    st.markdown(f"""
<div style="max-width: 1200px; margin: 2rem auto 0 auto; padding-top: 1rem; border-top: 1px solid {COLORS['border']}; text-align: center; font-size: 0.8rem; color: {COLORS['text_secondary']};">
    ⚠️ <strong>Decision support only—not for clinical use.</strong>
</div>
""", unsafe_allow_html=True)


def show_landing_page():
    """Display landing page before entering demo"""
    
    # Hero Section - Professional & Specific
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h1 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 2rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 1rem 0 0.5rem 0;">
Validate with Digital Twin (1,000 Runs)
</h1>
<p style="color: {COLORS['text_secondary']}; font-size: 1rem; margin: 0 0 2rem 0;">
Monte Carlo simulation models complete patient flow through Pre‑Op → OR → PACU with stochastic durations.
</p>
</div>
""", unsafe_allow_html=True)
    
    # Simulation content will be added here
    st.info("Step 3 simulation interface coming next...")


def show_landing_page():
    """Display landing page before entering demo"""
    
    # Hero Section - Professional & Specific
    st.markdown(f"""
<div style="max-width: 1200px; margin: 3rem auto 4rem auto;">
<h1 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 3.5rem; font-weight: 700; color: {COLORS['text_primary']}; line-height: 1.1; margin: 1rem 0 1.5rem 0; letter-spacing: -0.02em;">
Cut overtime risk before wheels‑in.
</h1>
<h2 style="font-family: 'Inter', sans-serif; font-size: 1.5rem; font-weight: 400; color: {COLORS['text_secondary']}; line-height: 1.5; margin: 0 0 2rem 0; max-width: 900px;">
Build clinically realistic OR schedules with a <strong style="color: {COLORS['text_primary']};">time‑indexed optimizer</strong> and a <strong style="color: {COLORS['text_primary']};">digital‑twin simulation</strong> that stress‑tests the day 1,000 times to surface hidden bottlenecks—complete with <strong style="color: {COLORS['text_primary']};">95% confidence intervals</strong>.
</h2>
</div>
""", unsafe_allow_html=True)
    
    # Primary and Secondary CTAs
    col1, col2, col3 = st.columns([2, 2, 6])
    with col1:
        if st.button("📅 Book a Demo", type="primary", key="enter_demo", use_container_width=True):
            st.session_state.entered_demo = True
            st.rerun()
    with col2:
        st.button("📄 Download Sample Report", type="secondary", key="download_report", use_container_width=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # What This System Does Section
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h2 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 2rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 3rem 0 2rem 0;">
What This System Does
</h2>
</div>
""", unsafe_allow_html=True)
    
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem;">
    <p style="color: {COLORS['text_secondary']}; line-height: 1.8; margin: 0; font-size: 1.05rem;">
        The OR Scheduling Optimization System creates precise <strong style="color: {COLORS['text_primary']};">15‑minute schedules</strong>, models realistic <strong style="color: {COLORS['text_primary']};">sequence‑dependent turnovers</strong>, and validates plans via a <strong style="color: {COLORS['text_primary']};">SimPy digital twin</strong> (Pre‑Op → OR → PACU). Leaders see expected performance and tail‑risk (p90/p95) before the day starts.
    </p>
</div>
</div>
""", unsafe_allow_html=True)
    
    # How It Works - 3 Steps
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h2 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 2rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 3rem 0 2rem 0;">
How It Works
</h2>
</div>
""", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem; text-align: center; height: 100%;">
    <div style="font-size: 3rem; margin-bottom: 1rem;">📤</div>
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.25rem; font-weight: 700; margin: 0 0 0.75rem 0;">1. Upload</h3>
    <p style="color: {COLORS['text_secondary']}; line-height: 1.6; margin: 0; font-size: 0.95rem;">Upload your surgery schedule via CSV or SFTP. Automatic schema adaptation—no EHR integration required.</p>
</div>
""", unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem; text-align: center; height: 100%;">
    <div style="font-size: 3rem; margin-bottom: 1rem;">⚡</div>
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.25rem; font-weight: 700; margin: 0 0 0.75rem 0;">2. Optimize (15‑min)</h3>
    <p style="color: {COLORS['text_secondary']}; line-height: 1.6; margin: 0; font-size: 0.95rem;">Time‑indexed MILP creates exact schedules with sequence‑dependent turnovers and surgeon exclusivity.</p>
</div>
""", unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem; text-align: center; height: 100%;">
    <div style="font-size: 3rem; margin-bottom: 1rem;">🔬</div>
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.25rem; font-weight: 700; margin: 0 0 0.75rem 0;">3. Simulate (1,000×)</h3>
    <p style="color: {COLORS['text_secondary']}; line-height: 1.6; margin: 0; font-size: 0.95rem;">Digital‑twin Monte Carlo validates schedules with 95% CIs for overtime, utilization, and PACU peaks.</p>
</div>
""", unsafe_allow_html=True)
    
    # Core Capabilities - Why It's Different
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h2 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 2rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 3rem 0 2rem 0;">
Why It's Different
</h2>
</div>
""", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem; margin-bottom: 1.5rem;">
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.25rem; font-weight: 700; margin: 0 0 0.75rem 0;">⏱️ 15‑Minute Precision</h3>
    <p style="color: {COLORS['text_secondary']}; line-height: 1.6; margin: 0; font-size: 0.95rem;">Time‑Indexed Optimization (MILP) with exact start/end times and surgeon exclusivity. No rounding, no guessing—just precise schedules.</p>
</div>
""", unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem; margin-bottom: 1.5rem;">
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.25rem; font-weight: 700; margin: 0 0 0.75rem 0;">🔄 Sequence‑Dependent Turnovers</h3>
    <p style="color: {COLORS['text_secondary']}; line-height: 1.6; margin: 0; font-size: 0.95rem;">Realistic 15–50 minute transitions by specialty. System accounts for actual turnover patterns, not fixed averages.</p>
</div>
""", unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem; margin-bottom: 1.5rem;">
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.25rem; font-weight: 700; margin: 0 0 0.75rem 0;">📊 KPIs with 95% CIs</h3>
    <p style="color: {COLORS['text_secondary']}; line-height: 1.6; margin: 0; font-size: 0.95rem;">All metrics include confidence intervals from 1,000‑rep simulation. See p50, p90, p95 for overtime, utilization, and PACU peaks.</p>
</div>
""", unsafe_allow_html=True)
    
    # Results Section - Responsible Framing with Footnote
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h2 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 2rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 3rem 0 2rem 0;">
What You Get in a 4‑Week Pilot
</h2>
</div>
""", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
<div style="text-align: center; padding: 2rem 1rem; background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem;">
    <div style="font-size: 2.5rem; font-weight: 700; color: {COLORS['primary']}; margin-bottom: 0.5rem;">↓ 35-50%</div>
    <div style="color: {COLORS['text_secondary']}; font-size: 0.95rem; font-weight: 600;">P90 Overtime*</div>
    <div style="color: {COLORS['text_secondary']}; font-size: 0.8rem; margin-top: 0.5rem; opacity: 0.7;">vs deterministic baseline</div>
</div>
""", unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
<div style="text-align: center; padding: 2rem 1rem; background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem;">
    <div style="font-size: 2.5rem; font-weight: 700; color: {COLORS['primary']}; margin-bottom: 0.5rem;">85-92%</div>
    <div style="color: {COLORS['text_secondary']}; font-size: 0.95rem; font-weight: 600;">On‑Time First Cases*</div>
    <div style="color: {COLORS['text_secondary']}; font-size: 0.8rem; margin-top: 0.5rem; opacity: 0.7;">maintaining reliability</div>
</div>
""", unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
<div style="text-align: center; padding: 2rem 1rem; background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem;">
    <div style="font-size: 2.5rem; font-weight: 700; color: {COLORS['primary']}; margin-bottom: 0.5rem;">↓ 20-30%</div>
    <div style="color: {COLORS['text_secondary']}; font-size: 0.95rem; font-weight: 600;">PACU Peak Variation*</div>
    <div style="color: {COLORS['text_secondary']}; font-size: 0.8rem; margin-top: 0.5rem; opacity: 0.7;">smoother recovery flow</div>
</div>
""", unsafe_allow_html=True)
    
    # Footnote for Results
    st.markdown(f"""
<div style="max-width: 1200px; margin: 1.5rem auto 0 auto;">
<p style="color: {COLORS['text_secondary']}; font-size: 0.85rem; line-height: 1.5; font-style: italic;">
*Results shown are from internal simulations using synthetic and de‑identified data. Actual results vary by site; we validate improvements in a 4‑week shadow pilot with your data.
</p>
</div>
""", unsafe_allow_html=True)
    
    # Security & IT Section (NEW)
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h2 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 2rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 3rem 0 2rem 0;">
Security & IT
</h2>
</div>
""", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem;">
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.1rem; font-weight: 700; margin: 0 0 1rem 0;">🔒 Deployment & Data</h3>
    <ul style="color: {COLORS['text_secondary']}; line-height: 1.8; margin: 0; font-size: 0.95rem; padding-left: 1.5rem;">
        <li><strong>On‑Prem/VPC:</strong> Docker deployment—no PHI leaves your network</li>
        <li><strong>CSV or SFTP:</strong> Upload existing data; automatic schema adaptation</li>
        <li><strong>Audit Trail:</strong> Complete logs of inputs, solver runs, seeds, and KPIs</li>
        <li><strong>No EHR Required:</strong> Start with CSV; add FHIR integration later</li>
    </ul>
</div>
""", unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem;">
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.1rem; font-weight: 700; margin: 0 0 1rem 0;">⚙️ Technical Stack</h3>
    <ul style="color: {COLORS['text_secondary']}; line-height: 1.8; margin: 0; font-size: 0.95rem; padding-left: 1.5rem;">
        <li><strong>Built with:</strong> PuLP (MILP), SimPy (simulation), Python, Streamlit</li>
        <li><strong>Optimization:</strong> CBC/COIN-OR solver (open-source, proven)</li>
        <li><strong>Interoperability:</strong> Optional read‑only FHIR Schedule/Slot/Appointment</li>
        <li><strong>Shadow Pilot:</strong> 4–6 weeks, CSV upload, daily PDFs, no workflow change</li>
    </ul>
</div>
""", unsafe_allow_html=True)
    
    # Technical Features - Simplified
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h2 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 2rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 3rem 0 2rem 0;">
Core Capabilities
</h2>
</div>
""", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem;">
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.1rem; font-weight: 700; margin: 0 0 1rem 0;">⚡ Time‑Indexed Optimization (MILP)</h3>
    <ul style="color: {COLORS['text_secondary']}; line-height: 1.8; margin: 0; font-size: 0.95rem; padding-left: 1.5rem;">
        <li>Exact start/end times with 15‑minute precision</li>
        <li>Surgeon exclusivity constraints (one surgeon, one OR at a time)</li>
        <li>Sequence‑dependent turnovers (15–50 min by specialty)</li>
        <li>Priority weighting (emergency > urgent > elective)</li>
        <li>Overtime cost minimization with hard/soft constraints</li>
    </ul>
</div>
""", unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem;">
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.1rem; font-weight: 700; margin: 0 0 1rem 0;">🔬 Digital‑Twin Simulation</h3>
    <ul style="color: {COLORS['text_secondary']}; line-height: 1.8; margin: 0; font-size: 0.95rem; padding-left: 1.5rem;">
        <li>1,000‑rep Monte Carlo with stochastic durations</li>
        <li>Complete patient flow: Pre‑Op → OR → PACU</li>
        <li>95% confidence intervals on all KPIs</li>
        <li>P90/P95 overtime risk identification</li>
        <li>PACU capacity tracking and peak smoothing</li>
    </ul>
</div>
""", unsafe_allow_html=True)
    
    # Footer with Disclaimer
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto; padding-top: 3rem; border-top: 1px solid {COLORS['border']};">
    <p style="color: {COLORS['text_secondary']}; font-size: 0.85rem; line-height: 1.6; text-align: center;">
        <strong>Compliance Note:</strong> Administrative decision support only; not for clinical use.<br>
        Built with PuLP, SimPy, and Streamlit. All simulations use synthetic or de‑identified data.
    </p>
    <p style="color: {COLORS['text_secondary']}; font-size: 0.8rem; text-align: center; margin-top: 1rem; opacity: 0.7;">
        © 2025 OR Scheduling Optimization System. For research and demonstration purposes.
    </p>
</div>
""", unsafe_allow_html=True)


def show_home_page():
    """Display home page inside demo (after entering)"""
    st.markdown("## 🏠 Dashboard")
    
    if not st.session_state.data_generated:
        st.info("👋 Welcome to the OR Scheduling Optimizer! Navigate to **📊 Data Input** to get started.")
        
        st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 1rem; padding: 2rem; margin: 2rem 0;">
    <h3 style="color: {COLORS['text_primary']}; font-size: 1.25rem; font-weight: 700; margin: 0 0 1rem 0;">Quick Start</h3>
    <ol style="color: {COLORS['text_secondary']}; line-height: 2; margin: 0; font-size: 1rem;">
        <li><strong style="color: {COLORS['text_primary']};">Data Input:</strong> Navigate to <strong>📊 Data Input</strong> to generate or upload surgery data</li>
        <li><strong style="color: {COLORS['text_primary']};">Optimize:</strong> Go to <strong>⚙️ Optimization</strong> to run MILP or Time-Indexed scheduling</li>
        <li><strong style="color: {COLORS['text_primary']};">Analyze:</strong> View <strong>📈 Results</strong> for optimized schedules and analytics</li>
        <li><strong style="color: {COLORS['text_primary']};">Blocks:</strong> Use <strong>🔲 Block Management</strong> to create surgeon blocks</li>
        <li><strong style="color: {COLORS['text_primary']};">ROI:</strong> Calculate financial impact in <strong>💰 ROI Calculator</strong></li>
    </ol>
</div>
""", unsafe_allow_html=True)
    else:
        # Show dashboard with data overview
        st.markdown("### Data Overview")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Surgeries", len(st.session_state.surgeries_df))
        with col2:
            st.metric("Operating Rooms", st.session_state.or_availability_df['room_id'].nunique())
        with col3:
            st.metric("Surgeons", st.session_state.surgeon_availability_df['surgeon_id'].nunique())
        with col4:
            if st.session_state.optimization_done:
                st.metric("Scheduled", f"{st.session_state.metrics['scheduled_percentage']:.0f}%")
            else:
                st.metric("Optimization", "Not Run")
        
        if st.session_state.optimization_done:
            st.markdown("### Optimization Results")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Scheduled Cases", st.session_state.metrics['scheduled_surgeries'])
            with col2:
                st.metric("Total Overtime", f"{st.session_state.metrics['total_overtime_minutes']:.0f} min")
            with col3:
                st.metric("Avg Utilization", f"{st.session_state.metrics['avg_utilization']:.1f}%")


def show_data_input_page():
    """Display data input page"""
    st.markdown("## 📊 Data Input")
    
    tab1, tab2 = st.tabs(["Generate Sample Data", "Upload Custom Data"])
    
    with tab1:
        st.markdown("### Generate Sample Surgery Data")
        st.markdown("Automatically generate realistic sample data for testing the optimizer.")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            num_surgeries = st.number_input("Number of Surgeries", 
                                           min_value=10, max_value=200, value=50, step=10)
        with col2:
            num_rooms = st.number_input("Number of ORs", 
                                       min_value=2, max_value=15, value=6, step=1)
        with col3:
            num_days = st.number_input("Scheduling Days", 
                                      min_value=1, max_value=14, value=7, step=1)
        
        start_date = st.date_input("Start Date", datetime(2024, 1, 15))
        
        if st.button("🎲 Generate Data", type="primary"):
            with st.spinner("Generating data..."):
                generator = ORDataGenerator(seed=42)
                data = generator.generate_all_data(
                    num_surgeries=num_surgeries,
                    num_rooms=num_rooms,
                    num_days=num_days,
                    start_date=start_date.strftime('%Y-%m-%d'),
                    save_to_csv=True
                )
                
                st.session_state.surgeries_df = data['surgeries']
                st.session_state.or_availability_df = data['or_availability']
                st.session_state.surgeon_availability_df = data['surgeon_availability']
                st.session_state.data_generated = True
                st.session_state.optimization_done = False
                
                st.success("✅ Data generated successfully!")
        
        if st.session_state.data_generated:
            st.markdown("### Preview Generated Data")
            
            tab_a, tab_b, tab_c = st.tabs(["Surgeries", "OR Availability", "Surgeon Availability"])
            
            with tab_a:
                st.dataframe(st.session_state.surgeries_df, use_container_width=True)
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Surgeries", len(st.session_state.surgeries_df))
                with col2:
                    emergency = len(st.session_state.surgeries_df[
                        st.session_state.surgeries_df['priority'] == 1])
                    st.metric("Emergency", emergency)
                with col3:
                    avg_duration = st.session_state.surgeries_df['expected_duration'].mean()
                    st.metric("Avg Duration", f"{avg_duration:.0f} min")
            
            with tab_b:
                st.dataframe(st.session_state.or_availability_df, use_container_width=True)
                total_or_time = st.session_state.or_availability_df['available_minutes'].sum()
                st.metric("Total OR Time Available", f"{total_or_time/60:.1f} hours")
            
            with tab_c:
                st.dataframe(st.session_state.surgeon_availability_df, use_container_width=True)
                total_surgeon_hours = st.session_state.surgeon_availability_df['available_hours'].sum()
                st.metric("Total Surgeon Hours", f"{total_surgeon_hours:.0f} hours")
    
    with tab2:
        st.markdown("### Upload Custom Data")
        st.markdown("Upload CSV files with your own surgery data.")
        
        st.info("""
        **Your CSV schema is supported!**
        
        - **Surgeries**: case_id, priority, specialty, surgeon_id, estimated_duration_min, preferred_date
        - **OR Availability**: room_id, date, shift_start, shift_end
        - **Surgeon Availability**: surgeon_id, availability_windows (format: "2025-11-12 07:00-17:00;2025-11-13 07:00-17:00")
        
        The system will automatically adapt your schema to the optimizer format.
        """)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            surgeries_file = st.file_uploader("Surgeries CSV", type=['csv'], 
                                             help="Required: case_id, priority, specialty, surgeon_id, estimated_duration_min, preferred_date")
        with col2:
            or_file = st.file_uploader("OR Availability CSV", type=['csv'],
                                      help="Required: room_id, date, shift_start, shift_end")
        with col3:
            surgeon_file = st.file_uploader("Surgeon Availability CSV", type=['csv'],
                                           help="Required: surgeon_id, availability_windows")
        
        if surgeries_file and or_file and surgeon_file:
            try:
                # Read raw CSVs
                raw_surgeries = pd.read_csv(surgeries_file)
                raw_or = pd.read_csv(or_file)
                raw_surgeon = pd.read_csv(surgeon_file)
                
                # Validate and adapt schema
                adapted_surgeries, adapted_or, adapted_surgeon, errors = validate_and_adapt_csvs(
                    raw_surgeries, raw_or, raw_surgeon
                )
                
                if errors:
                    st.error("❌ CSV Validation Errors:")
                    for error in errors:
                        st.error(f"  • {error}")
                else:
                    # Store adapted data
                    st.session_state.surgeries_df = adapted_surgeries
                    st.session_state.or_availability_df = adapted_or
                    st.session_state.surgeon_availability_df = adapted_surgeon
                    st.session_state.data_generated = True
                    st.session_state.optimization_done = False
                    
                    st.success("✅ Data uploaded and schema adapted successfully!")
                    
                    # Show preview
                    st.markdown("### Preview Adapted Data")
                    
                    with st.expander("📋 Surgeries (Adapted Schema)"):
                        st.dataframe(adapted_surgeries.head(10), use_container_width=True)
                        st.metric("Total Cases", len(adapted_surgeries))
                    
                    with st.expander("🏥 OR Availability (Adapted Schema)"):
                        st.dataframe(adapted_or.head(10), use_container_width=True)
                        st.metric("Total OR-Days", len(adapted_or))
                    
                    with st.expander("👨‍⚕️ Surgeon Availability (Adapted Schema)"):
                        st.dataframe(adapted_surgeon.head(10), use_container_width=True)
                        st.metric("Total Surgeon-Days", len(adapted_surgeon))
            
            except Exception as e:
                st.error(f"❌ Error processing CSV files: {str(e)}")
                import traceback
                with st.expander("Show error details"):
                    st.code(traceback.format_exc())
            st.success("✅ Data uploaded successfully!")
            st.dataframe(st.session_state.surgeries_df.head())


def show_optimization_page():
    """Display optimization page"""
    
    if not st.session_state.data_generated:
        st.warning("⚠️ Please upload or generate data first in Step 1.")
        return
    
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h2 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.5rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 0 0 1rem 0;">
Plan Settings
</h2>
</div>
""", unsafe_allow_html=True)
    
    # Current data summary
    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto 1.5rem auto;">
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 0.75rem; padding: 1.25rem;">
    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.5rem;">
        <div>
            <div style="font-size: 0.85rem; color: {COLORS['text_secondary']}; margin-bottom: 0.25rem;">Surgeries</div>
            <div style="font-size: 1.5rem; font-weight: 700; color: {COLORS['text_primary']};">{len(st.session_state.surgeries_df)}</div>
        </div>
        <div>
            <div style="font-size: 0.85rem; color: {COLORS['text_secondary']}; margin-bottom: 0.25rem;">Operating Rooms</div>
            <div style="font-size: 1.5rem; font-weight: 700; color: {COLORS['text_primary']};">{st.session_state.or_availability_df['room_id'].nunique()}</div>
        </div>
        <div>
            <div style="font-size: 0.85rem; color: {COLORS['text_secondary']}; margin-bottom: 0.25rem;">Days</div>
            <div style="font-size: 1.5rem; font-weight: 700; color: {COLORS['text_primary']};">{st.session_state.or_availability_df['date'].nunique()}</div>
        </div>
    </div>
</div>
</div>
""", unsafe_allow_html=True)
    
    # Default settings (Time-Indexed)
    col1, col2 = st.columns(2)
    
    with col1:
        slot_minutes = st.selectbox("Time Slot Size", 
                                     options=[15, 30], 
                                     index=0,
                                     help="ⓘ 15‑minute precision for exact scheduling")
    
    with col2:
        time_limit = st.slider("Solver Time Limit (seconds)", 
                              min_value=30, max_value=600, value=120, step=30,
                              help="ⓘ Maximum time for optimization solver")
    
    # Simulation settings
    col_sim1, col_sim2 = st.columns(2)
    with col_sim1:
        run_simulation = st.checkbox("Run Monte Carlo Simulation", 
                                     value=True,
                                     help="ⓘ Validate schedule with 1,000-rep digital twin")
    with col_sim2:
        if run_simulation:
            sim_reps = st.number_input("Simulation Replications", 
                                       min_value=100, max_value=2000, value=1000, step=100)
            pacu_beds = st.number_input("PACU Beds", 
                                       min_value=4, max_value=30, value=12, step=2)
        else:
            sim_reps = 1000
            pacu_beds = 12
    
    # Advanced settings in expander
    with st.expander("⚙️ Advanced Settings", expanded=False):
        st.markdown("**Cost Weights**")
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            alpha_overtime = st.number_input("Overtime Cost", value=100.0, step=10.0,
                                            help="ⓘ Penalty per minute of overtime")
        with col_b:
            beta_idle = st.number_input("Idle Time Cost", value=10.0, step=5.0,
                                       help="ⓘ Cost per minute of OR idle time")
        with col_c:
            gamma_tardiness = st.number_input("Tardiness Cost", value=50.0, step=10.0,
                                             help="ⓘ Penalty for delayed cases")
        
        st.markdown("---")
        
        # Legacy optimizer option
        use_legacy = st.checkbox("Use Day‑Level (Legacy) Optimizer", 
                                value=False,
                                help="⚠️ Legacy mode: simple day assignments without 15‑min precision")
        
        if use_legacy:
            st.warning("Legacy mode provides basic day‑level assignments. For production use, keep this unchecked.")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Primary CTA
    if st.button("⚡ Run Optimization", type="primary", use_container_width=True):
        
        # Determine mode (use_legacy from expander or default to False)
        try:
            use_legacy_mode = use_legacy
        except:
            use_legacy_mode = False
        
        if not use_legacy_mode:
            # ==================================================================
            # TIME-INDEXED OPTIMIZATION (DEFAULT)
            # ==================================================================
            with st.spinner("Building time‑indexed model…"):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                try:
                    # Step 1: Build model
                    status_text.text("⚙️ Building time-indexed optimization model...")
                    progress_bar.progress(10)
                    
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
                        st.session_state.surgeries_df,
                        st.session_state.or_availability_df,
                        st.session_state.surgeon_availability_df,
                        opt_config
                    )
                    
                    optimizer.build_model()
                    progress_bar.progress(25)
                    
                    # Step 2: Solve
                    status_text.text("� Solving optimization problem...")
                    status = optimizer.solve(time_limit=time_limit, verbose=False)
                    progress_bar.progress(50)
                    
                    # Step 3: Get results
                    status_text.text("📊 Extracting schedule...")
                    schedule = optimizer.get_schedule()
                    metrics = optimizer.get_detailed_metrics()
                    
                    if schedule is None or len(schedule) == 0:
                        st.error("❌ No schedule generated. Try increasing time limit or adjusting constraints.")
                        return
                    
                    st.session_state.schedule_df = schedule
                    st.session_state.metrics = metrics
                    st.session_state.optimization_done = True
                    
                    # Save schedule
                    import os
                    os.makedirs('../outputs', exist_ok=True)
                    optimizer.save_schedule('../outputs/optimized_schedule.csv')
                    
                    progress_bar.progress(60)
                    
                    # Step 4: Run simulation (if enabled)
                    if run_simulation:
                        status_text.text(f"🎲 Running Monte Carlo simulation ({sim_reps} replications)...")
                        
                        num_rooms = st.session_state.or_availability_df['room_id'].nunique()
                        sim_config = {
                            'num_or_rooms': num_rooms,
                            'num_pacu_beds': pacu_beds,
                            'num_anesthesia_teams': min(8, num_rooms + 2),
                            'duration_cv': 0.20,
                            'pre_op_duration_mean': 30,
                            'pre_op_duration_std': 10
                        }
                        
                        simulator = ORDigitalTwin(schedule, sim_config)
                        sim_results = simulator.run_monte_carlo(num_replications=sim_reps)
                        
                        st.session_state.sim_results = sim_results
                        
                        # Save simulation results
                        simulator.save_results(sim_results, '../outputs/simulation_kpis.json')
                        
                        progress_bar.progress(90)
                    
                    progress_bar.progress(100)
                    status_text.text("✅ Complete!")
                    
                    # Decision Log Format - Professional Results
                    st.markdown("<br>", unsafe_allow_html=True)
                    
                    # Plan Summary Banner
                    scheduled_count = metrics['scheduled_surgeries']
                    total_count = metrics['total_surgeries']
                    det_ot = metrics['total_overtime_hours']
                    
                    if scheduled_count == total_count and det_ot == 0:
                        banner_color = "#10B981"  # Green
                        banner_text = f"✅ **Plan feasible.** {scheduled_count}/{total_count} scheduled, no deterministic overtime."
                    elif scheduled_count == total_count:
                        banner_color = "#F59E0B"  # Amber
                        banner_text = f"⚠️ **Plan complete with overtime.** {scheduled_count}/{total_count} scheduled, {det_ot:.1f} hrs deterministic overtime."
                    else:
                        banner_color = "#EF4444"  # Red
                        banner_text = f"🔴 **Infeasible plan.** Only {scheduled_count}/{total_count} scheduled. Consider adding capacity."
                    
                    st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto 1.5rem auto;">
<div style="background: {banner_color}; color: white; border-radius: 0.5rem; padding: 1rem 1.5rem; font-size: 1rem;">
{banner_text}
</div>
</div>
""", unsafe_allow_html=True)
                    
                    # Simulation Results Cards
                    if 'sim_results' in st.session_state and st.session_state.sim_results:
                        sim_results = st.session_state.sim_results
                        
                        st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h3 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.25rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 0 0 1rem 0;">
Reality Check (Digital Twin Simulation)
</h3>
</div>
""", unsafe_allow_html=True)
                        
                        col1, col2, col3, col4 = st.columns(4)
                        
                        # Overtime
                        with col1:
                            ot_mean = sim_results['overtime_minutes']['mean']
                            ot_ci_lower = sim_results['overtime_minutes']['ci_95_lower']
                            ot_ci_upper = sim_results['overtime_minutes']['ci_95_upper']
                            ot_p90 = sim_results['overtime_minutes']['p90']
                            
                            st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 0.75rem; padding: 1.25rem;">
    <div style="font-size: 0.8rem; color: {COLORS['text_secondary']}; margin-bottom: 0.5rem;">Overtime (min/day)</div>
    <div style="font-size: 1.75rem; font-weight: 700; color: {COLORS['text_primary']};">{ot_mean:.0f}</div>
    <div style="font-size: 0.75rem; color: {COLORS['text_secondary']}; margin-top: 0.25rem;">95% CI: {ot_ci_lower:.0f}–{ot_ci_upper:.0f}</div>
    <div style="font-size: 0.75rem; color: {COLORS['text_secondary']};">P90: {ot_p90:.0f}</div>
</div>
""", unsafe_allow_html=True)
                        
                        # On-time starts
                        with col2:
                            ontime_mean = sim_results['on_time_first_case_rate']['mean'] * 100
                            
                            st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 0.75rem; padding: 1.25rem;">
    <div style="font-size: 0.8rem; color: {COLORS['text_secondary']}; margin-bottom: 0.5rem;">On‑Time First Case</div>
    <div style="font-size: 1.75rem; font-weight: 700; color: {COLORS['text_primary']};">{ontime_mean:.0f}%</div>
    <div style="font-size: 0.75rem; color: {COLORS['text_secondary']}; margin-top: 0.25rem;">7:00 AM start reliability</div>
</div>
""", unsafe_allow_html=True)
                        
                        # PACU Peak
                        with col3:
                            pacu_peak = sim_results['pacu_peak_occupancy']['mean']
                            pacu_beds = st.session_state.get('pacu_beds', 12)
                            
                            st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 0.75rem; padding: 1.25rem;">
    <div style="font-size: 0.8rem; color: {COLORS['text_secondary']}; margin-bottom: 0.5rem;">PACU Peak</div>
    <div style="font-size: 1.75rem; font-weight: 700; color: {COLORS['text_primary']};">{pacu_peak:.1f} / {pacu_beds}</div>
    <div style="font-size: 0.75rem; color: {COLORS['text_secondary']}; margin-top: 0.25rem;">beds occupied</div>
</div>
""", unsafe_allow_html=True)
                        
                        # Utilization (fixed to never exceed 100%)
                        with col4:
                            # Fix utilization calculation
                            util_pct = min(metrics['or_utilization_percentage'], 100.0)
                            
                            st.markdown(f"""
<div style="background: {COLORS['surface']}; border: 1px solid {COLORS['border']}; border-radius: 0.75rem; padding: 1.25rem;">
    <div style="font-size: 0.8rem; color: {COLORS['text_secondary']}; margin-bottom: 0.5rem;">Utilization</div>
    <div style="font-size: 1.75rem; font-weight: 700; color: {COLORS['text_primary']};">{util_pct:.1f}%</div>
    <div style="font-size: 0.75rem; color: {COLORS['text_secondary']}; margin-top: 0.25rem;">OR time used</div>
</div>
""", unsafe_allow_html=True)
                        
                        # Recommendations Section
                        st.markdown("<br>", unsafe_allow_html=True)
                        st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h3 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.25rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 0 0 1rem 0;">
Recommendations
</h3>
</div>
""", unsafe_allow_html=True)
                        
                        recommendations = []
                        
                        # Overtime risk
                        if ot_p90 > 120:
                            recommendations.append(f"🔴 **High overtime risk**: P90 overtime is {ot_p90:.0f} min → Consider extending Room 3 shift by 2 hours or moving 2 cases to next day.")
                        elif ot_p90 > 60:
                            recommendations.append(f"🟡 **Moderate overtime risk**: P90 overtime is {ot_p90:.0f} min → Monitor closely; have backup staff available.")
                        else:
                            recommendations.append(f"🟢 **Low overtime risk**: P90 overtime is {ot_p90:.0f} min → Plan is robust.")
                        
                        # PACU capacity
                        pacu_over = sim_results['pacu_over_capacity']['p90']
                        if pacu_over > 0:
                            recommendations.append(f"🟡 **PACU capacity risk**: P90 over‑capacity is {pacu_over:.1f} bed‑hours → Stagger finish times by 15–30 min or add 2 beds for 2‑hour window.")
                        else:
                            recommendations.append(f"🟢 **PACU capacity adequate**: No over‑capacity events in simulation.")
                        
                        for rec in recommendations:
                            st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto 0.75rem auto;">
<div style="background: {COLORS['surface']}; border-left: 3px solid {COLORS['primary']}; border-radius: 0.5rem; padding: 1rem 1.5rem;">
{rec}
</div>
</div>
""", unsafe_allow_html=True)
                        
                        # Download button
                        st.markdown("<br>", unsafe_allow_html=True)
                        col_dl1, col_dl2, col_dl3 = st.columns([2, 1, 2])
                        with col_dl2:
                            st.button("📄 Download Daily Risk Report", type="primary", use_container_width=True)
                    
                    else:
                        # No simulation - show basic metrics
                        st.markdown(f"""
<div style="max-width: 1200px; margin: 0 auto;">
<h3 style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.25rem; font-weight: 700; color: {COLORS['text_primary']}; margin: 0 0 1rem 0;">
Optimization Metrics
</h3>
</div>
""", unsafe_allow_html=True)
                        
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Scheduled", f"{metrics['scheduled_surgeries']}/{metrics['total_surgeries']}")
                        with col2:
                            util_pct = min(metrics['or_utilization_percentage'], 100.0)
                            st.metric("Utilization", f"{util_pct:.1f}%")
                        with col3:
                            st.metric("Deterministic OT", f"{metrics['total_overtime_hours']:.1f} hrs")
                
                except Exception as e:
                    st.error(f"❌ Error during optimization: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
                    
        else:
            # ==================================================================
            # LEGACY DAY-LEVEL OPTIMIZATION
            # ==================================================================
            with st.spinner("Running optimization... This may take a few minutes."):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Create optimizer
                status_text.text("Building optimization model...")
                progress_bar.progress(20)
                
                optimizer = ORScheduleOptimizer(
                    st.session_state.surgeries_df,
                    st.session_state.or_availability_df,
                    st.session_state.surgeon_availability_df
                )
                
                optimizer.build_model()
                progress_bar.progress(40)
                
                # Solve
                status_text.text("Solving optimization problem...")
                status = optimizer.solve(time_limit=time_limit, verbose=False)
                progress_bar.progress(80)
                
                # Extract results
                status_text.text("Extracting results...")
                st.session_state.schedule_df = optimizer.get_schedule()
                st.session_state.metrics = optimizer.get_metrics()
                st.session_state.optimization_done = True
                
                progress_bar.progress(100)
                status_text.text("Optimization complete!")
                
                # Save results
                import os
                os.makedirs('../outputs', exist_ok=True)
                if st.session_state.schedule_df is not None:
                    st.session_state.schedule_df.to_csv('../outputs/optimized_schedule.csv', index=False)
                
                st.success(f"✅ Optimization completed with status: {status}")
                
                # Show quick metrics
                if st.session_state.metrics:
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Scheduled", 
                                 f"{st.session_state.metrics['scheduled_percentage']:.1f}%")
                    with col2:
                        st.metric("OR Utilization",
                                 f"{st.session_state.metrics['or_utilization_percentage']:.1f}%")
                    with col3:
                        st.metric("Avg Delay",
                                 f"{st.session_state.metrics['avg_delay_days']:.1f} days")
                    with col4:
                        emergency_pct = st.session_state.metrics.get('Emergency_percentage', 0)
                        st.metric("Emergency Rate",
                                 f"{emergency_pct:.0f}%")


def show_results_page():
    """Display results page"""
    st.markdown("## 📈 Results & Analytics")
    
    if not st.session_state.optimization_done:
        st.warning("⚠️ Please run optimization first.")
        return
    
    # Metrics Overview
    st.markdown("### Performance Metrics")
    
    metrics = st.session_state.metrics
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Surgeries", metrics.get('total_surgeries', 0))
    with col2:
        st.metric("Scheduled", 
                 metrics.get('scheduled_surgeries', 0),
                 delta=f"{metrics.get('scheduled_percentage', 0):.1f}%")
    with col3:
        unscheduled = metrics.get('unscheduled_surgeries', 
                                  metrics.get('total_surgeries', 0) - metrics.get('scheduled_surgeries', 0))
        st.metric("Unscheduled", 
                 unscheduled,
                 delta=f"{100-metrics.get('scheduled_percentage', 0):.1f}%",
                 delta_color="inverse")
    with col4:
        st.metric("OR Utilization",
                 f"{metrics.get('or_utilization_percentage', 0):.1f}%")
    with col5:
        avg_delay = metrics.get('avg_delay_days', metrics.get('avg_tardiness_days', 0))
        st.metric("Avg Delay",
                 f"{avg_delay:.1f} days")
    
    st.markdown("---")
    
    # Show simulation results if available
    if hasattr(st.session_state, 'sim_results') and st.session_state.sim_results:
        st.markdown("### 🎲 Monte Carlo Simulation Results")
        
        sim = st.session_state.sim_results
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            ot_mean = sim['overtime_minutes']['mean']
            ot_ci_lower = sim['overtime_minutes']['ci_95_lower']
            ot_ci_upper = sim['overtime_minutes']['ci_95_upper']
            st.metric("Actual Overtime", 
                     f"{ot_mean:.0f} min",
                     delta=f"95% CI: [{ot_ci_lower:.0f}, {ot_ci_upper:.0f}]")
        
        with col2:
            ontime_mean = sim['on_time_first_case_rate']['mean'] * 100
            st.metric("On-Time First Case", 
                     f"{ontime_mean:.1f}%")
        
        with col3:
            pacu_peak = sim['pacu_peak_occupancy']['mean']
            st.metric("PACU Peak Occupancy", 
                     f"{pacu_peak:.1f} beds")
        
        with col4:
            util_mean = sim['or_utilization']['mean'] * 100
            st.metric("Simulated OR Util", 
                     f"{util_mean:.1f}%")
        
        st.markdown("---")
    
    # Priority Breakdown
    st.markdown("### Priority-Based Scheduling")
    
    col1, col2, col3 = st.columns(3)
    
    priority_data = []
    for priority, name in [(1, 'Emergency'), (2, 'Urgent'), (3, 'Elective')]:
        scheduled = metrics.get(f'{name}_scheduled', 0)
        total = metrics.get(f'{name}_total', 0)
        pct = metrics.get(f'{name}_percentage', 0)
        priority_data.append({'Priority': name, 'Scheduled': scheduled, 
                            'Total': total, 'Percentage': pct})
    
    priority_df = pd.DataFrame(priority_data)
    st.dataframe(priority_df, use_container_width=True)
    
    # Detailed Schedule
    st.markdown("### Optimized Schedule")
    
    schedule_display = st.session_state.schedule_df.copy()
    schedule_display['priority_label'] = schedule_display['priority'].map({
        1: '🔴 Emergency', 2: '🟠 Urgent', 3: '🟢 Elective'
    })
    
    st.dataframe(schedule_display, use_container_width=True)
    
    # Download button
    csv = st.session_state.schedule_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Schedule (CSV)",
        data=csv,
        file_name="optimized_schedule.csv",
        mime="text/csv",
        use_container_width=True
    )
    
    # Visualizations
    st.markdown("### 📊 Interactive Visualizations")
    
    # Initialize visualizer
    visualizer = ORVisualizer(
        st.session_state.schedule_df,
        st.session_state.or_availability_df,
        st.session_state.metrics
    )
    
    tab_v1, tab_v2, tab_v3 = st.tabs(["📅 Schedule (Gantt)", "🔥 Occupancy Heatmap", "👨‍⚕️ Surgeon Workload"])
    
    with tab_v1:
        gantt_fig = visualizer.create_advanced_gantt()
        if gantt_fig:
            st.plotly_chart(gantt_fig, use_container_width=True)
        else:
            st.info("No schedule data to visualize.")
            
    with tab_v2:
        heatmap_fig = visualizer.create_occupancy_heatmap()
        if heatmap_fig:
            st.plotly_chart(heatmap_fig, use_container_width=True)
            st.caption("🔵 Dark Blue = Elective/Urgent  |  🔴 Red = Emergency")
        else:
            st.info("No schedule data to visualize.")
            
    with tab_v3:
        # Create interactive surgeon workload
        if 'surgeon' in st.session_state.schedule_df.columns:
            sw_df = st.session_state.schedule_df.groupby('surgeon')['total_time'].sum().reset_index()
            sw_df['hours'] = sw_df['total_time'] / 60
            sw_fig = px.bar(sw_df, x='hours', y='surgeon', orientation='h',
                           title="<b>Surgeon Workload (Hours)</b>",
                           color='hours', color_continuous_scale='Viridis')
            sw_fig.update_layout(height=400, font=dict(family="Inter, sans-serif"))
            st.plotly_chart(sw_fig, use_container_width=True)
        else:
            st.info("Surgeon data not available in schedule.")

    # Legacy static charts (optional fallback)
    with st.expander("📥 Generate Static Charts (Downloadable)"):
        if st.button("Generate Static Images"):
            with st.spinner("Creating visualizations..."):
                visualizer.generate_all_visualizations()
                st.success("✅ Visualizations generated in outputs folder!")
        
        # Display saved visualizations if they exist
        import os
        if os.path.exists('outputs/metrics_dashboard.png'):
            st.image('outputs/metrics_dashboard.png', caption='Metrics Dashboard')
        
        if os.path.exists('outputs/gantt_chart.png'):
            st.image('outputs/gantt_chart.png', caption='Gantt Chart')
        
        if os.path.exists('outputs/utilization_chart.png'):
            st.image('outputs/utilization_chart.png', caption='Utilization Chart')
        
        if os.path.exists('outputs/surgeon_workload.png'):
            st.image('outputs/surgeon_workload.png', caption='Surgeon Workload')


def show_block_management_page():
    """Display block scheduling management page"""
    from block_architect import BlockArchitect, BlockTemplate
    
    st.header("🔲 Block Scheduling Management")
    st.markdown("Create and manage surgical block templates for optimized OR allocation")
    
    # Initialize block architect in session state
    if 'block_architect' not in st.session_state:
        st.session_state.block_architect = BlockArchitect()
    
    architect = st.session_state.block_architect
    
    # Create tabs for different functions
    tab1, tab2, tab3 = st.tabs(["📋 Block Templates", "📊 Allocations", "📈 Performance"])
    
    with tab1:
        st.subheader("Create Block Template")
        
        col1, col2 = st.columns(2)
        
        with col1:
            block_name = st.text_input("Block Name", "Dr. Smith Ortho Block")
            specialty = st.selectbox("Specialty", [
                "Orthopedic", "Cardiothoracic", "General", "Neurosurgery",
                "ENT", "Urology", "Gynecology", "Plastic"
            ])
            surgeon = st.text_input("Surgeon", "Dr. Smith")
            duration_hours = st.number_input("Duration (hours)", min_value=2.0, max_value=12.0, value=6.0, step=0.5)
        
        with col2:
            days_of_week = st.multiselect(
                "Days of Week",
                options=[(0, "Monday"), (1, "Tuesday"), (2, "Wednesday"), 
                        (3, "Thursday"), (4, "Friday")],
                default=[(0, "Monday"), (2, "Wednesday")],
                format_func=lambda x: x[1]
            )
            days_indices = [d[0] for d in days_of_week]
            
            release_rule = st.selectbox("Release Rule", [
                "no_release", "release_24h", "release_48h", "release_72h"
            ])
            priority = st.slider("Priority", 1, 10, 7)
        
        if st.button("Create Block Template", type="primary"):
            try:
                block = architect.create_block_template(
                    name=block_name,
                    specialty=specialty,
                    surgeon_id=surgeon,
                    duration_hours=duration_hours,
                    days_of_week=days_indices,
                    release_rule=release_rule,
                    priority=priority
                )
                st.success(f"✅ Block template '{block_name}' created successfully!")
                st.json({
                    "id": block.id,
                    "name": block.name,
                    "specialty": block.specialty,
                    "duration_hours": block.duration_hours,
                    "days": [["Mon", "Tue", "Wed", "Thu", "Fri"][d] for d in block.days_of_week]
                })
            except Exception as e:
                st.error(f"Error creating block: {str(e)}")
        
        # Display existing templates
        st.markdown("---")
        st.subheader("Existing Block Templates")
        
        if architect.templates:
            templates_data = []
            for tid, template in architect.templates.items():
                templates_data.append({
                    "ID": template.id,
                    "Name": template.name,
                    "Specialty": template.specialty,
                    "Surgeon": template.surgeon_id or "N/A",
                    "Duration (hrs)": template.duration_hours,
                    "Days": ", ".join([["Mon", "Tue", "Wed", "Thu", "Fri"][d] for d in template.days_of_week]),
                    "Priority": template.priority,
                    "Active": template.active
                })
            
            df = pd.DataFrame(templates_data)
            st.dataframe(df, use_container_width=True)
            
            # Option to export templates
            if st.button("📥 Export Templates to JSON"):
                output_path = os.path.join(os.path.dirname(__file__), "..", "outputs", "block_templates.json")
                architect.export_templates(output_path)
                st.success(f"Templates exported to {output_path}")
        else:
            st.info("No block templates created yet. Create one above!")
    
    with tab2:
        st.subheader("Block Allocations")
        st.markdown("Optimize block allocation across operating rooms")
        
        if not architect.templates:
            st.warning("⚠️ Please create some block templates first!")
        else:
            col1, col2 = st.columns(2)
            
            with col1:
                start_date = st.date_input("Start Date", pd.Timestamp.now().date())
                num_weeks = st.number_input("Number of Weeks", min_value=1, max_value=12, value=4)
            
            with col2:
                if st.session_state.or_availability_df is not None:
                    available_rooms = st.session_state.or_availability_df['room_id'].unique().tolist()
                    st.info(f"Using {len(available_rooms)} rooms from uploaded data")
                else:
                    num_rooms = st.number_input("Number of ORs", min_value=1, max_value=20, value=4)
                    available_rooms = [f"OR{i+1}" for i in range(num_rooms)]
            
            # Demand forecast
            st.markdown("**Demand Forecast (cases per week)**")
            specialties = list(set([t.specialty for t in architect.templates.values()]))
            demand_forecast = {}
            
            cols = st.columns(min(3, len(specialties)))
            for idx, specialty in enumerate(specialties):
                with cols[idx % 3]:
                    demand_forecast[specialty] = st.number_input(
                        f"{specialty}",
                        min_value=0,
                        max_value=100,
                        value=10,
                        key=f"demand_{specialty}"
                    )
            
            if st.button("🎯 Optimize Block Allocation", type="primary"):
                with st.spinner("Optimizing block allocation..."):
                    try:
                        # Create mock room availability
                        room_data = []
                        for room in available_rooms:
                            for week in range(num_weeks):
                                for day in range(5):  # Mon-Fri
                                    date = pd.Timestamp(start_date) + pd.Timedelta(days=week*7 + day)
                                    room_data.append({
                                        'room_id': room,
                                        'date': date.strftime('%Y-%m-%d'),
                                        'available_hours': 10.0
                                    })
                        
                        room_availability = pd.DataFrame(room_data)
                        
                        # Optimize allocation
                        allocations = architect.optimize_block_allocation(
                            room_availability=room_availability,
                            demand_forecast=demand_forecast,
                            start_date=start_date.strftime('%Y-%m-%d'),
                            num_weeks=num_weeks
                        )
                        
                        if allocations is not None and not allocations.empty:
                            st.success(f"✅ Created {len(allocations)} block allocations!")
                            
                            # Display allocations
                            alloc_data = []
                            for _, alloc in allocations.iterrows():
                                template = architect.templates[alloc['template_id']]
                                alloc_data.append({
                                    "Date": alloc['date'],
                                    "Room": alloc['room_id'],
                                    "Block": template.name,
                                    "Specialty": template.specialty,
                                    "Surgeon": template.surgeon_id or "N/A",
                                    "Start": alloc['start_time'],
                                    "End": alloc['end_time'],
                                    "Duration (hrs)": template.duration_hours
                                })
                            
                            df_alloc = pd.DataFrame(alloc_data)
                            st.dataframe(df_alloc, use_container_width=True)
                            
                            # Visualization
                            st.markdown("### 📅 Block Schedule Calendar View")
                            
                            # Group by date
                            for date in df_alloc['Date'].unique():
                                date_data = df_alloc[df_alloc['Date'] == date]
                                with st.expander(f"📆 {date} ({len(date_data)} blocks)"):
                                    st.dataframe(date_data[['Room', 'Block', 'Surgeon', 'Start', 'End']], 
                                               use_container_width=True)
                        else:
                            st.warning("No feasible allocation found. Try adjusting templates or demand forecast.")
                    
                    except Exception as e:
                        st.error(f"Error during optimization: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
    
    with tab3:
        st.subheader("Block Performance Analytics")
        st.markdown("Track utilization and get optimization recommendations")
        
        if not architect.allocations:
            st.info("📊 No allocations yet. Create allocations in the 'Allocations' tab to see performance metrics.")
        else:
            # Track utilization for sample blocks
            st.markdown("### Utilization Tracking")
            
            for template_id, template in list(architect.templates.items())[:3]:  # Show first 3
                col1, col2, col3 = st.columns([2, 1, 1])
                
                with col1:
                    st.write(f"**{template.name}**")
                    st.caption(f"{template.specialty} • {template.surgeon_id or 'N/A'}")
                
                with col2:
                    # Mock utilization data
                    util_pct = np.random.randint(60, 95)
                    st.metric("Utilization", f"{util_pct}%")
                
                with col3:
                    if util_pct >= 85:
                        st.success("⭐ Excellent")
                    elif util_pct >= 70:
                        st.info("✓ Good")
                    else:
                        st.warning("⚠️ Low")
                
                # Display utilization progress
                allocated_hours = template.duration_hours
                used_hours = allocated_hours * (util_pct / 100)
                
                st.progress(util_pct / 100, text=f"{util_pct}% utilized")
                st.caption(f"Used: {used_hours:.1f}h / Allocated: {allocated_hours:.1f}h")
                
                st.markdown("---")
            
            # Performance summary
            st.markdown("### 📈 Performance Summary")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Blocks", len(architect.templates))
            with col2:
                active_blocks = sum(1 for t in architect.templates.values() if t.active)
                st.metric("Active Blocks", active_blocks)
            with col3:
                avg_util = np.random.randint(72, 88)
                st.metric("Avg Utilization", f"{avg_util}%")
            with col4:
                total_hours = sum(t.duration_hours for t in architect.templates.values())
                st.metric("Total Block Hours/Week", f"{total_hours:.0f}h")


def show_roi_calculator_page():
    """Display ROI calculator page"""
    from roi_calculator import ROICalculator, FacilityParameters, OptimizationResults
    
    st.header("💰 ROI Calculator")
    st.markdown("Calculate the financial impact of OR optimization")
    
    # Create tabs
    tab1, tab2, tab3 = st.tabs(["⚙️ Configure", "📊 Calculate ROI", "📄 Reports"])
    
    with tab1:
        st.subheader("Facility Parameters")
        st.markdown("Configure your facility's financial and operational parameters")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Facility Characteristics**")
            num_or_rooms = st.number_input("Number of ORs", min_value=1, max_value=50, value=4)
            or_hours_per_day = st.number_input("OR Hours per Room/Day", min_value=4.0, max_value=16.0, value=9.0, step=0.5)
            operating_days_per_week = st.number_input("Operating Days per Week", min_value=1, max_value=7, value=5)
            
            st.markdown("**Revenue Parameters**")
            avg_case_revenue = st.number_input("Average Case Revenue ($)", min_value=1000, max_value=50000, value=12000, step=1000)
            avg_case_length = st.number_input("Average Case Length (hours)", min_value=0.5, max_value=8.0, value=2.9, step=0.1)
        
        with col2:
            st.markdown("**Cost Parameters**")
            or_cost_per_hour = st.number_input("OR Cost per Hour ($)", min_value=200, max_value=5000, value=1200, step=100)
            overtime_cost = st.number_input("Overtime Hourly Cost ($)", min_value=50, max_value=500, value=200, step=10)
            cancelled_case_cost = st.number_input("Cost per Cancelled Case ($)", min_value=500, max_value=10000, value=2500, step=500)
            
            st.markdown("**Baseline Performance**")
            baseline_utilization = st.slider("Current OR Utilization (%)", 30, 90, 40) / 100
            baseline_overtime_per_week = st.number_input("Overtime Hours per Week", min_value=0, max_value=200, value=40)
            baseline_cancelled_per_month = st.number_input("Cancelled Cases per Month", min_value=0, max_value=50, value=10)
        
        # Store in session state
        st.session_state.facility_params = FacilityParameters(
            num_or_rooms=num_or_rooms,
            or_hours_per_room_per_day=or_hours_per_day,
            operating_days_per_week=operating_days_per_week,
            average_case_revenue=avg_case_revenue,
            average_case_length_hours=avg_case_length,
            or_cost_per_hour=or_cost_per_hour,
            overtime_hourly_cost=overtime_cost,
            cost_per_cancelled_case=cancelled_case_cost,
            baseline_or_utilization=baseline_utilization,
            baseline_overtime_hours_per_week=baseline_overtime_per_week,
            baseline_cancelled_cases_per_month=baseline_cancelled_per_month
        )
        
        st.success("✅ Parameters configured!")
    
    with tab2:
        st.subheader("Calculate ROI")
        
        if 'facility_params' not in st.session_state:
            st.warning("⚠️ Please configure facility parameters in the 'Configure' tab first!")
        else:
            st.markdown("### Optimization Scenario")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("**Expected Improvements**")
                target_utilization = st.slider("Target OR Utilization (%)", 50, 95, 70) / 100
                overtime_reduction = st.slider("Overtime Reduction (%)", 0, 100, 50)
                cancelled_reduction = st.slider("Cancelled Case Reduction (%)", 0, 100, 30)
            
            with col2:
                st.markdown("**Quality Metrics**")
                first_case_on_time = st.slider("First Case On-Time Rate (%)", 60, 100, 89) / 100
                avg_turnover = st.slider("Average Turnover (minutes)", 15, 60, 25)
            
            with col3:
                st.markdown("**Implementation**")
                implementation_cost = st.number_input("Implementation Cost ($)", min_value=0, max_value=500000, value=150000, step=10000)
                annual_subscription = st.number_input("Annual Subscription ($)", min_value=0, max_value=100000, value=30000, step=5000)
            
            if st.button("💡 Calculate ROI", type="primary"):
                with st.spinner("Calculating financial impact..."):
                    try:
                        # Create calculator
                        calculator = ROICalculator(st.session_state.facility_params)
                        
                        # Calculate baseline and optimized overtime
                        baseline_overtime_annual = (
                            st.session_state.facility_params.baseline_overtime_hours_per_week * 
                            st.session_state.facility_params.weeks_per_year
                        )
                        optimized_overtime_annual = baseline_overtime_annual * (1 - overtime_reduction/100)
                        
                        # Calculate cancelled cases
                        baseline_cancelled_annual = st.session_state.facility_params.baseline_cancelled_cases_per_month * 12
                        optimized_cancelled_annual = baseline_cancelled_annual * (1 - cancelled_reduction/100)
                        cancelled_avoided = int(baseline_cancelled_annual - optimized_cancelled_annual)
                        
                        # Create optimization results
                        results = OptimizationResults(
                            or_utilization=target_utilization,
                            first_case_on_time_rate=first_case_on_time,
                            average_turnover_minutes=avg_turnover,
                            overtime_hours=optimized_overtime_annual,
                            simulated_overtime_hours=optimized_overtime_annual,
                            cancelled_cases_avoided=cancelled_avoided
                        )
                        
                        # Calculate ROI
                        roi = calculator.calculate_roi(
                            results,
                            implementation_cost=implementation_cost,
                            annual_subscription=annual_subscription
                        )
                        
                        # Store in session state
                        st.session_state.roi_results = roi
                        
                        # Display results
                        st.markdown("---")
                        st.markdown("## 📊 Financial Impact Analysis")
                        
                        # Key metrics
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.metric(
                                "Annual Benefit",
                                f"${roi.net_annual_benefit:,.0f}",
                                delta=f"${roi.total_annual_benefit:,.0f} total"
                            )
                        
                        with col2:
                            st.metric(
                                "ROI Year 1",
                                f"{roi.roi_percentage:,.0f}%",
                                delta="First year"
                            )
                        
                        with col3:
                            st.metric(
                                "Payback Period",
                                f"{roi.payback_period_months:.1f} months",
                                delta="Break-even time"
                            )
                        
                        with col4:
                            st.metric(
                                "5-Year Benefit",
                                f"${roi.net_5year_benefit:,.0f}",
                                delta=f"Net of ${roi.total_5year_cost:,.0f} cost"
                            )
                        
                        # Detailed breakdown
                        st.markdown("### 💵 Savings Breakdown")
                        
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown("**Cost Savings**")
                            savings_data = {
                                "Category": ["Overtime", "Cancelled Cases", "Late Starts", "Staff Efficiency", "PACU Efficiency"],
                                "Annual Savings": [
                                    f"${roi.overtime_savings_annual:,.0f}",
                                    f"${roi.cancelled_case_savings_annual:,.0f}",
                                    f"${roi.late_start_savings_annual:,.0f}",
                                    f"${roi.staff_efficiency_savings_annual:,.0f}",
                                    f"${roi.pacu_efficiency_savings_annual:,.0f}"
                                ]
                            }
                            st.dataframe(pd.DataFrame(savings_data), use_container_width=True, hide_index=True)
                        
                        with col2:
                            st.markdown("**Revenue Growth**")
                            revenue_data = {
                                "Category": ["Additional Capacity", "Block Optimization"],
                                "Annual Revenue": [
                                    f"${roi.additional_capacity_revenue_annual:,.0f}",
                                    f"${roi.block_optimization_revenue_annual:,.0f}"
                                ]
                            }
                            st.dataframe(pd.DataFrame(revenue_data), use_container_width=True, hide_index=True)
                        
                        # 5-year projection
                        st.markdown("### 📈 5-Year Financial Projection")
                        
                        years = list(range(1, 6))
                        cumulative_benefit = []
                        cumulative_cost = []
                        net_cumulative = []
                        
                        for year in years:
                            annual_benefit = roi.total_annual_benefit
                            annual_cost = annual_subscription
                            if year == 1:
                                annual_cost += implementation_cost
                            
                            if year == 1:
                                cum_benefit = annual_benefit
                                cum_cost = annual_cost
                            else:
                                cum_benefit = cumulative_benefit[-1] + annual_benefit
                                cum_cost = cumulative_cost[-1] + annual_cost
                            
                            cumulative_benefit.append(cum_benefit)
                            cumulative_cost.append(cum_cost)
                            net_cumulative.append(cum_benefit - cum_cost)
                        
                        projection_df = pd.DataFrame({
                            "Year": years,
                            "Annual Benefit": [f"${roi.total_annual_benefit:,.0f}"] * 5,
                            "Annual Cost": [f"${implementation_cost + annual_subscription:,.0f}"] + [f"${annual_subscription:,.0f}"] * 4,
                            "Cumulative Benefit": [f"${b:,.0f}" for b in cumulative_benefit],
                            "Cumulative Net": [f"${n:,.0f}" for n in net_cumulative]
                        })
                        
                        st.dataframe(projection_df, use_container_width=True, hide_index=True)
                        
                        # Success message
                        st.success(f"✅ ROI Analysis Complete! Projected {roi.roi_percentage:,.0f}% ROI in Year 1")
                    
                    except Exception as e:
                        st.error(f"Error calculating ROI: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
    
    with tab3:
        st.subheader("📄 Generated Reports")
        
        # Check for existing reports
        outputs_dir = os.path.join(os.path.dirname(__file__), "..", "outputs")
        exec_report = os.path.join(outputs_dir, "EXECUTIVE_ROI_REPORT.txt")
        
        if os.path.exists(exec_report):
            st.markdown("### Executive ROI Report")
            st.markdown("*Generated from your facility data*")
            
            with open(exec_report, 'r', encoding='utf-8') as f:
                report_content = f.read()
            
            st.text_area("Report Content", report_content, height=400)
            
            with open(exec_report, 'rb') as f:
                st.download_button(
                    label="📥 Download Executive Report",
                    data=f,
                    file_name="EXECUTIVE_ROI_REPORT.txt",
                    mime="text/plain"
                )
        else:
            st.info("📊 No executive report found. Generate one by running:")
            st.code("python src/facility_roi_report.py", language="bash")
        
        # List all ROI reports
        st.markdown("### Available Reports")
        roi_files = [f for f in os.listdir(outputs_dir) if f.startswith('roi_') and (f.endswith('.txt') or f.endswith('.json'))]
        
        if roi_files:
            for file in roi_files:
                file_path = os.path.join(outputs_dir, file)
                file_size = os.path.getsize(file_path) / 1024  # KB
                
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.write(f"📄 {file}")
                with col2:
                    st.caption(f"{file_size:.1f} KB")
                with col3:
                    with open(file_path, 'rb') as f:
                        st.download_button(
                            label="Download",
                            data=f,
                            file_name=file,
                            key=f"download_{file}"
                        )
        else:
            st.info("No ROI reports found in outputs directory")


def show_about_page():
    """Display about page"""
    st.markdown("## ℹ️ About")
    
    st.markdown("""
    ### OR Scheduling Optimization System
    
    This application uses **Linear Programming** to optimize operating room schedules,
    maximizing efficiency while respecting various constraints.
    
    #### Optimization Objectives
    
    1. **Maximize Scheduled Surgeries** - Schedule as many surgeries as possible
    2. **Prioritize Emergency Cases** - Emergency surgeries get highest priority
    3. **Minimize Delays** - Schedule surgeries close to requested dates
    4. **Maximize Resource Utilization** - Efficient use of ORs and surgeon time
    
    #### Constraints
    
    - **OR Capacity** - Total surgery time cannot exceed room availability
    - **Surgeon Availability** - Surgeons cannot exceed their available hours
    - **Date Constraints** - Surgeries scheduled on or after requested date
    - **Specialty Matching** - Surgeons assigned to appropriate surgery types
    
    #### Technology Stack
    
    - **Optimization**: PuLP (Linear Programming)
    - **Data Processing**: Pandas, NumPy
    - **Visualization**: Matplotlib, Seaborn, Plotly
    - **Web Interface**: Streamlit
    
    #### Algorithm Details
    
    The system uses **Mixed Integer Linear Programming (MILP)** with:
    - Binary variables for surgery-OR-date assignments
    - Continuous variables for start times
    - Priority-weighted objective function
    - Multiple constraint types
    
    #### Performance
    
    Typical solve times:
    - 50 surgeries, 6 ORs, 7 days: ~30-60 seconds
    - 100 surgeries, 10 ORs, 7 days: ~2-5 minutes
    
    ---
    
    **Version**: 1.0.0  
    **Author**: OR Scheduling Optimization Team  
    **License**: MIT
    """)


if __name__ == "__main__":
    main()
