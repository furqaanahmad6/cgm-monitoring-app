"""
Enhanced CGM data processor with advanced pattern detection
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any
from datetime import datetime, time


def compute_daily_summary(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Compute daily summary statistics for CGM data with enhanced pattern detection.
    
    Args:
        df: DataFrame with columns 'timestamp' and 'ValueInMgPerDl'
        
    Returns:
        List of daily summary dictionaries containing:
        - date: calendar date
        - time_in_range: percentage of readings in 70-180 mg/dL range
        - hypo_events: count of readings < 70 mg/dL
        - hyper_events: count of readings > 180 mg/dL
        - cv: coefficient of variation (std/mean * 100)
        - mean_glucose: average glucose for the day
        - std_glucose: standard deviation of glucose
        - total_readings: total number of readings for the day
        - dawn_phenomenon: boolean flag for ≥20 mg/dL increase 2-8 AM
        - postprandial_spikes: boolean flag for ≥30-50 mg/dL increase 1-2hrs post-meal
    """
    if df.empty:
        return []
    
    # Make a copy to avoid modifying original
    df_work = df.copy()
    
    # Convert timestamp to datetime if it's not already
    if not pd.api.types.is_datetime64_any_dtype(df_work['timestamp']):
        df_work['timestamp'] = pd.to_datetime(df_work['timestamp'], errors='coerce')
    
    # Drop rows with invalid timestamps or glucose values
    df_work = df_work.dropna(subset=['timestamp', 'ValueInMgPerDl'])
    
    if df_work.empty:
        return []
    
    # Extract calendar date and time components for grouping
    df_work['date'] = df_work['timestamp'].dt.date
    df_work['hour'] = df_work['timestamp'].dt.hour
    df_work['minute'] = df_work['timestamp'].dt.minute
    
    daily_summaries = []
    
    # Group by calendar day
    for date, day_data in df_work.groupby('date'):
        glucose_values = day_data['ValueInMgPerDl'].values
        
        if len(glucose_values) == 0:
            continue
            
        # Calculate basic statistics
        mean_glucose = np.mean(glucose_values)
        std_glucose = np.std(glucose_values, ddof=1) if len(glucose_values) > 1 else 0
        
        # Calculate coefficient of variation (CV)
        cv = (std_glucose / mean_glucose * 100) if mean_glucose > 0 else 0
        
        # Time in range calculations (70-180 mg/dL)
        in_range_count = np.sum((glucose_values >= 70) & (glucose_values <= 180))
        time_in_range = (in_range_count / len(glucose_values)) * 100
        
        # Hypo and hyper event counts
        hypo_events = np.sum(glucose_values < 70)
        hyper_events = np.sum(glucose_values > 180)
        
        # Enhanced Pattern Detection
        
        # 1. Dawn Phenomenon Detection (≥20 mg/dL increase between 2-8 AM)
        dawn_phenomenon = detect_dawn_phenomenon(day_data)
        
        # 2. Post-Meal Spikes Detection (≥30-50 mg/dL increase within 1-2 hours)
        postprandial_spikes = detect_postprandial_spikes(day_data)
        
        # Create daily summary
        daily_summary = {
            'date': date.strftime('%Y-%m-%d'),
            'time_in_range': round(time_in_range, 1),
            'hypo_events': int(hypo_events),
            'hyper_events': int(hyper_events),
            'cv': round(cv, 1),
            'mean_glucose': round(mean_glucose, 1),
            'std_glucose': round(std_glucose, 1),
            'total_readings': len(glucose_values),
            'dawn_phenomenon': dawn_phenomenon,
            'postprandial_spikes': postprandial_spikes
        }
        
        daily_summaries.append(daily_summary)
    
    # Sort by date
    daily_summaries.sort(key=lambda x: x['date'])
    
    return daily_summaries


