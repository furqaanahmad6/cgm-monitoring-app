"""
AI interpreter service for CGM data analysis
Uses OpenAI API (including GitHub Models) to provide intelligent interpretation of CGM summaries.
"""

import os
import streamlit as st
from typing import Dict, Any, Optional
from openai import OpenAI

# Set GitHub API key for GitHub Models API


@st.cache_resource
def init_openai_client() -> Optional[OpenAI]:
    """
    Initialize OpenAI client with support for GitHub Models API.
    
    Returns:
        OpenAI client instance or None if initialization fails
    """
    try:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            st.warning("⚠️ API key not found. Using local T5 summarization only.")
            return None

        # Check if it's a GitHub token (for GitHub Models API)
        if api_key.startswith("ghp_"):
            st.info("🔗 Using GitHub Models API (50 requests/day limit)")
            return OpenAI(
                base_url="https://models.github.ai/inference",
                api_key=api_key,
            )
        else:
            # Regular OpenAI API
            st.info("🤖 Using OpenAI API")
            return OpenAI(api_key=api_key)

    except Exception as e:
        st.warning(f"API client initialization failed: {e}")
        return None


def interpret_summary(summary: Dict[str, Any]) -> str:
    """
    Constructs a system+user prompt embedding the daily stats and calls OpenAI GitHub 
    with model 'gpt-4o-mini' to interpret a single day's CGM summary.
    
    Args:
        summary: Dictionary containing daily CGM statistics
        
    Returns:
        AI interpretation as a string
    """
    client = init_openai_client()
    
    if not client:
        return "AI interpretation unavailable - API client not initialized."
    
    # Construct system prompt
    system_prompt = """You are a clinical diabetes specialist AI assistant analyzing continuous glucose monitoring (CGM) data. 

Your role is to provide clear, actionable insights based on daily glucose patterns and statistics. Focus on:
- Clinical significance of glucose patterns
- Recommendations for glucose management
- Identification of concerning trends
- Practical lifestyle suggestions

Be concise, professional, and avoid medical diagnosis. Always recommend consulting healthcare providers for medical decisions."""

    # Construct user prompt with embedded daily stats
    user_prompt = f"""Please analyze this daily CGM summary:

**Date:** {summary['date']}
**Glucose Statistics:**
- Mean glucose: {summary['mean_glucose']} mg/dL
- Time in range (70-180 mg/dL): {summary['time_in_range']}%
- Coefficient of variation: {summary['cv']}%
- Hypoglycemic events (<70 mg/dL): {summary['hypo_events']}
- Hyperglycemic events (>180 mg/dL): {summary['hyper_events']}
- Total readings: {summary['total_readings']}

**Pattern Detection:**
- Dawn phenomenon (≥20 mg/dL rise 2-8 AM): {'Detected' if summary['dawn_phenomenon'] else 'Not detected'}
- Post-meal spikes (≥30 mg/dL rise 1-2hrs post-meal): {'Detected' if summary['postprandial_spikes'] else 'Not detected'}

Provide a clinical interpretation focusing on glucose control quality, pattern significance, and actionable recommendations."""

    try:
        # Call OpenAI with gpt-4o-mini model
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=500,
            temperature=0.9
        )
        
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        return f"AI interpretation failed: {str(e)}"


def interpret_multiple_summaries(summaries: list) -> str:
    """
    Interpret multiple days of CGM summaries to identify trends and patterns.
    
    Args:
        summaries: List of daily summary dictionaries
        
    Returns:
        AI interpretation of trends across multiple days
    """
    client = init_openai_client()
    
    if not client:
        return "AI interpretation unavailable - API client not initialized."
    
    if not summaries:
        return "No data available for interpretation."
    
    # Calculate summary statistics
    total_days = len(summaries)
    avg_glucose = sum(s['mean_glucose'] for s in summaries) / total_days
    avg_tir = sum(s['time_in_range'] for s in summaries) / total_days
    avg_cv = sum(s['cv'] for s in summaries) / total_days
    
    # Count dawn phenomenon days (handle both dict and boolean formats)
    dawn_days = 0
    for s in summaries:
        dawn_info = s.get('dawn_phenomenon', False)
        if isinstance(dawn_info, dict):
            if dawn_info.get('detected', False):
                dawn_days += 1
        elif dawn_info:  # boolean True
            dawn_days += 1
    
    # Count spike days (handle both dict and boolean formats)
    spike_days = 0
    for s in summaries:
        spike_info = s.get('postprandial_spikes', False)
        if isinstance(spike_info, dict):
            if spike_info.get('detected', False):
                spike_days += 1
        elif spike_info:  # boolean True
            spike_days += 1
    
    total_hypo = sum(s['hypo_events'] for s in summaries)
    total_hyper = sum(s['hyper_events'] for s in summaries)
    
    # Construct system prompt
    system_prompt = """You are a clinical diabetes specialist AI assistant analyzing multi-day continuous glucose monitoring (CGM) trends.

Provide comprehensive analysis focusing on:
- Overall glucose control patterns
- Trend identification and clinical significance
- Risk assessment based on patterns
- Comprehensive management recommendations
- Lifestyle and medication considerations

Be thorough but concise, professional, and evidence-based. Always recommend consulting healthcare providers."""

    # Construct user prompt with trend data
    user_prompt = f"""Analyze this {total_days}-day CGM trend summary:

**Overall Statistics:**
- Average glucose: {avg_glucose:.1f} mg/dL
- Average time in range: {avg_tir:.1f}%
- Average glucose variability (CV): {avg_cv:.1f}%
- Total hypoglycemic events: {total_hypo}
- Total hyperglycemic events: {total_hyper}

**Pattern Frequency:**
- Dawn phenomenon: {dawn_days}/{total_days} days ({dawn_days/total_days*100:.1f}%)
- Post-meal spikes: {spike_days}/{total_days} days ({spike_days/total_days*100:.1f}%)

**Daily Breakdown:**
{chr(10).join([f"Day {i+1} ({s['date']}): Mean {s['mean_glucose']}mg/dL, TIR {s['time_in_range']}%, Dawn: {'Y' if s['dawn_phenomenon'] else 'N'}, Spikes: {'Y' if s['postprandial_spikes'] else 'N'}" for i, s in enumerate(summaries[:7])])}
{'...(showing first 7 days)' if total_days > 7 else ''}

Provide a comprehensive clinical interpretation with trend analysis and management recommendations."""

    try:
        # Call OpenAI with gpt-4o-mini model
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=800,
            temperature=0.7
        )
        
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        return f"Multi-day AI interpretation failed: {str(e)}"


def get_ai_availability_status() -> Dict[str, Any]:
    """
    Check AI service availability and return status information.
    
    Returns:
        Dictionary with availability status and service details
    """
    try:
        api_key = os.getenv("OPENAI_API_KEY")
        
        if not api_key:
            return {
                "available": False,
                "service": "None",
                "model": "N/A",
                "daily_limit": "N/A",
                "error": "No API key found. Set OPENAI_API_KEY environment variable."
            }
        
        if api_key.startswith("ghp_"):
            return {
                "available": True,
                "service": "GitHub Models API",
                "model": "gpt-4o-mini",
                "daily_limit": "50 requests/day"
            }
        else:
            return {
                "available": True,
                "service": "OpenAI API",
                "model": "gpt-4o-mini",
                "daily_limit": "Based on your plan"
            }
            
    except Exception as e:
        return {
            "available": False,
            "service": "Error",
            "model": "N/A",
            "daily_limit": "N/A",
            "error": str(e)
        }
