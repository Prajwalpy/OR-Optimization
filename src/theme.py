"""
Modern Theme Configuration for OR Scheduling Dashboard
Inspired by contemporary healthcare SaaS platforms
"""

# Color Palette - Modern Light Healthcare/SaaS Theme
COLORS = {
    # Primary Brand Colors
    'primary': '#4F46E5',        # Indigo - primary actions
    'primary_dark': '#4338CA',   # Darker indigo - hover states
    'primary_light': '#818CF8',  # Light indigo - accents
    
    # Secondary Colors
    'secondary': '#06B6D4',      # Cyan - secondary actions
    'secondary_dark': '#0891B2', # Dark cyan
    'secondary_light': '#67E8F9',# Light cyan
    
    # Accent Colors
    'accent': '#8B5CF6',         # Purple - highlights
    'success': '#10B981',        # Green - success states
    'warning': '#F59E0B',        # Amber - warnings
    'danger': '#EF4444',         # Red - errors/critical
    'info': '#3B82F6',           # Blue - information
    
    # Neutral Colors (Light Theme)
    'background': '#F5FAFB',     # Very light cyan-tinted background
    'surface': '#FFFFFF',        # White - card/surface background
    'surface_light': '#F0F8FA',  # Light cyan-grey - hover states
    'surface_dark': '#E0EEF1',   # Medium cyan-grey - borders/dividers
    
    # Text Colors (Dark text on light background)
    'text_primary': '#1E293B',   # Dark slate - primary text
    'text_secondary': '#475569', # Medium slate - secondary text
    'text_muted': '#94A3B8',     # Light slate - muted text
    
    # Border Colors
    'border': '#E2E8F0',         # Light grey border
    'border_light': '#F1F5F9',   # Very light border
    
    # Gradients
    'gradient_primary': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
    'gradient_success': 'linear-gradient(135deg, #11998e 0%, #38ef7d 100%)',
    'gradient_info': 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
    'gradient_warm': 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)',
    'gradient_background': 'linear-gradient(135deg, #FFFFFF 0%, #F5FAFB 50%, #E8F5F7 100%)',
}

# Typography
FONTS = {
    'primary': '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
    'heading': '"Plus Jakarta Sans", "Inter", sans-serif',
    'mono': '"JetBrains Mono", "Fira Code", monospace',
}