def detect_dawn_phenomenon(day_data: pd.DataFrame) -> dict:
    """
    Detect dawn phenomenon: A glucose increase of ≥20 mg/dL between 2:00 AM and 8:00 AM 
    without food intake, typically due to hormonal changes.
    
    Args:
        day_data: DataFrame with timestamp, hour, and ValueInMgPerDl columns
        
    Returns:
        Dictionary with detection result and details:
        {
            'detected': bool,
            'min_glucose': float,
            'max_glucose': float,
            'increase': float,
            'min_time': str,
            'max_time': str,
            'dawn_period_data': list
        }
    """
    # Filter data for 2:00 AM to 8:00 AM period
    dawn_period = day_data[
        (day_data['hour'] >= 2) & (day_data['hour'] < 8)
    ].copy()
    
    result = {
        'detected': False,
        'min_glucose': None,
        'max_glucose': None,
        'increase': 0,
        'min_time': None,
        'max_time': None,
        'dawn_period_data': []
    }
    
    if len(dawn_period) < 6:  # Need at least 6 readings (30 min of data)
        return result
    
    # Sort by timestamp to ensure proper ordering
    dawn_period = dawn_period.sort_values('timestamp')
    glucose_values = dawn_period['ValueInMgPerDl'].values
    
    # Find minimum and maximum glucose values during dawn period
    min_glucose = np.min(glucose_values)
    max_glucose = np.max(glucose_values)
    
    # Find the times when min and max occurred
    min_idx = np.argmin(glucose_values)
    max_idx = np.argmax(glucose_values)
    
    min_time = dawn_period.iloc[min_idx]['timestamp']
    max_time = dawn_period.iloc[max_idx]['timestamp']
    
    # Calculate total glucose increase
    glucose_increase = max_glucose - min_glucose
    
    # Create detailed data for the dawn period
    dawn_data = []
    for _, row in dawn_period.iterrows():
        dawn_data.append({
            'time': row['timestamp'].strftime('%I:%M %p'),
            'glucose': row['ValueInMgPerDl']
        })
    
    # Update result
    result.update({
        'detected': glucose_increase >= 20,
        'min_glucose': float(min_glucose),
        'max_glucose': float(max_glucose),
        'increase': float(glucose_increase),
        'min_time': min_time.strftime('%I:%M %p'),
        'max_time': max_time.strftime('%I:%M %p'),
        'dawn_period_data': dawn_data
    })
    
    return result


def detect_postprandial_spikes(day_data: pd.DataFrame) -> dict:
    """
    Detect post-meal spikes: A glucose increase of ≥25 mg/dL within 1–2 hours 
    after a meal, typically peaking around 1–1.5 hours post-meal.
    
    Args:
        day_data: DataFrame with timestamp, hour, minute, and ValueInMgPerDl columns
        
    Returns:
        Dictionary with detection results and detailed information:
        {
            'detected': bool,
            'detected_meals': list,  # List of meal periods with spikes
            'total_spikes': int,
            'details': [
                {
                    'meal_period': str,
                    'baseline_glucose': float,
                    'peak_glucose': float,
                    'increase': float,
                    'baseline_time': str,
                    'peak_time': str,
                    'meal_data': list
                }
            ]
        }
    """
    # Define typical meal times (in hours)
    meal_times = [
        (7, 9, "Breakfast"),   # Breakfast: 7-9 AM
        (12, 14, "Lunch"),     # Lunch: 12-2 PM  
        (18, 20, "Dinner")     # Dinner: 6-8 PM
    ]
    
    result = {
        'detected': False,
        'detected_meals': [],
        'total_spikes': 0,
        'details': []
    }
    
    # Sort data by timestamp
    day_data_sorted = day_data.sort_values('timestamp').copy()
    
    for meal_start, meal_end, meal_name in meal_times:
        # Check for spikes after each meal period
        spike_info = detect_spike_after_meal_period_detailed(
            day_data_sorted, meal_start, meal_end, meal_name
        )
        
        if spike_info['detected']:
            result['detected'] = True
            result['detected_meals'].append(meal_name)
            result['total_spikes'] += 1
            result['details'].append(spike_info)
    
    return result


