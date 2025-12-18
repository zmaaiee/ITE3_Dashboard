# dashboard.py 
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Air Quality vs Respiratory Cases Dashboard",
    layout="wide"
)

# Title
st.title("Air Quality vs Respiratory Cases Dashboard")
st.markdown("**Correlating AQI levels with hospital admissions for asthma/COPD**")
st.markdown("---")

# Load Data
@st.cache_data
def load_data():
    df = pd.read_csv('dashboard_clean_data.csv')
    df['year'] = df['year'].astype(int)
    return df

df = load_data()

# Filters
st.subheader("Filter Data")
filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(4)

with filter_col1:
    diseases = st.multiselect(
        "Select Disease(s)",
        options=sorted(df['disease'].unique()),
        default=sorted(df['disease'].unique())
    )

with filter_col2:
    year_min = int(df['year'].min())
    year_max = int(df['year'].max())
    selected_years = st.slider(
        "Select Year Range",
        min_value=year_min,
        max_value=year_max,
        value=(year_min, year_max)
    )

with filter_col3:
    all_countries = sorted(df['country'].unique())
    selected_countries = st.multiselect(
        "Select Countries",
        options=all_countries,
        default=all_countries[:3] if len(all_countries) > 3 else all_countries
    )

with filter_col4:
    if selected_countries:
        available_cities = sorted(df[df['country'].isin(selected_countries)]['city'].unique())
        selected_cities = st.multiselect(
            "Select Cities (Optional)",
            options=available_cities,
            default=[]
        )
    else:
        selected_cities = []

# Apply Filters
filtered_df = df.copy()

if diseases:
    filtered_df = filtered_df[filtered_df['disease'].isin(diseases)]

filtered_df = filtered_df[
    (filtered_df['year'] >= selected_years[0]) & 
    (filtered_df['year'] <= selected_years[1])
]

if selected_countries:
    filtered_df = filtered_df[filtered_df['country'].isin(selected_countries)]

if selected_cities:
    filtered_df = filtered_df[filtered_df['city'].isin(selected_cities)]

