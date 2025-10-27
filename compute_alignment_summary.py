#!/usr/bin/env python3
"""
Compute AI-Human Alignment Summary Statistics
Analyzes the color-coded Excel data to generate percentage and count tables
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

# Metrics to analyze
METRICS = ["Novelty", "Usefulness", "Feasibility", "Scalability", "Sustainability"]
AI_MODELS = ["GPT-4o-mini", "GPT-5", "Gemini"]

def calculate_alignment_match(ai_range, ai_group, human_range, human_group):
    """
    Calculate alignment type between AI and human evaluation.
    Returns: 'perfect', 'partial', 'none'
    """
    if pd.isna(ai_range) or pd.isna(ai_group) or pd.isna(human_range) or pd.isna(human_group):
        return 'missing'
    
    range_match = (str(ai_range) == str(human_range))
    group_match = (str(ai_group) == str(human_group))
    
    if range_match and group_match:
        return 'perfect'
    elif range_match or group_match:
        return 'partial'
    else:
        return 'none'

def analyze_excel_data(excel_path: Path):
    """
    Load and analyze the Excel data to compute alignment statistics.
    """
    print(f"📊 Loading data from {excel_path}")
    
    # Read the Excel file with multi-level headers
    df = pd.read_excel(excel_path, header=[0, 1])
    
    print(f"✅ Loaded {len(df)} CIDs with {len(df.columns)} columns")
    
    # Initialize results storage
    results = {
        'overall_summary': {},
        'by_model': {},
        'by_metric': {},
        'detailed_breakdown': {},
        'model_ranking': {}
    }
    
    # Analyze each metric
    for metric in METRICS:
        print(f"🔍 Analyzing {metric}...")
        
        metric_results = {}
        
        # Get human baseline for this metric
        try:
            human_range_col = (metric, 'Human_range')
            human_group_col = (metric, 'Human_group')
            
            human_ranges = df[human_range_col]
            human_groups = df[human_group_col]
        except KeyError:
            print(f"⚠️ Warning: Could not find human columns for {metric}")
            continue
        
        # Analyze each AI model for this metric
        for model in AI_MODELS:
            try:
                ai_range_col = (metric, f'{model}_range')
                ai_group_col = (metric, f'{model}_group')
                
                ai_ranges = df[ai_range_col]
                ai_groups = df[ai_group_col]
                
                # Calculate alignments for each CID
                alignments = []
                for i in range(len(df)):
                    alignment = calculate_alignment_match(
                        ai_ranges.iloc[i], ai_groups.iloc[i],
                        human_ranges.iloc[i], human_groups.iloc[i]
                    )
                    alignments.append(alignment)
                
                # Count alignment types
                alignment_counts = pd.Series(alignments).value_counts()
                total_valid = len([a for a in alignments if a != 'missing'])
                
                model_stats = {
                    'perfect_count': alignment_counts.get('perfect', 0),
                    'partial_count': alignment_counts.get('partial', 0),
                    'none_count': alignment_counts.get('none', 0),
                    'missing_count': alignment_counts.get('missing', 0),
                    'total_valid': total_valid,
                    'total_cases': len(alignments)
                }
                
                # Calculate percentages
                if total_valid > 0:
                    model_stats['perfect_pct'] = (model_stats['perfect_count'] / total_valid) * 100
                    model_stats['partial_pct'] = (model_stats['partial_count'] / total_valid) * 100
                    model_stats['none_pct'] = (model_stats['none_count'] / total_valid) * 100
                else:
                    model_stats['perfect_pct'] = 0
                    model_stats['partial_pct'] = 0
                    model_stats['none_pct'] = 0
                
                metric_results[model] = model_stats
                
            except KeyError:
                print(f"⚠️ Warning: Could not find AI columns for {model} in {metric}")
                continue
        
        results['by_metric'][metric] = metric_results
    
    # Calculate overall statistics across all metrics
    print("📈 Computing overall statistics...")
    
    overall_stats = {}
    for model in AI_MODELS:
        total_perfect = sum(results['by_metric'][metric].get(model, {}).get('perfect_count', 0) 
                           for metric in METRICS if metric in results['by_metric'])
        total_partial = sum(results['by_metric'][metric].get(model, {}).get('partial_count', 0) 
                           for metric in METRICS if metric in results['by_metric'])
        total_none = sum(results['by_metric'][metric].get(model, {}).get('none_count', 0) 
                        for metric in METRICS if metric in results['by_metric'])
        total_valid = sum(results['by_metric'][metric].get(model, {}).get('total_valid', 0) 
                         for metric in METRICS if metric in results['by_metric'])
        
        overall_stats[model] = {
            'perfect_count': total_perfect,
            'partial_count': total_partial,
            'none_count': total_none,
            'total_valid': total_valid,
            'perfect_pct': (total_perfect / total_valid * 100) if total_valid > 0 else 0,
            'partial_pct': (total_partial / total_valid * 100) if total_valid > 0 else 0,
            'none_pct': (total_none / total_valid * 100) if total_valid > 0 else 0,
        }
    
    results['overall_summary'] = overall_stats
    
    # Calculate model ranking based on perfect + partial matches
    model_scores = {}
    for model in AI_MODELS:
        if model in overall_stats:
            # Weight perfect matches more than partial matches
            score = (overall_stats[model]['perfect_pct'] * 1.0 + 
                    overall_stats[model]['partial_pct'] * 0.5)
            model_scores[model] = score
    
    # Sort models by score
    ranked_models = sorted(model_scores.items(), key=lambda x: x[1], reverse=True)
    results['model_ranking'] = ranked_models
    
    return results

def create_summary_tables(results, output_path: Path):
    """
    Create formatted Excel tables with the alignment summary statistics.
    """
    print(f"📊 Creating summary tables in {output_path}")
    
    wb = Workbook()
    
    # Remove default sheet and create custom sheets
    wb.remove(wb.active)
    
    # Sheet 1: Overall Summary
    ws_overall = wb.create_sheet("Overall Summary")
    create_overall_summary_sheet(ws_overall, results)
    
    # Sheet 2: By Metric Breakdown
    ws_metric = wb.create_sheet("By Metric Analysis")
    create_by_metric_sheet(ws_metric, results)
    
    # Sheet 3: Model Comparison
    ws_comparison = wb.create_sheet("Model Comparison")
    create_model_comparison_sheet(ws_comparison, results)
    
    # Sheet 4: Detailed Statistics
    ws_detailed = wb.create_sheet("Detailed Stats")
    create_detailed_stats_sheet(ws_detailed, results)
    
    # Save workbook
    wb.save(output_path)
    print(f"✅ Summary tables saved to {output_path}")

def create_overall_summary_sheet(ws, results):
    """Create the overall summary sheet with key statistics."""
    
    # Define styles
    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(color="FFFFFF", bold=True, size=12)
    
    perfect_fill = PatternFill("solid", fgColor="00C851")
    partial_fill = PatternFill("solid", fgColor="FFD700")
    none_fill = PatternFill("solid", fgColor="FF4444")
    
    # Title
    ws['A1'] = "AI-Human Alignment Summary"
    ws['A1'].font = Font(bold=True, size=16)
    ws.merge_cells('A1:F1')
    
    # Headers
    headers = ['Model', 'Perfect Match', 'Perfect %', 'Partial Match', 'Partial %', 'No Match', 'No Match %', 'Total Cases']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    
    # Data rows
    overall = results.get('overall_summary', {})
    for row, model in enumerate(AI_MODELS, 4):
        if model in overall:
            stats = overall[model]
            
            ws.cell(row=row, column=1, value=model)
            
            # Perfect matches
            cell = ws.cell(row=row, column=2, value=stats['perfect_count'])
            cell.fill = perfect_fill
            cell.font = Font(bold=True)
            
            cell = ws.cell(row=row, column=3, value=f"{stats['perfect_pct']:.1f}%")
            cell.fill = perfect_fill
            cell.font = Font(bold=True)
            
            # Partial matches
            cell = ws.cell(row=row, column=4, value=stats['partial_count'])
            cell.fill = partial_fill
            
            cell = ws.cell(row=row, column=5, value=f"{stats['partial_pct']:.1f}%")
            cell.fill = partial_fill
            
            # No matches
            cell = ws.cell(row=row, column=6, value=stats['none_count'])
            cell.fill = none_fill
            cell.font = Font(color="FFFFFF")
            
            cell = ws.cell(row=row, column=7, value=f"{stats['none_pct']:.1f}%")
            cell.fill = none_fill
            cell.font = Font(color="FFFFFF")
            
            # Total
            ws.cell(row=row, column=8, value=stats['total_valid'])
    
    # Model ranking
    ws.cell(row=8, column=1, value="Model Ranking (Best to Worst):").font = Font(bold=True, size=12)
    
    ranking = results.get('model_ranking', [])
    for i, (model, score) in enumerate(ranking, 9):
        ws.cell(row=i, column=1, value=f"{i-8}. {model}")
        ws.cell(row=i, column=2, value=f"Score: {score:.1f}")
    
    # Auto-adjust column widths
    for col in range(1, 9):
        ws.column_dimensions[get_column_letter(col)].width = 15

def create_by_metric_sheet(ws, results):
    """Create detailed breakdown by metric."""
    
    # Title
    ws['A1'] = "Alignment Analysis by Metric"
    ws['A1'].font = Font(bold=True, size=16)
    ws.merge_cells('A1:E1')
    
    current_row = 3
    
    for metric in METRICS:
        if metric in results.get('by_metric', {}):
            # Metric header
            ws.cell(row=current_row, column=1, value=f"{metric} Alignment").font = Font(bold=True, size=14)
            current_row += 1
            
            # Sub-headers
            headers = ['Model', 'Perfect', 'Perfect %', 'Partial', 'Partial %', 'None', 'None %']
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=current_row, column=col, value=header)
                cell.fill = PatternFill("solid", fgColor="5B9BD5")
                cell.font = Font(color="FFFFFF", bold=True)
            current_row += 1
            
            # Data for each model
            metric_data = results['by_metric'][metric]
            for model in AI_MODELS:
                if model in metric_data:
                    stats = metric_data[model]
                    
                    ws.cell(row=current_row, column=1, value=model)
                    ws.cell(row=current_row, column=2, value=stats['perfect_count'])
                    ws.cell(row=current_row, column=3, value=f"{stats['perfect_pct']:.1f}%")
                    ws.cell(row=current_row, column=4, value=stats['partial_count'])
                    ws.cell(row=current_row, column=5, value=f"{stats['partial_pct']:.1f}%")
                    ws.cell(row=current_row, column=6, value=stats['none_count'])
                    ws.cell(row=current_row, column=7, value=f"{stats['none_pct']:.1f}%")
                    
                    current_row += 1
            
            current_row += 2  # Space between metrics
    
    # Auto-adjust column widths
    for col in range(1, 8):
        ws.column_dimensions[get_column_letter(col)].width = 12

def create_model_comparison_sheet(ws, results):
    """Create model comparison visualization."""
    
    # Title
    ws['A1'] = "Model Performance Comparison"
    ws['A1'].font = Font(bold=True, size=16)
    
    # Create a matrix showing performance across metrics
    ws.cell(row=3, column=1, value="Metric").fill = PatternFill("solid", fgColor="1F4E79")
    ws.cell(row=3, column=1).font = Font(color="FFFFFF", bold=True)
    
    for col, model in enumerate(AI_MODELS, 2):
        cell = ws.cell(row=3, column=col, value=f"{model} Perfect %")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
        cell.font = Font(color="FFFFFF", bold=True)
    
    # Add data
    for row, metric in enumerate(METRICS, 4):
        ws.cell(row=row, column=1, value=metric)
        
        if metric in results.get('by_metric', {}):
            metric_data = results['by_metric'][metric]
            for col, model in enumerate(AI_MODELS, 2):
                if model in metric_data:
                    pct = metric_data[model]['perfect_pct']
                    cell = ws.cell(row=row, column=col, value=f"{pct:.1f}%")
                    
                    # Color code based on percentage
                    if pct >= 70:
                        cell.fill = PatternFill("solid", fgColor="00C851")
                        cell.font = Font(color="FFFFFF", bold=True)
                    elif pct >= 40:
                        cell.fill = PatternFill("solid", fgColor="FFD700")
                    else:
                        cell.fill = PatternFill("solid", fgColor="FF4444")
                        cell.font = Font(color="FFFFFF")
    
    # Auto-adjust column widths
    for col in range(1, len(AI_MODELS) + 2):
        ws.column_dimensions[get_column_letter(col)].width = 18

def create_detailed_stats_sheet(ws, results):
    """Create detailed statistics sheet."""
    
    ws['A1'] = "Detailed Alignment Statistics"
    ws['A1'].font = Font(bold=True, size=16)
    
    # Export results as formatted JSON-like display
    current_row = 3
    
    ws.cell(row=current_row, column=1, value="Overall Summary:").font = Font(bold=True)
    current_row += 1
    
    overall = results.get('overall_summary', {})
    for model in AI_MODELS:
        if model in overall:
            ws.cell(row=current_row, column=1, value=f"{model}:")
            ws.cell(row=current_row, column=2, value=f"Perfect: {overall[model]['perfect_count']} ({overall[model]['perfect_pct']:.1f}%)")
            ws.cell(row=current_row, column=3, value=f"Partial: {overall[model]['partial_count']} ({overall[model]['partial_pct']:.1f}%)")
            ws.cell(row=current_row, column=4, value=f"None: {overall[model]['none_count']} ({overall[model]['none_pct']:.1f}%)")
            current_row += 1
    
    # Auto-adjust column widths
    for col in range(1, 5):
        ws.column_dimensions[get_column_letter(col)].width = 25

def print_console_summary(results):
    """Print a nice summary to console."""
    
    print("\n" + "="*80)
    print("🎯 AI-HUMAN ALIGNMENT SUMMARY REPORT")
    print("="*80)
    
    # Overall summary
    print("\n📊 OVERALL PERFORMANCE:")
    print("-" * 50)
    
    overall = results.get('overall_summary', {})
    for model in AI_MODELS:
        if model in overall:
            stats = overall[model]
            print(f"\n🤖 {model}:")
            print(f"   Perfect Match: {stats['perfect_count']:2d} ({stats['perfect_pct']:5.1f}%)")
            print(f"   Partial Match: {stats['partial_count']:2d} ({stats['partial_pct']:5.1f}%)")
            print(f"   No Match:      {stats['none_count']:2d} ({stats['none_pct']:5.1f}%)")
            print(f"   Total Cases:   {stats['total_valid']:2d}")
    
    # Model ranking
    print(f"\n🏆 MODEL RANKING:")
    print("-" * 30)
    ranking = results.get('model_ranking', [])
    for i, (model, score) in enumerate(ranking, 1):
        print(f"{i}. {model:<15} (Score: {score:5.1f})")
    
    # Best performing metrics
    print(f"\n📈 METRIC ANALYSIS:")
    print("-" * 40)
    
    metric_scores = {}
    for metric in METRICS:
        if metric in results.get('by_metric', {}):
            total_perfect = sum(results['by_metric'][metric].get(model, {}).get('perfect_count', 0) 
                              for model in AI_MODELS)
            total_cases = sum(results['by_metric'][metric].get(model, {}).get('total_valid', 0) 
                             for model in AI_MODELS)
            if total_cases > 0:
                metric_scores[metric] = (total_perfect / total_cases) * 100
    
    sorted_metrics = sorted(metric_scores.items(), key=lambda x: x[1], reverse=True)
    for metric, score in sorted_metrics:
        print(f"{metric:<15}: {score:5.1f}% perfect matches")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    # Set paths
    excel_path = Path("Batch_Results_Analysis_Complete.xlsx")
    output_path = Path("AI_Human_Alignment_Summary.xlsx")
    
    if not excel_path.exists():
        print(f"❌ Error: Could not find {excel_path}")
        print("Please run the main analysis script first.")
        exit(1)
    
    # Analyze the data
    results = analyze_excel_data(excel_path)
    
    # Print console summary
    print_console_summary(results)
    
    # Create summary tables
    create_summary_tables(results, output_path)
    
    # Save raw results as JSON for further analysis
    json_path = Path("alignment_analysis_results.json")
    with open(json_path, 'w') as f:
        # Convert numpy types to regular Python types for JSON serialization
        json_results = {}
        for key, value in results.items():
            json_results[key] = value
        json.dump(json_results, f, indent=2, default=str)
    
    print(f"\n💾 Raw results saved to: {json_path}")
    print(f"📊 Summary tables saved to: {output_path}")
    print("\n🎉 Analysis complete!")