# Custom CSS Theme
CUSTOM_CSS = f"""
<style>
    /* Import Modern Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    /* Global Styles */
    :root {{
        --primary: {COLORS['primary']};
        --primary-dark: {COLORS['primary_dark']};
        --primary-light: {COLORS['primary_light']};
        --secondary: {COLORS['secondary']};
        --success: {COLORS['success']};
        --warning: {COLORS['warning']};
        --danger: {COLORS['danger']};
        --info: {COLORS['info']};
        --background: {COLORS['background']};
        --surface: {COLORS['surface']};
        --text-primary: {COLORS['text_primary']};
        --text-secondary: {COLORS['text_secondary']};
        --border: {COLORS['border']};
    }}
    
    /* Main App Styling */
    .stApp {{
        background: {COLORS['gradient_background']};
        font-family: {FONTS['primary']};
    }}
    
    /* Sidebar Styling */
    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, {COLORS['surface']} 0%, {COLORS['surface_light']} 100%);
        border-right: 1px solid {COLORS['border']};
        box-shadow: 2px 0 10px rgba(0, 0, 0, 0.05);
    }}
    
    [data-testid="stSidebar"] .stRadio > label {{
        color: {COLORS['text_primary']};
        font-weight: 600;
        font-size: 0.95rem;
        padding: 0.75rem 1rem;
        border-radius: 0.5rem;
        transition: all 0.2s ease;
    }}
    
    [data-testid="stSidebar"] .stRadio > label:hover {{
        background: {COLORS['surface_dark']};
        transform: translateX(4px);
    }}
    
    /* Headers */
    h1, h2, h3, h4, h5, h6 {{
        font-family: {FONTS['heading']};
        color: {COLORS['text_primary']};
        font-weight: 700;
        letter-spacing: -0.025em;
    }}
    
    h1 {{
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-size: 3rem;
        margin-bottom: 0.5rem;
    }}
    
    h2 {{
        color: {COLORS['text_primary']};
        font-size: 2rem;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }}
    
    h3 {{
        color: {COLORS['text_secondary']};
        font-size: 1.5rem;
        margin-top: 1.5rem;
        margin-bottom: 0.75rem;
    }}
    
    /* Cards & Containers */
    .element-container {{
        background: transparent;
    }}
    
    [data-testid="stVerticalBlock"] > div {{
        background: transparent;
    }}
    
    /* Metric Cards */
    [data-testid="stMetricValue"] {{
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }}
    
    [data-testid="stMetricLabel"] {{
        color: {COLORS['text_secondary']};
        font-size: 0.875rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    
    [data-testid="stMetricDelta"] {{
        font-size: 0.875rem;
        font-weight: 500;
    }}
    
    /* Buttons */
    .stButton > button {{
        background: {COLORS['primary']};
        color: white;
        border: none;
        border-radius: 0.75rem;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 2px 8px rgba(79, 70, 229, 0.15);
        text-transform: none;
        letter-spacing: 0.025em;
    }}
    
    .stButton > button:hover {{
        background: {COLORS['primary_dark']};
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.25);
        transform: translateY(-2px);
    }}
    
    .stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }}
    
    .stButton > button[kind="secondary"] {{
        background: {COLORS['surface']};
        color: {COLORS['primary']};
        border: 2px solid {COLORS['primary']};
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
    }}
    
    .stButton > button[kind="secondary"]:hover {{
        background: {COLORS['surface_light']};
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    }}
    
    /* Input Fields */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div > select,
    .stMultiSelect > div > div {{
        background: {COLORS['surface']};
        border: 1px solid {COLORS['border']};
        border-radius: 0.5rem;
        color: {COLORS['text_primary']};
        padding: 0.75rem 1rem;
        font-size: 0.95rem;
        transition: all 0.2s ease;
    }}
    
    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus,
    .stSelectbox > div > div > select:focus {{
        border-color: {COLORS['primary']};
        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.08);
        outline: none;
        background: {COLORS['surface']};
    }}
    
    /* Labels */
    .stTextInput > label,
    .stNumberInput > label,
    .stSelectbox > label,
    .stMultiSelect > label,
    .stSlider > label {{
        color: {COLORS['text_secondary']};
        font-weight: 600;
        font-size: 0.875rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.5rem;
    }}
    
    /* Sliders */
    .stSlider > div > div > div {{
        background: {COLORS['surface']};
    }}
    
    .stSlider > div > div > div > div {{
        background: {COLORS['primary']};
    }}
    
    /* Dataframes */
    [data-testid="stDataFrame"] {{
        background: {COLORS['surface']};
        border: 1px solid {COLORS['border']};
        border-radius: 0.75rem;
        overflow: hidden;
    }}
    
    .stDataFrame {{
        font-family: {FONTS['mono']};
    }}
    
    /* Tables */
    table {{
        background: {COLORS['surface']};
        border-radius: 0.75rem;
        overflow: hidden;
        border: 1px solid {COLORS['border']};
    }}
    
    thead tr {{
        background: {COLORS['surface_light']};
        color: {COLORS['text_primary']};
        font-weight: 700;
        text-transform: uppercase;
        font-size: 0.75rem;
        letter-spacing: 0.05em;
    }}
    
    tbody tr {{
        border-bottom: 1px solid {COLORS['border_light']};
        transition: all 0.2s ease;
    }}
    
    tbody tr:hover {{
        background: {COLORS['surface_light']};
    }}
    
    td, th {{
        color: {COLORS['text_primary']};
        padding: 1rem;
    }}
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {{
        background: {COLORS['surface']};
        border-radius: 0.75rem;
        padding: 0.5rem;
        gap: 0.5rem;
        border: 1px solid {COLORS['border']};
    }}
    
    .stTabs [data-baseweb="tab"] {{
        background: transparent;
        color: {COLORS['text_secondary']};
        border-radius: 0.5rem;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        border: none;
        transition: all 0.2s ease;
    }}
    
    .stTabs [data-baseweb="tab"]:hover {{
        background: {COLORS['surface_dark']};
        color: {COLORS['text_primary']};
    }}
    
    .stTabs [aria-selected="true"] {{
        background: linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['primary_dark']} 100%) !important;
        color: white !important;
        box-shadow: 0 2px 8px rgba(79, 70, 229, 0.2);
    }}
    
    /* Expanders */
    .streamlit-expanderHeader {{
        background: {COLORS['surface']};
        border: 1px solid {COLORS['border']};
        border-radius: 0.75rem;
        color: {COLORS['text_primary']};
        font-weight: 600;
        padding: 1rem;
        transition: all 0.2s ease;
    }}
    
    .streamlit-expanderHeader:hover {{
        background: {COLORS['surface_light']};
        border-color: {COLORS['primary']};
    }}
    
    /* Progress Bars */
    .stProgress > div > div {{
        background: {COLORS['surface']};
        border-radius: 1rem;
        overflow: hidden;
    }}
    
    .stProgress > div > div > div {{
        background: linear-gradient(90deg, {COLORS['primary']} 0%, {COLORS['secondary']} 100%);
        border-radius: 1rem;
    }}
    
    /* Success/Warning/Error Messages */
    .stSuccess {{
        background: rgba(16, 185, 129, 0.1);
        border-left: 4px solid {COLORS['success']};
        border-radius: 0.5rem;
        padding: 1rem;
        color: {COLORS['success']};
    }}
    
    .stWarning {{
        background: rgba(245, 158, 11, 0.1);
        border-left: 4px solid {COLORS['warning']};
        border-radius: 0.5rem;
        padding: 1rem;
        color: {COLORS['warning']};
    }}
    
    .stError {{
        background: rgba(239, 68, 68, 0.1);
        border-left: 4px solid {COLORS['danger']};
        border-radius: 0.5rem;
        padding: 1rem;
        color: {COLORS['danger']};
    }}
    
    .stInfo {{
        background: rgba(59, 130, 246, 0.1);
        border-left: 4px solid {COLORS['info']};
        border-radius: 0.5rem;
        padding: 1rem;
        color: {COLORS['info']};
    }}
    
    /* Custom Card Component */
    .custom-card {{
        background: {COLORS['surface']};
        border: 1px solid {COLORS['border']};
        border-radius: 1rem;
        padding: 2rem;
        margin: 1rem 0;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        transition: all 0.3s ease;
    }}
    
    .custom-card:hover {{
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.08);
        transform: translateY(-4px);
        border-color: {COLORS['primary']};
    }}
    
    .custom-card-header {{
        font-size: 1.25rem;
        font-weight: 700;
        color: {COLORS['text_primary']};
        margin-bottom: 1rem;
        font-family: {FONTS['heading']};
    }}
    
    .custom-card-body {{
        color: {COLORS['text_secondary']};
        line-height: 1.6;
    }}
    
    /* Gradient Text */
    .gradient-text {{
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 700;
    }}
    
    /* Badge Component */
    .badge {{
        display: inline-block;
        padding: 0.375rem 0.75rem;
        border-radius: 0.5rem;
        font-size: 0.875rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    
    .badge-primary {{
        background: {COLORS['primary']};
        color: white;
    }}
    
    .badge-success {{
        background: {COLORS['success']};
        color: white;
    }}
    
    .badge-warning {{
        background: {COLORS['warning']};
        color: white;
    }}
    
    .badge-danger {{
        background: {COLORS['danger']};
        color: white;
    }}
    
    .badge-info {{
        background: {COLORS['info']};
        color: white;
    }}
    
    /* Loading Spinner */
    .stSpinner > div {{
        border-top-color: {COLORS['primary']} !important;
    }}
    
    /* Scrollbar */
    ::-webkit-scrollbar {{
        width: 12px;
        height: 12px;
    }}
    
    ::-webkit-scrollbar-track {{
        background: {COLORS['surface']};
    }}
    
    ::-webkit-scrollbar-thumb {{
        background: {COLORS['border']};
        border-radius: 6px;
    }}
    
    ::-webkit-scrollbar-thumb:hover {{
        background: {COLORS['primary']};
    }}
    
    /* Animation Classes */
    @keyframes fadeIn {{
        from {{ opacity: 0; transform: translateY(20px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}
    
    .fade-in {{
        animation: fadeIn 0.6s ease-out;
    }}
    
    @keyframes slideIn {{
        from {{ opacity: 0; transform: translateX(-20px); }}
        to {{ opacity: 1; transform: translateX(0); }}
    }}
    
    .slide-in {{
        animation: slideIn 0.4s ease-out;
    }}
    
    /* Hero Section */
    .hero {{
        text-align: center;
        padding: 4rem 2rem;
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
        border-radius: 1.5rem;
        margin: 2rem 0;
        border: 1px solid {COLORS['border']};
    }}
    
    .hero-title {{
        font-size: 3.5rem;
        font-weight: 800;
        margin-bottom: 1rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-family: {FONTS['heading']};
    }}
    
    .hero-subtitle {{
        font-size: 1.25rem;
        color: {COLORS['text_secondary']};
        max-width: 600px;
        margin: 0 auto;
        line-height: 1.6;
    }}
    
    /* Stats Grid */
    .stats-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1.5rem;
        margin: 2rem 0;
    }}
    
    .stat-card {{
        background: {COLORS['surface']};
        border: 1px solid {COLORS['border']};
        border-radius: 1rem;
        padding: 1.5rem;
        text-align: center;
        transition: all 0.3s ease;
    }}
    
    .stat-card:hover {{
        border-color: {COLORS['primary']};
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.2);
        transform: translateY(-4px);
    }}
    
    .stat-value {{
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }}
    
    .stat-label {{
        font-size: 0.875rem;
        color: {COLORS['text_secondary']};
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 0.5rem;
        font-weight: 600;
    }}
    
    /* Hide Streamlit Branding */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    header {{visibility: hidden;}}
</style>
"""