def detect_spike_after_meal_period_detailed(day_data: pd.DataFrame, meal_start: int, meal_end: int, meal_name: str) -> dict:
    """
    Detect glucose spikes during or after a meal period with detailed information.
    
    Args:
        day_data: Sorted DataFrame with timestamp and glucose data
        meal_start: Start hour of meal period (e.g., 7 for 7 AM)
        meal_end: End hour of meal period (e.g., 9 for 9 AM)
        meal_name: Name of the meal (e.g., "Breakfast")
        
    Returns:
        Dictionary with detailed spike information
    """
    result = {
        'detected': False,
        'meal_period': meal_name,
        'baseline_glucose': None,
        'peak_glucose': None,
        'increase': 0,
        'baseline_time': None,
        'peak_time': None,
        'meal_data': []
    }
    
    # Try multiple pre-meal windows to find baseline
    pre_meal_data = pd.DataFrame()
    
    # First try: 30 minutes before meal
    pre_meal_start = meal_start - 0.5 if meal_start > 0.5 else 0
    pre_meal_data = day_data[
        (day_data['hour'] >= pre_meal_start) & (day_data['hour'] < meal_start)
    ]
    
    # If no pre-meal data, try 1 hour before meal
    if len(pre_meal_data) < 1:
        pre_meal_start = meal_start - 1.0 if meal_start > 1.0 else 0
        pre_meal_data = day_data[
            (day_data['hour'] >= pre_meal_start) & (day_data['hour'] < meal_start)
        ]
    
    # If still no data, try 2 hours before meal
    if len(pre_meal_data) < 1:
        pre_meal_start = meal_start - 2.0 if meal_start > 2.0 else 0
        pre_meal_data = day_data[
            (day_data['hour'] >= pre_meal_start) & (day_data['hour'] < meal_start)
        ]
    
    # Get meal period data (during eating)
    meal_data = day_data[
        (day_data['hour'] >= meal_start) & (day_data['hour'] < meal_end)
    ]
    
    # Get post-meal period (1-2 hours after meal end)
    post_meal_start = meal_end
    post_meal_end = meal_end + 2
    post_meal_data = day_data[
        (day_data['hour'] >= post_meal_start) & (day_data['hour'] < post_meal_end)
    ]
    
    # Combine meal and post-meal data for comprehensive spike detection
    meal_and_post_data = pd.concat([meal_data, post_meal_data])
    
    # Alternative approach: if no pre-meal data, use first meal reading as baseline
    if len(pre_meal_data) < 1 and len(meal_data) >= 3:
        # Use first 2 meal readings as baseline if no pre-meal data available
        baseline_glucose = np.mean(meal_data['ValueInMgPerDl'].head(2).values)
        baseline_time = meal_data.iloc[0]['timestamp']
        # Use remaining meal + post-meal data for peak detection
        peak_data = pd.concat([meal_data.tail(len(meal_data)-2), post_meal_data])
        if len(peak_data) >= 1:
            peak_idx = np.argmax(peak_data['ValueInMgPerDl'].values)
            peak_glucose = peak_data.iloc[peak_idx]['ValueInMgPerDl']
            peak_time = peak_data.iloc[peak_idx]['timestamp']
        else:
            return result
    else:
        # Standard approach with pre-meal baseline
        if len(pre_meal_data) < 1 or len(meal_and_post_data) < 1:
            return result
        
        # Calculate baseline glucose (average of pre-meal period)
        baseline_glucose = np.mean(pre_meal_data['ValueInMgPerDl'].values)
        baseline_idx = np.argmin(np.abs(pre_meal_data['ValueInMgPerDl'].values - baseline_glucose))
        baseline_time = pre_meal_data.iloc[baseline_idx]['timestamp']
        
        # Find peak glucose during meal and post-meal periods
        peak_idx = np.argmax(meal_and_post_data['ValueInMgPerDl'].values)
        peak_glucose = meal_and_post_data.iloc[peak_idx]['ValueInMgPerDl']
        peak_time = meal_and_post_data.iloc[peak_idx]['timestamp']
    
    # Calculate glucose increase
    glucose_increase = peak_glucose - baseline_glucose
    
    # Create detailed meal data
    all_meal_data = pd.concat([pre_meal_data, meal_data, post_meal_data]).sort_values('timestamp')
    meal_readings = []
    for _, row in all_meal_data.iterrows():
        meal_readings.append({
            'time': row['timestamp'].strftime('%I:%M %p'),
            'glucose': row['ValueInMgPerDl']
        })
    
    # Update result
    result.update({
        'detected': glucose_increase >= 25,
        'baseline_glucose': float(baseline_glucose),
        'peak_glucose': float(peak_glucose),
        'increase': float(glucose_increase),
        'baseline_time': baseline_time.strftime('%I:%M %p'),
        'peak_time': peak_time.strftime('%I:%M %p'),
        'meal_data': meal_readings
    })
    
    return result


