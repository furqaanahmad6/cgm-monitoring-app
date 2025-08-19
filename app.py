"""
Enhanced CGM Data Analyzer with Advanced Pattern Detection
"""

import streamlit as st
import pandas as pd
import json
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

from services.cgm_processor import (
    compute_daily_summary, 
    analyze_glucose_trends
)

# Try to import AI interpreter
try:
    from services.ai_interpreter import (
        interpret_summary, 
        interpret_multiple_summaries, 
        get_ai_availability_status
    )
    AI_INTERPRETER_AVAILABLE = True
except ImportError as e:
    AI_INTERPRETER_AVAILABLE = False
    st.warning(f"⚠️ AI interpreter not available: {e}")

# Page configuration
st.set_page_config(
    page_title="Enhanced CGM Analyzer",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Enhanced CGM Data Analyzer")
st.markdown("Advanced glucose pattern detection with dawn phenomenon and post-meal spike analysis")

# Sidebar for file upload
st.sidebar.header("📁 Data Input")

uploaded_file = st.sidebar.file_uploader(
    "Upload your glucose data (JSON)",
    type=['json'],
    help="Upload a JSON file containing glucose readings"
)

# Main analysis
if uploaded_file is not None:
    try:
        # Read and parse JSON file
        json_data = json.load(uploaded_file)
        
        # Extract glucose readings
        if 'graphData' in json_data:
            readings = json_data['graphData']
            
            # Create DataFrame
            df = pd.DataFrame(readings)
            
            # Check for required columns and create display DataFrame
            if 'Timestamp' in df.columns and 'ValueInMgPerDl' in df.columns:
                df_display = df[['Timestamp', 'ValueInMgPerDl']].copy()
                df_display = df_display.rename(columns={
                    'Timestamp': 'timestamp'
                })
                
                # Convert timestamp
                df_display['timestamp'] = pd.to_datetime(df_display['timestamp'])
                
                # Display success message
                st.success(f"✅ Successfully loaded {len(df_display)} glucose readings")
                
                # Data overview
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Total Readings", len(df_display))
                
                with col2:
                    date_range = (df_display['timestamp'].max() - df_display['timestamp'].min()).days + 1
                    st.metric("Days Covered", date_range)
                
                with col3:
                    avg_glucose = df_display['ValueInMgPerDl'].mean()
                    st.metric("Average Glucose", f"{avg_glucose:.1f} mg/dL")
                
                with col4:
                    readings_per_day = len(df_display) / date_range
                    st.metric("Readings/Day", f"{readings_per_day:.0f}")
                
                # Generate daily summaries and trends
                st.header("📈 Analysis Results")
                
                # Compute daily summaries with enhanced pattern detection
                daily_summaries = compute_daily_summary(df_display)
                
                if daily_summaries:
                    # Overall trends analysis
                    trends = analyze_glucose_trends(df_display)
                    
                    # Display trend summary
                    st.subheader("🎯 Overall Trends")
                    
                    trend_col1, trend_col2, trend_col3 = st.columns(3)
                    
                    with trend_col1:
                        st.metric(
                            "Average Time in Range", 
                            f"{trends['average_time_in_range']}%",
                            help="Percentage of readings between 70-180 mg/dL"
                        )
                        st.metric(
                            "Glucose Variability", 
                            trends['glucose_variability'],
                            help="Based on coefficient of variation"
                        )
                    
                    with trend_col2:
                        st.metric(
                            "Dawn Phenomenon Frequency", 
                            f"{trends['dawn_phenomenon_frequency']}%",
                            help="Percentage of days with dawn phenomenon (≥20 mg/dL increase 2-8 AM)"
                        )
                        st.metric(
                            "Average CV", 
                            f"{trends['average_cv']}%",
                            help="Coefficient of variation indicates glucose stability"
                        )
                    
                    with trend_col3:
                        st.metric(
                            "Post-Meal Spike Frequency", 
                            f"{trends['postprandial_spike_frequency']}%",
                            help="Percentage of days with post-meal spikes (≥30 mg/dL increase)"
                        )
                        st.metric(
                            "Average Mean Glucose", 
                            f"{trends['average_mean_glucose']} mg/dL"
                        )
                    
                    # Detailed daily analysis
                    st.subheader("📅 Daily Pattern Analysis")
                    
                    # Create detailed results table
                    daily_df = pd.DataFrame(daily_summaries)
                    
                    # Display daily summaries table
                    st.info(f"Analysis covers {len(daily_summaries)} days of data")
                    
                    # Metrics table
                    st.write("**Daily Glucose Metrics:**")
                    st.dataframe(
                        daily_df[['date', 'time_in_range', 'hypo_events', 'hyper_events', 'cv', 'mean_glucose']],
                        use_container_width=True
                    )
                    
                    # Pattern detection results with detailed information
                    st.write("**Pattern Detection Results:**")
                    
                    # Create display DataFrame
                    pattern_display = []
                    for summary in daily_summaries:
                        dawn_info = summary.get('dawn_phenomenon', {})
                        if isinstance(dawn_info, dict):
                            dawn_detected = dawn_info.get('detected', False)
                            if dawn_detected:
                                dawn_text = f"✅ Detected ({dawn_info.get('increase', 0):.1f} mg/dL)"
                            else:
                                dawn_text = "❌ None"
                        else:
                            # Handle old boolean format
                            dawn_text = "✅ Detected" if dawn_info else "❌ None"
                        # Handle postprandial spikes (can be dict or boolean)
                        spike_info = summary.get('postprandial_spikes', False)
                        if isinstance(spike_info, dict):
                            spike_detected = spike_info.get('detected', False)
                            if spike_detected:
                                spike_count = spike_info.get('total_spikes', 0)
                                spike_text = f"🔴 Detected ({spike_count} meal(s))"
                            else:
                                spike_text = "🟢 None"
                        else:
                            # Handle old boolean format
                            spike_text = "🔴 Detected" if spike_info else "🟢 None"
                        
                        pattern_display.append({
                            'date': summary['date'],
                            'dawn_phenomenon': dawn_text,
                            'postprandial_spikes': spike_text
                        })
                    
                    pattern_df = pd.DataFrame(pattern_display)
                    
                    st.dataframe(
                        pattern_df.rename(columns={
                            "date": "Date",
                            "dawn_phenomenon": "Dawn Phenomenon (2-8 AM)",
                            "postprandial_spikes": "Post-Meal Spikes (1-2hrs post-meal)"
                        }),
                        use_container_width=True
                    )
                    
                    # Detailed Dawn Phenomenon Analysis
                    dawn_detected_days = []
                    for summary in daily_summaries:
                        dawn_info = summary.get('dawn_phenomenon', {})
                        if isinstance(dawn_info, dict) and dawn_info.get('detected', False):
                            dawn_detected_days.append({
                                'date': summary['date'],
                                'dawn_info': dawn_info
                            })
                    
                    if dawn_detected_days:
                        st.subheader("🌅 Dawn Phenomenon Detailed Analysis")
                        st.info(f"Found dawn phenomenon on {len(dawn_detected_days)} day(s). Click to expand details:")
                        
                        for day_info in dawn_detected_days:
                            dawn_data = day_info['dawn_info']
                            with st.expander(f"📅 {day_info['date']} - Dawn Phenomenon Details"):
                                col1, col2, col3 = st.columns(3)
                                
                                with col1:
                                    st.metric("Glucose Increase", f"{dawn_data.get('increase', 0):.1f} mg/dL")
                                    st.write(f"**Minimum:** {dawn_data.get('min_glucose', 0):.0f} mg/dL at {dawn_data.get('min_time', 'N/A')}")
                                
                                with col2:
                                    st.write(f"**Maximum:** {dawn_data.get('max_glucose', 0):.0f} mg/dL at {dawn_data.get('max_time', 'N/A')}")
                                    st.write(f"**Time Period:** 2:00 AM - 8:00 AM")
                                
                                with col3:
                                    if dawn_data.get('increase', 0) >= 30:
                                        st.warning("⚠️ Significant rise (≥30 mg/dL)")
                                    elif dawn_data.get('increase', 0) >= 20:
                                        st.info("ℹ️ Moderate rise (20-29 mg/dL)")
                                
                                # Show detailed glucose readings
                                st.write("**Detailed Glucose Readings (2:00 AM - 8:00 AM):**")
                                dawn_readings = dawn_data.get('dawn_period_data', [])
                                if dawn_readings:
                                    reading_cols = st.columns(min(len(dawn_readings), 6))
                                    for i, reading in enumerate(dawn_readings[:6]):  # Show first 6 readings
                                        with reading_cols[i]:
                                            st.write(f"**{reading['time']}**")
                                            st.write(f"{reading['glucose']} mg/dL")
                                    
                                    if len(dawn_readings) > 6:
                                        with st.expander(f"Show all {len(dawn_readings)} readings"):
                                            for reading in dawn_readings:
                                                st.write(f"{reading['time']}: {reading['glucose']} mg/dL")
                    
                    # Detailed Post-Meal Spike Analysis
                    spike_detected_days = []
                    for summary in daily_summaries:
                        spike_info = summary.get('postprandial_spikes', {})
                        if isinstance(spike_info, dict) and spike_info.get('detected', False):
                            spike_detected_days.append({
                                'date': summary['date'],
                                'spike_info': spike_info
                            })
                    
                    if spike_detected_days:
                        st.subheader("🍽️ Post-Meal Spike Detailed Analysis")
                        st.info(f"Found post-meal spikes on {len(spike_detected_days)} day(s). Click to expand details:")
                        
                        for day_info in spike_detected_days:
                            spike_data = day_info['spike_info']
                            total_spikes = spike_data.get('total_spikes', 0)
                            detected_meals = spike_data.get('detected_meals', [])
                            
                            with st.expander(f"📅 {day_info['date']} - Post-Meal Spike Details ({total_spikes} spike(s))"):
                                st.write(f"**Affected Meals:** {', '.join(detected_meals)}")
                                
                                # Show details for each meal with spikes
                                spike_details = spike_data.get('details', [])
                                for detail in spike_details:
                                    st.write(f"### 🍴 {detail['meal_period']} Spike")
                                    
                                    col1, col2, col3 = st.columns(3)
                                    
                                    with col1:
                                        st.metric("Glucose Increase", f"{detail.get('increase', 0):.1f} mg/dL")
                                        st.write(f"**Baseline:** {detail.get('baseline_glucose', 0):.0f} mg/dL at {detail.get('baseline_time', 'N/A')}")
                                    
                                    with col2:
                                        st.write(f"**Peak:** {detail.get('peak_glucose', 0):.0f} mg/dL at {detail.get('peak_time', 'N/A')}")
                                        
                                        # Determine meal time window
                                        meal_period = detail['meal_period']
                                        if meal_period == "Breakfast":
                                            time_window = "7:00 AM - 9:00 AM"
                                        elif meal_period == "Lunch":
                                            time_window = "12:00 PM - 2:00 PM"
                                        elif meal_period == "Dinner":
                                            time_window = "6:00 PM - 8:00 PM"
                                        else:
                                            time_window = "Unknown"
                                        
                                        st.write(f"**Meal Period:** {time_window}")
                                    
                                    with col3:
                                        increase = detail.get('increase', 0)
                                        if increase >= 50:
                                            st.error("🔴 High spike (≥50 mg/dL)")
                                        elif increase >= 30:
                                            st.warning("🟡 Moderate spike (30-49 mg/dL)")
                                        elif increase >= 25:
                                            st.info("🟢 Mild spike (25-29 mg/dL)")
                                    
                                    # Show detailed glucose readings for this meal
                                    st.write(f"**Detailed Glucose Readings - {detail['meal_period']}:**")
                                    meal_readings = detail.get('meal_data', [])
                                    if meal_readings:
                                        # Show first 8 readings in columns
                                        reading_cols = st.columns(min(len(meal_readings), 8))
                                        for i, reading in enumerate(meal_readings[:8]):
                                            with reading_cols[i]:
                                                st.write(f"**{reading['time']}**")
                                                st.write(f"{reading['glucose']} mg/dL")
                                        
                                        if len(meal_readings) > 8:
                                            with st.expander(f"Show all {len(meal_readings)} readings for {detail['meal_period']}"):
                                                for reading in meal_readings:
                                                    st.write(f"{reading['time']}: {reading['glucose']} mg/dL")
                                    
                                    st.write("---")  # Separator between meals
                    
                    # Pattern summary
                    st.subheader("🔍 Pattern Detection Summary")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("**Dawn Phenomenon Detection:**")
                        dawn_days = len(dawn_detected_days)
                        total_days = len(daily_summaries)
                        
                        if dawn_days > 0:
                            st.write(f"• Detected on {dawn_days}/{total_days} days ({dawn_days/total_days*100:.1f}%)")
                            st.write("• **Criteria:** ≥20 mg/dL increase between 2:00-8:00 AM")
                            st.write("• **Clinical significance:** May indicate insulin resistance or insufficient basal insulin")
                            
                            # Show average increase
                            avg_increase = np.mean([day['dawn_info'].get('increase', 0) for day in dawn_detected_days])
                            st.write(f"• **Average increase:** {avg_increase:.1f} mg/dL")
                        else:
                            st.write("• No dawn phenomenon detected")
                            st.write("• **Good control:** No significant early morning glucose rises")
                    
                    with col2:
                        st.write("**Post-Meal Spike Detection:**")
                        spike_days = len(spike_detected_days)
                        
                        if spike_days > 0:
                            st.write(f"• Detected on {spike_days}/{total_days} days ({spike_days/total_days*100:.1f}%)")
                            st.write("• **Criteria:** ≥25 mg/dL increase within 1-2 hours post-meal")
                            st.write("• **Clinical significance:** May indicate inadequate mealtime insulin or dietary factors")
                            
                            # Show statistics about affected meals
                            all_affected_meals = []
                            total_meal_spikes = 0
                            all_increases = []
                            
                            for day_info in spike_detected_days:
                                spike_data = day_info['spike_info']
                                detected_meals = spike_data.get('detected_meals', [])
                                all_affected_meals.extend(detected_meals)
                                total_meal_spikes += spike_data.get('total_spikes', 0)
                                
                                # Collect increases for average
                                for detail in spike_data.get('details', []):
                                    all_increases.append(detail.get('increase', 0))
                            
                            # Most common affected meal
                            if all_affected_meals:
                                from collections import Counter
                                meal_counts = Counter(all_affected_meals)
                                most_common_meal = meal_counts.most_common(1)[0]
                                st.write(f"• **Most affected meal:** {most_common_meal[0]} ({most_common_meal[1]} times)")
                                
                            if all_increases:
                                avg_spike = np.mean(all_increases)
                                st.write(f"• **Average spike:** {avg_spike:.1f} mg/dL")
                                st.write(f"• **Total meal spikes:** {total_meal_spikes}")
                        else:
                            st.write("• No significant post-meal spikes detected")
                            st.write("• **Good control:** Well-managed post-meal glucose responses")
                    
                    # Glucose visualization
                    st.subheader("📈 Glucose Timeline")
                    
                    # Create interactive plot
                    fig = go.Figure()
                    
                    # Add glucose trace
                    fig.add_trace(go.Scatter(
                        x=df_display['timestamp'],
                        y=df_display['ValueInMgPerDl'],
                        mode='lines',
                        name='Glucose',
                        line=dict(color='blue', width=1)
                    ))
                    
                    # Add target range
                    fig.add_hline(y=70, line_dash="dash", line_color="orange", annotation_text="Target Range Lower (70)")
                    fig.add_hline(y=180, line_dash="dash", line_color="orange", annotation_text="Target Range Upper (180)")
                    
                    # Highlight critical areas
                    fig.add_hline(y=54, line_dash="dash", line_color="red", annotation_text="Severe Hypoglycemia (54)")
                    fig.add_hline(y=250, line_dash="dash", line_color="red", annotation_text="Severe Hyperglycemia (250)")
                    
                    fig.update_layout(
                        title="Continuous Glucose Monitoring Timeline",
                        xaxis_title="Time",
                        yaxis_title="Glucose (mg/dL)",
                        height=400
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Daily pattern visualization
                    st.subheader("🕐 Daily Glucose Patterns")
                    
                    # Create hour-based analysis
                    df_display['hour'] = df_display['timestamp'].dt.hour
                    hourly_avg = df_display.groupby('hour')['ValueInMgPerDl'].agg(['mean', 'std']).reset_index()
                    
                    fig_hourly = go.Figure()
                    
                    # Add average line
                    fig_hourly.add_trace(go.Scatter(
                        x=hourly_avg['hour'],
                        y=hourly_avg['mean'],
                        mode='lines+markers',
                        name='Average Glucose',
                        line=dict(color='blue', width=2)
                    ))
                    
                    # Add standard deviation band
                    fig_hourly.add_trace(go.Scatter(
                        x=hourly_avg['hour'],
                        y=hourly_avg['mean'] + hourly_avg['std'],
                        mode='lines',
                        name='Upper Std Dev',
                        line=dict(width=0),
                        showlegend=False
                    ))
                    
                    fig_hourly.add_trace(go.Scatter(
                        x=hourly_avg['hour'],
                        y=hourly_avg['mean'] - hourly_avg['std'],
                        mode='lines',
                        name='Standard Deviation',
                        fill='tonexty',
                        line=dict(width=0),
                        fillcolor='rgba(0,100,80,0.2)'
                    ))
                    
                    # Highlight dawn period
                    fig_hourly.add_vrect(
                        x0=2, x1=8,
                        fillcolor="yellow", opacity=0.2,
                        annotation_text="Dawn Period (2-8 AM)", annotation_position="top left"
                    )
                    
                    # Highlight meal periods
                    meal_periods = [(7, 9, "Breakfast"), (12, 14, "Lunch"), (18, 20, "Dinner")]
                    colors = ['lightgreen', 'lightblue', 'lightcoral']
                    
                    for i, (start, end, meal) in enumerate(meal_periods):
                        fig_hourly.add_vrect(
                            x0=start, x1=end,
                            fillcolor=colors[i], opacity=0.2,
                            annotation_text=f"{meal} Period", annotation_position="top left"
                        )
                    
                    fig_hourly.update_layout(
                        title="Average Glucose by Hour of Day",
                        xaxis_title="Hour of Day",
                        yaxis_title="Glucose (mg/dL)",
                        height=400
                    )
                    
                    st.plotly_chart(fig_hourly, use_container_width=True)
                    
                    # AI Interpretation Section
                    if AI_INTERPRETER_AVAILABLE and daily_summaries:
                        st.header("🤖 AI Clinical Interpretation")
                        
                        # AI service status
                        ai_status = get_ai_availability_status()
                        if ai_status["available"]:
                            st.info(f"🔗 {ai_status['service']} • Model: {ai_status['model']} • Limit: {ai_status['daily_limit']}")
                        
                        # Calculate total hours for billing validation
                        total_hours = len(df_display['timestamp'].dt.floor('H').unique())
                        
                        # Single day interpretation
                        st.subheader("📝 Daily Interpretation")
                        
                        # Let user select a day for detailed analysis
                        dates = [summary['date'] for summary in daily_summaries]
                        selected_date = st.selectbox(
                            "Select a day for AI analysis:",
                            dates,
                            help="Choose a specific day to get detailed AI interpretation"
                        )
                        
                        # Initialize session state for interpretations
                        if 'daily_interpretation' not in st.session_state:
                            st.session_state.daily_interpretation = ""
                        if 'trend_interpretation' not in st.session_state:
                            st.session_state.trend_interpretation = ""
                        if 'billing_data' not in st.session_state:
                            st.session_state.billing_data = None
                        
                        col1, col2 = st.columns([1, 1])
                        
                        with col1:
                            if st.button("🔍 Generate Daily AI Analysis", type="primary"):
                                selected_summary = next(s for s in daily_summaries if s['date'] == selected_date)
                                
                                with st.spinner("Analyzing glucose patterns with AI..."):
                                    interpretation = interpret_summary(selected_summary)
                                    st.session_state.daily_interpretation = interpretation
                        
                        with col2:
                            if len(daily_summaries) >= 3:
                                if st.button("📈 Generate Trend Analysis", type="secondary"):
                                    with st.spinner("Analyzing multi-day glucose trends..."):
                                        trend_interpretation = interpret_multiple_summaries(daily_summaries)
                                        st.session_state.trend_interpretation = trend_interpretation
                            else:
                                st.info("Need at least 3 days of data for trend analysis")
                        
                        # Initialize edit mode session states
                        if 'daily_edit_mode' not in st.session_state:
                            st.session_state.daily_edit_mode = False
                        if 'trend_edit_mode' not in st.session_state:
                            st.session_state.trend_edit_mode = False
                        if 'daily_temp_interpretation' not in st.session_state:
                            st.session_state.daily_temp_interpretation = ""
                        if 'trend_temp_interpretation' not in st.session_state:
                            st.session_state.trend_temp_interpretation = ""
                        
                        # Display AI interpretations with improved workflow
                        if st.session_state.daily_interpretation:
                            st.markdown("### 🎯 Daily Clinical Insights")
                            
                            if not st.session_state.daily_edit_mode:
                                # Read-only display
                                st.markdown("**Generated Interpretation:**")
                                with st.container():
                                    content = st.session_state.daily_interpretation
                                    text = f"```\n{content}\n```"
                                    st.markdown(text)
                                
                                # Edit button
                                if st.button(
                                    "✏️ Edit Interpretation",
                                    key="edit_daily"
                                ):
                                    st.session_state.daily_edit_mode = True
                                    val = st.session_state.daily_interpretation
                                    st.session_state.daily_temp_interpretation = val
                                    st.rerun()
                            else:
                                # Edit mode
                                st.markdown("**Edit Interpretation:**")
                                temp_val = st.session_state.daily_temp_interpretation
                                temp_interpretation = st.text_area(
                                    "Daily Interpretation:",
                                    value=temp_val,
                                    height=200,
                                    help="Review and edit the AI interpretation",
                                    key="daily_edit_area"
                                )
                                st.session_state.daily_temp_interpretation = (
                                    temp_interpretation
                                )
                                
                                col1, col2 = st.columns([1, 1])
                                with col1:
                                    if st.button(
                                        "💾 Save Interpretation",
                                        key="save_daily",
                                        type="primary"
                                    ):
                                        temp = st.session_state.daily_temp_interpretation
                                        st.session_state.daily_interpretation = temp
                                        st.session_state.daily_edit_mode = False
                                        msg = (
                                            "✅ Interpretation updated and ready "
                                            "for billing."
                                        )
                                        st.success(msg)
                                        st.rerun()
                                
                                with col2:
                                    if st.button(
                                        "❌ Cancel",
                                        key="cancel_daily"
                                    ):
                                        st.session_state.daily_edit_mode = False
                                        st.rerun()
                        
                        if st.session_state.trend_interpretation:
                            st.markdown("### 📋 Trend Analysis")
                            
                            if not st.session_state.trend_edit_mode:
                                # Read-only display
                                st.markdown("**Generated Trend Analysis:**")
                                with st.container():
                                    content = st.session_state.trend_interpretation
                                    text = f"```\n{content}\n```"
                                    st.markdown(text)
                                
                                # Edit button
                                if st.button(
                                    "✏️ Edit Trend Analysis",
                                    key="edit_trend"
                                ):
                                    st.session_state.trend_edit_mode = True
                                    val = st.session_state.trend_interpretation
                                    st.session_state.trend_temp_interpretation = val
                                    st.rerun()
                            else:
                                # Edit mode
                                st.markdown("**Edit Trend Analysis:**")
                                temp_val = st.session_state.trend_temp_interpretation
                                temp_trend = st.text_area(
                                    "Multi-Day Trend Interpretation:",
                                    value=temp_val,
                                    height=250,
                                    help="Review and edit the trend analysis",
                                    key="trend_edit_area"
                                )
                                st.session_state.trend_temp_interpretation = (
                                    temp_trend
                                )
                                
                                col1, col2 = st.columns([1, 1])
                                with col1:
                                    if st.button(
                                        "💾 Save Trend Analysis",
                                        key="save_trend",
                                        type="primary"
                                    ):
                                        temp = st.session_state.trend_temp_interpretation
                                        st.session_state.trend_interpretation = temp
                                        st.session_state.trend_edit_mode = False
                                        msg = (
                                            "✅ Interpretation updated and ready "
                                            "for billing."
                                        )
                                        st.success(msg)
                                        st.rerun()
                                
                                with col2:
                                    if st.button(
                                        "❌ Cancel",
                                        key="cancel_trend"
                                    ):
                                        st.session_state.trend_edit_mode = False
                                        st.rerun()
                        
                        # Billing and Documentation Section
                        if st.session_state.daily_interpretation or st.session_state.trend_interpretation:
                            st.header("📋 Clinical Documentation & Billing")
                            
                            # Show data hours for billing validation
                            st.info(f"📊 Total CGM data: **{total_hours} hours** from {len(df_display)} readings")
                            
                            # Combine interpretations for billing
                            combined_interpretation = ""
                            if st.session_state.daily_interpretation:
                                combined_interpretation += f"**Daily Analysis for {selected_date}:**\n{st.session_state.daily_interpretation}\n\n"
                            if st.session_state.trend_interpretation:
                                combined_interpretation += f"**Multi-Day Trend Analysis:**\n{st.session_state.trend_interpretation}"
                            
                            # Final editable interpretation for billing
                            st.subheader("� Final Clinical Interpretation for Documentation")
                            final_interpretation = st.text_area(
                                "Complete Clinical Interpretation:",
                                value=combined_interpretation,
                                height=300,
                                help="This will be included in the billing report. Review and finalize your interpretation."
                            )
                            
                            # Billing validation and Sign & Bill button
                            if total_hours >= 36:
                                st.success(f"✅ Sufficient data for CPT 95251 billing ({total_hours} hours ≥ 36 hours required)")
                                
                                if st.button("🔐 Sign & Bill (CPT 95251)", type="primary", use_container_width=True):
                                    # Capture signature time
                                    signature_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                    
                                    # Create billing data
                                    billing_data = {
                                        'signed_at': signature_time,
                                        'hours_of_data': total_hours,
                                        'interpretation_summary': final_interpretation,
                                        'justification': f"Minimum 36 hours of CGM data were available ({total_hours} hours) and interpreted by the provider, satisfying CPT 95251 billing requirements."
                                    }
                                    
                                    st.session_state.billing_data = billing_data
                                    
                                    st.success(f"✅ Interpretation signed at {signature_time}. CPT 95251 billed.")
                                    
                                    # Display billing summary
                                    st.info("**Billing Summary:**")
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("CPT Code", "95251")
                                    with col2:
                                        st.metric("Hours Analyzed", f"{total_hours}")
                                    with col3:
                                        st.metric("Signed At", signature_time.split()[1])
                            else:
                                st.warning(f"⚠️ Billing blocked: Only {total_hours} hours of CGM data available. At least 36 hours required for CPT 95251.")
                                st.button("🔐 Sign & Bill (CPT 95251)", disabled=True, help="Insufficient data hours for billing")
                            
                            # PDF Report Generation
                            if st.session_state.billing_data:
                                st.subheader("� Generate Billing Report")
                                
                                try:
                                    from services.pdf_generator import generate_billing_pdf, is_pdf_generation_available
                                    
                                    if is_pdf_generation_available():
                                        if st.button("📄 Generate PDF Billing Report", type="secondary"):
                                            with st.spinner("Generating PDF report..."):
                                                try:
                                                    pdf_bytes = generate_billing_pdf(st.session_state.billing_data)
                                                    
                                                    st.download_button(
                                                        label="📄 Download Billing Report (PDF)",
                                                        data=pdf_bytes,
                                                        file_name=f"CGM_Billing_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                                                        mime="application/pdf",
                                                        use_container_width=True
                                                    )
                                                    
                                                    st.success("✅ PDF report generated successfully!")
                                                    
                                                except Exception as e:
                                                    st.error(f"❌ PDF generation failed: {str(e)}")
                                    else:
                                        st.warning("⚠️ PDF generation not available. Install reportlab package.")
                                        
                                        # Fallback: show billing data as text
                                        st.text_area(
                                            "Billing Report (Text Format):",
                                            value=f"""CPT 95251 Billing Report
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Signed: {st.session_state.billing_data['signed_at']}
Hours: {st.session_state.billing_data['hours_of_data']}

Justification:
{st.session_state.billing_data['justification']}

Clinical Interpretation:
{st.session_state.billing_data['interpretation_summary']}""",
                                            height=200
                                        )
                                        
                                except ImportError:
                                    st.warning("⚠️ PDF generation service not available.")
                    
                    elif AI_INTERPRETER_AVAILABLE and not daily_summaries:
                        st.warning("⚠️ AI interpretation available but no daily summaries generated")
                        
                    elif not AI_INTERPRETER_AVAILABLE:
                        st.info("💡 AI interpretation not available. Check API configuration.")
                    
                else:
                    st.error("❌ Could not generate daily summaries. Please check your data format.")
                    
            else:
                st.error("❌ Required columns 'Timestamp' and 'ValueInMgPerDl' not found in the data.")
        else:
            st.error("❌ No 'graphData' found in JSON file. Please check the file format.")
            
    except Exception as e:
        st.error(f"❌ Error processing file: {str(e)}")
        st.write("Please ensure your JSON file contains glucose data in the expected format.")

else:
    # Welcome message and instructions
    st.info("👆 Upload a glucose data JSON file to begin analysis")
    
    st.markdown("""
    ### 🎯 Enhanced Pattern Detection Features
    
    This application provides advanced analysis of continuous glucose monitoring (CGM) data with focus on:
    
    #### 🌅 Dawn Phenomenon Detection
    - **Definition:** Glucose increase of ≥20 mg/dL between 2:00 AM and 8:00 AM
    - **Clinical Significance:** May indicate insulin resistance or insufficient basal insulin
    - **Detection Method:** Compares minimum and maximum glucose during early morning hours
    
    #### 🍽️ Post-Meal Spike Detection  
    - **Definition:** Glucose increase of ≥30-50 mg/dL within 1-2 hours after meals
    - **Clinical Significance:** Indicates postprandial glucose control effectiveness
    - **Detection Method:** Analyzes glucose rises after typical meal periods (breakfast, lunch, dinner)
    
    #### 📊 Comprehensive Metrics
    - Time in Range (70-180 mg/dL)
    - Glucose variability (coefficient of variation)
    - Hypoglycemia and hyperglycemia event counts
    - Daily pattern analysis with visual timeline
    
    ### 📁 Expected Data Format
    Your JSON file should contain a `graphData` array with objects having:
    - `Timestamp`: Date and time of reading
    - `ValueInMgPerDl`: Glucose value in mg/dL
    """)

# Footer
st.markdown("---")
st.markdown("Built for enhanced CGM pattern detection and analysis")