def get_custom_css():
    """Return the custom CSS for the modern theme"""
    return CUSTOM_CSS

def create_metric_card(label, value, delta=None, delta_color="normal"):
    """Create a styled metric card"""
    delta_html = ""
    if delta:
        color = COLORS['success'] if delta_color == "normal" else COLORS['danger']
        delta_html = f'<div style="color: {color}; font-size: 0.875rem; margin-top: 0.5rem;">▲ {delta}</div>'
    
    return f"""
    <div class="stat-card fade-in">
        <div class="stat-value">{value}</div>
        <div class="stat-label">{label}</div>
        {delta_html}
    </div>
    """

def create_hero_section(title, subtitle):
    """Create a hero section"""
    return f"""
    <div class="hero fade-in">
        <div class="hero-title">{title}</div>
        <div class="hero-subtitle">{subtitle}</div>
    </div>
    """

def create_card(header, body, icon=None):
    """Create a custom card component"""
    icon_html = f'<span style="font-size: 2rem; margin-bottom: 1rem; display: block;">{icon}</span>' if icon else ""
    return f"""
    <div class="custom-card slide-in">
        {icon_html}
        <div class="custom-card-header">{header}</div>
        <div class="custom-card-body">{body}</div>
    </div>
    """

def create_badge(text, variant="primary"):
    """Create a badge"""
    return f'<span class="badge badge-{variant}">{text}</span>'