# Metrics
if not filtered_df.empty:
    st.markdown("---")
    st.subheader("Dataset Overview")
    
    metric_col1, metric_col2, metric_col3, metric_col4, metric_col5 = st.columns(5)
    
    with metric_col1:
        st.metric("Total Records", f"{len(filtered_df):,}")
    
    with metric_col2:
        st.metric("Countries", filtered_df['country'].nunique())
    
    with metric_col3:
        st.metric("Cities", filtered_df['city'].nunique())
    
    with metric_col4:
        avg_pm25 = filtered_df['pm25'].mean()
        st.metric("Avg PM2.5", f"{avg_pm25:.1f} µg/m³")
    
    with metric_col5:
        avg_prevalence = filtered_df['prevalence_per_100k'].mean()
        st.metric("Avg Prevalence", f"{avg_prevalence:.0f}")
    
    st.markdown("---")
    
    # Correlation Plots
    st.subheader("Correlation Analysis")
    
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.markdown("**PM2.5 vs Disease Prevalence**")
        fig_scatter = px.scatter(
            filtered_df.sample(min(1000, len(filtered_df))),  
            x='pm25',
            y='prevalence_per_100k',
            color='disease',
            hover_data=['country', 'city', 'year'],
            trendline='ols',
            labels={
                'pm25': 'PM2.5 Concentration (µg/m³)',
                'prevalence_per_100k': 'Prevalence Rate (per 100,000)',
                'disease': 'Disease Type'
            },
            height=400
        )
        st.plotly_chart(fig_scatter, use_container_width=True)
    
    with col_right:
        st.markdown("**Top 10 Most Polluted Cities**")
        city_pollution = filtered_df.groupby(['city', 'country']).agg({
            'pm25': 'mean',
            'pm10': 'mean'
        }).reset_index()
        city_pollution['total_pollution'] = city_pollution['pm25'] + city_pollution['pm10']
        
        top_cities = city_pollution.nlargest(10, 'total_pollution')
        
        fig_bar = px.bar(
            top_cities,
            x='city',
            y=['pm25', 'pm10'],
            title="",
            labels={'value': 'Concentration (µg/m³)', 'variable': 'Pollutant', 'city': 'City'},
            barmode='group',
            height=400
        )
        fig_bar.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig_bar, use_container_width=True)
    
    st.markdown("---")
    
    # Trend Analysis
    st.subheader("Trends Over Time")
    
    trend_tab1, trend_tab2 = st.tabs(["Pollution Trends", "Disease Trends"])
    
    with trend_tab1:
        yearly_pollution = filtered_df.groupby(['year', 'disease']).agg({
            'pm25': 'mean'
        }).reset_index()
        
        fig_pollution = px.line(
            yearly_pollution,
            x='year',
            y='pm25',
            color='disease',
            markers=True,
            labels={'pm25': 'PM2.5 (µg/m³)', 'year': 'Year', 'disease': 'Disease'},
            height=400
        )
        st.plotly_chart(fig_pollution, use_container_width=True)
    
    with trend_tab2:
        yearly_disease = filtered_df.groupby(['year', 'disease'])['prevalence_per_100k'].mean().reset_index()
        
        fig_disease = px.line(
            yearly_disease,
            x='year',
            y='prevalence_per_100k',
            color='disease',
            markers=True,
            labels={'prevalence_per_100k': 'Prevalence Rate (per 100,000)', 'year': 'Year', 'disease': 'Disease'},
            height=400
        )
        st.plotly_chart(fig_disease, use_container_width=True)
    
    st.markdown("---")

    # Data Explorer
    with st.expander("📋 Data Explorer | View Raw Data & Export", expanded=False):
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Showing", f"{len(filtered_df):,} rows")
        with col2:
            st.metric("Countries", filtered_df['country'].nunique())
        with col3:
            st.metric("Cities", filtered_df['city'].nunique())
        
        st.markdown("---")
        
        search = st.text_input("🔍 Search in data:", 
                            placeholder="Type to search in country, city, or disease...",
                            help="Search across all columns")
        
        display_df = filtered_df.copy()
        if search:
            mask = display_df.apply(lambda row: row.astype(str).str.contains(search, case=False).any(), axis=1)
            display_df = display_df[mask]
            st.success(f"Found {len(display_df)} matching records")

        st.dataframe(
            display_df[['country', 'city', 'year', 'disease', 'pm25', 'prevalence_per_100k']]
            .sort_values(['country', 'year'])
            .head(100),
            use_container_width=True,
            height=300
        )
        
        st.markdown("### Export Options")
        csv_data = filtered_df.to_csv(index=False)
        
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📥 Download Full Dataset",
                data=csv_data,
                file_name="air_quality_full_dataset.csv",
                mime="text/csv",
                use_container_width=True
            )
        with col2:
            st.download_button(
                label="📊 Download Current View",
                data=display_df.to_csv(index=False),
                file_name="air_quality_filtered_view.csv",
                mime="text/csv",
                use_container_width=True
            )

else:
    st.warning("⚠️ No data matches your filters. Please adjust filter settings.")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 20px;'>
    <p style='margin: 0; font-weight: bold;'>Health Informatics Final Project</p>
    <p style='margin: 5px 0 0 0; font-size: 14px;'>Air Quality vs Respiratory Cases Dashboard: Correlating AQI levels with hospital admissions for asthma/COPD</p>
    <p style='margin: 10px 0 0 0; font-size: 12px;'>
        <strong>Data Sources:</strong> 
        <a href="https://www.who.int/data/gho/data/themes/air-pollution" target="_blank">WHO Ambient Air Quality Database</a> • 
        <a href="https://vizhub.healthdata.org/gbd-compare/" target="_blank">IHME GBD Compare</a>
    </p>
</div>
""", unsafe_allow_html=True)