def detect_spike_after_meal_period(day_data: pd.DataFrame, meal_start: int, meal_end: int) -> bool:
    """
    Detect glucose spikes during or after a meal period.
    Enhanced to handle missing pre-meal data and catch spikes during meal time.
    
    Args:
        day_data: Sorted DataFrame with timestamp and glucose data
        meal_start: Start hour of meal period (e.g., 7 for 7 AM)
        meal_end: End hour of meal period (e.g., 9 for 9 AM)
        
    Returns:
        Boolean indicating if a post-meal spike was detected
    """
    # Try multiple pre-meal windows to find baseline
    pre_meal_data = pd.DataFrame()
    
    # First try: 30 minutes before meal
    pre_meal_start = meal_start - 0.5 if meal_start > 0.5 else 0
    pre_meal_data = day_data[
        (day_data['hour'] >= pre_meal_start) & (day_data['hour'] < meal_start)
    ]
    
    # If no pre-meal data, try 1 hour before meal
    if len(pre_meal_data) < 1:
        pre_meal_start = meal_start - 1.0 if meal_start > 1.0 else 0
        pre_meal_data = day_data[
            (day_data['hour'] >= pre_meal_start) & (day_data['hour'] < meal_start)
        ]
    
    # If still no data, try 2 hours before meal
    if len(pre_meal_data) < 1:
        pre_meal_start = meal_start - 2.0 if meal_start > 2.0 else 0
        pre_meal_data = day_data[
            (day_data['hour'] >= pre_meal_start) & (day_data['hour'] < meal_start)
        ]
    
    # Get meal period data (during eating)
    meal_data = day_data[
        (day_data['hour'] >= meal_start) & (day_data['hour'] < meal_end)
    ]
    
    # Get post-meal period (1-2 hours after meal end)
    post_meal_start = meal_end
    post_meal_end = meal_end + 2
    post_meal_data = day_data[
        (day_data['hour'] >= post_meal_start) & (day_data['hour'] < post_meal_end)
    ]
    
    # Combine meal and post-meal data for comprehensive spike detection
    meal_and_post_data = pd.concat([meal_data, post_meal_data])
    
    # Alternative approach: if no pre-meal data, use first meal reading as baseline
    if len(pre_meal_data) < 1 and len(meal_data) >= 3:
        # Use first 2 meal readings as baseline if no pre-meal data available
        baseline_glucose = np.mean(meal_data['ValueInMgPerDl'].head(2).values)
        # Use remaining meal + post-meal data for peak detection
        peak_data = pd.concat([meal_data.tail(len(meal_data)-2), post_meal_data])
        if len(peak_data) >= 1:
            peak_glucose = np.max(peak_data['ValueInMgPerDl'].values)
        else:
            return False
    else:
        # Standard approach with pre-meal baseline
        if len(pre_meal_data) < 1 or len(meal_and_post_data) < 1:
            return False
        
        # Calculate baseline glucose (average of pre-meal period)
        baseline_glucose = np.mean(pre_meal_data['ValueInMgPerDl'].values)
        
        # Find peak glucose during meal and post-meal periods
        peak_glucose = np.max(meal_and_post_data['ValueInMgPerDl'].values)
    
    # Calculate glucose increase
    glucose_increase = peak_glucose - baseline_glucose
    
    # Post-meal spike detected if increase is ≥25 mg/dL
    # Lowered threshold to catch more clinically relevant spikes
    return glucose_increase >= 25


def analyze_glucose_trends(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze overall glucose trends and patterns across all days.
    
    Args:
        df: DataFrame with timestamp and glucose data
        
    Returns:
        Dictionary with trend analysis results
    """
    if df.empty:
        return {}
    
    daily_summaries = compute_daily_summary(df)
    
    if not daily_summaries:
        return {}
    
    # Calculate overall statistics
    total_days = len(daily_summaries)
    
    # Count dawn phenomenon days
    dawn_days = 0
    for s in daily_summaries:
        dawn_info = s.get('dawn_phenomenon', False)
        if isinstance(dawn_info, dict):
            if dawn_info.get('detected', False):
                dawn_days += 1
        elif dawn_info:  # boolean True
            dawn_days += 1
    
    # Count spike days 
    spike_days = 0
    for s in daily_summaries:
        spike_info = s.get('postprandial_spikes', False)
        if isinstance(spike_info, dict):
            if spike_info.get('detected', False):
                spike_days += 1
        elif spike_info:  # boolean True
            spike_days += 1
    
    avg_tir = np.mean([s['time_in_range'] for s in daily_summaries])
    avg_cv = np.mean([s['cv'] for s in daily_summaries])
    avg_glucose = np.mean([s['mean_glucose'] for s in daily_summaries])
    
    return {
        'total_days_analyzed': total_days,
        'dawn_phenomenon_frequency': round((dawn_days / total_days) * 100, 1),
        'postprandial_spike_frequency': round((spike_days / total_days) * 100, 1),
        'average_time_in_range': round(avg_tir, 1),
        'average_cv': round(avg_cv, 1),
        'average_mean_glucose': round(avg_glucose, 1),
        'glucose_variability': 'High' if avg_cv > 36 else 'Moderate' if avg_cv > 24 else 'Low'
    }
