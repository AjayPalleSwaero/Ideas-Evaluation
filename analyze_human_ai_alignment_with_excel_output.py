#!/usr/bin/env python3
"""
Analyze Human-AI Alignment with Excel Output
This script answers:
1. Number of CIDs where Human Score matches exactly with at least one model
2. Number of CIDs where Human Score matches exactly with all models for all parameters
3. Which LLMs most closely match human judgments
4. Saves detailed results to Excel workbook with CID-level data
"""

import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import numpy as np
from collections import defaultdict

# Define metrics and models
METRICS = ["Novelty", "Usefulness", "Feasibility", "Scalability", "Sustainability"]
AI_MODELS = ["GPT-4o-mini", "GPT-5", "Gemini"]

def load_and_analyze_excel(file_path):
    """Load Excel file and analyze alignment patterns."""
    print(f"Loading Excel file: {file_path}")
    
    # Load with pandas for easier data manipulation
    df = pd.read_excel(file_path, header=[0, 1])
    
    print(f"Loaded {len(df)} CIDs with {len(df.columns)} columns")
    
    return df

def calculate_alignment_match(ai_range, ai_group, human_range, human_group):
    """
    Calculate alignment type between AI and human evaluation.
    Returns: 'perfect', 'partial', 'none', 'missing'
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

def analyze_alignment_patterns(df):
    """Analyze specific alignment patterns."""
    
    results = {
        'cids_with_at_least_one_match': [],
        'cids_with_all_models_match_all_metrics': [],
        'model_match_counts': defaultdict(int),
        'model_performance_by_metric': defaultdict(lambda: defaultdict(int)),
        'detailed_cid_analysis': []
    }
    
    print("\n" + "="*80)
    print("ANALYZING HUMAN-AI ALIGNMENT PATTERNS")
    print("="*80)
    
    # Track CIDs for detailed analysis
    total_cids = len(df)
    
    for idx, row in df.iterrows():
        cid = row[('Unnamed: 0_level_0', 'CID')]
        
        cid_analysis = {
            'cid': cid,
            'has_at_least_one_match': False,
            'all_models_match_all_metrics': True,
            'matches_by_metric': {},
            'total_matches': 0,
            'match_details': []
        }
        
        for metric in METRICS:
            try:
                # Get human range and group for this metric
                human_range_col = (metric, 'Human_range')
                human_group_col = (metric, 'Human_group')
                
                if human_range_col not in df.columns or human_group_col not in df.columns:
                    continue
                    
                human_range = row[human_range_col]
                human_group = row[human_group_col]
                
                metric_matches = {}
                metric_alignment_types = {}
                metric_has_match = False
                
                for model in AI_MODELS:
                    ai_range_col = (metric, f'{model}_range')
                    ai_group_col = (metric, f'{model}_group')
                    
                    if ai_range_col not in df.columns or ai_group_col not in df.columns:
                        continue
                    
                    ai_range = row[ai_range_col]
                    ai_group = row[ai_group_col]
                    
                    # Calculate alignment using the proper logic
                    alignment_type = calculate_alignment_match(ai_range, ai_group, human_range, human_group)
                    metric_alignment_types[model] = alignment_type
                    
                    # Consider perfect and partial as "matches" for at least one match question
                    has_match = alignment_type in ['perfect', 'partial']
                    metric_matches[model] = has_match
                    
                    if has_match:
                        metric_has_match = True
                        cid_analysis['total_matches'] += 1
                        results['model_match_counts'][model] += 1
                        results['model_performance_by_metric'][metric][model] += 1
                        cid_analysis['match_details'].append(f"{metric}-{model}-{alignment_type}")
                
                cid_analysis['matches_by_metric'][metric] = metric_matches
                cid_analysis['alignment_types_by_metric'] = getattr(cid_analysis, 'alignment_types_by_metric', {})
                cid_analysis['alignment_types_by_metric'][metric] = metric_alignment_types
                
                # If this metric has at least one match, mark CID
                if metric_has_match:
                    cid_analysis['has_at_least_one_match'] = True
                
                # Check if all models have perfect matches for this metric (for all models all metrics question)
                all_models_perfect_this_metric = all(metric_alignment_types.get(model, 'none') == 'perfect' for model in AI_MODELS)
                if not all_models_perfect_this_metric:
                    cid_analysis['all_models_match_all_metrics'] = False
                    
            except KeyError as e:
                print(f"Warning: Column not found for {metric}: {e}")
                cid_analysis['all_models_match_all_metrics'] = False
                continue
        
        # Final check for all models having perfect matches for all metrics
        if cid_analysis['all_models_match_all_metrics']:
            # Verify all metrics were processed and all had perfect matches
            all_metrics_processed = len(cid_analysis.get('alignment_types_by_metric', {})) == len(METRICS)
            if all_metrics_processed:
                all_perfect = True
                for metric_data in cid_analysis.get('alignment_types_by_metric', {}).values():
                    if not all(metric_data.get(model, 'none') == 'perfect' for model in AI_MODELS):
                        all_perfect = False
                        break
                if all_perfect:
                    results['cids_with_all_models_match_all_metrics'].append(cid_analysis)
        
        # Add to at least one match list
        if cid_analysis['has_at_least_one_match']:
            results['cids_with_at_least_one_match'].append(cid_analysis)
        
        results['detailed_cid_analysis'].append(cid_analysis)
    
    return results

def create_excel_output(results, output_filename="Human_AI_Alignment_Analysis_Results.xlsx"):
    """Create comprehensive Excel output with detailed CID-level analysis."""
    
    print(f"\nCreating Excel output: {output_filename}")
    
    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # Remove default sheet
    
    # Define styles
    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(color="FFFFFF", bold=True)
    match_fill = PatternFill("solid", fgColor="00C851")
    no_match_fill = PatternFill("solid", fgColor="FF4444")
    partial_fill = PatternFill("solid", fgColor="FFD700")
    
    # Sheet 1: Summary Results
    ws_summary = wb.create_sheet("Summary Results")
    
    # Summary statistics
    ws_summary['A1'] = "Human-AI Alignment Analysis Summary"
    ws_summary['A1'].font = Font(bold=True, size=16)
    ws_summary.merge_cells('A1:D1')
    
    # Question 1 results
    ws_summary['A3'] = "Q1: CIDs with at least one exact match"
    ws_summary['A3'].font = Font(bold=True)
    ws_summary['B3'] = len(results['cids_with_at_least_one_match'])
    ws_summary['B3'].fill = match_fill
    
    # Question 2 results
    ws_summary['A4'] = "Q2: CIDs with all models matching all metrics"
    ws_summary['A4'].font = Font(bold=True)
    ws_summary['B4'] = len(results['cids_with_all_models_match_all_metrics'])
    ws_summary['B4'].fill = match_fill
    
    # Total CIDs
    ws_summary['A5'] = "Total CIDs analyzed"
    ws_summary['A5'].font = Font(bold=True)
    ws_summary['B5'] = len(results['detailed_cid_analysis'])
    
    # Model rankings
    ws_summary['A7'] = "Model Performance Rankings"
    ws_summary['A7'].font = Font(bold=True, size=14)
    
    ws_summary['A8'] = "Model"
    ws_summary['B8'] = "Total Exact Matches"
    ws_summary['C8'] = "Percentage"
    for cell in ['A8', 'B8', 'C8']:
        ws_summary[cell].fill = header_fill
        ws_summary[cell].font = header_font
    
    model_rankings = sorted(results['model_match_counts'].items(), 
                           key=lambda x: x[1], reverse=True)
    total_possible = len(results['detailed_cid_analysis']) * len(METRICS)
    
    for i, (model, count) in enumerate(model_rankings, 9):
        percentage = (count / total_possible) * 100 if total_possible > 0 else 0
        ws_summary[f'A{i}'] = model
        ws_summary[f'B{i}'] = count
        ws_summary[f'C{i}'] = f"{percentage:.1f}%"
    
    # Sheet 2: CIDs with At Least One Match
    ws_at_least_one = wb.create_sheet("CIDs_At_Least_One_Match")
    
    # Headers
    headers = ['CID', 'Total Matches', 'Match Details'] + [f'{metric}_{model}' for metric in METRICS for model in AI_MODELS]
    for col, header in enumerate(headers, 1):
        cell = ws_at_least_one.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
    
    # Data rows
    for row, cid_data in enumerate(results['cids_with_at_least_one_match'], 2):
        ws_at_least_one.cell(row=row, column=1, value=cid_data['cid'])
        ws_at_least_one.cell(row=row, column=2, value=cid_data['total_matches'])
        ws_at_least_one.cell(row=row, column=3, value=', '.join(cid_data['match_details']))
        
        # Add alignment type data for each metric-model combination
        col = 4
        for metric in METRICS:
            for model in AI_MODELS:
                alignment_type = cid_data.get('alignment_types_by_metric', {}).get(metric, {}).get(model, 'none')
                cell = ws_at_least_one.cell(row=row, column=col, value=alignment_type.upper())
                
                if alignment_type == 'perfect':
                    cell.fill = match_fill
                    cell.font = Font(color="000000", bold=True)
                elif alignment_type == 'partial':
                    cell.fill = partial_fill
                    cell.font = Font(color="000000")
                else:
                    cell.fill = no_match_fill
                    cell.font = Font(color="FFFFFF")
                col += 1
    
    # Sheet 3: CIDs with All Models Matching All Metrics
    ws_all_match = wb.create_sheet("CIDs_All_Models_All_Metrics")
    
    # Headers
    for col, header in enumerate(headers, 1):
        cell = ws_all_match.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
    
    # Data rows
    for row, cid_data in enumerate(results['cids_with_all_models_match_all_metrics'], 2):
        ws_all_match.cell(row=row, column=1, value=cid_data['cid'])
        ws_all_match.cell(row=row, column=2, value=cid_data['total_matches'])
        ws_all_match.cell(row=row, column=3, value=', '.join(cid_data['match_details']))
        
        # Add alignment type data for each metric-model combination
        col = 4
        for metric in METRICS:
            for model in AI_MODELS:
                alignment_type = cid_data.get('alignment_types_by_metric', {}).get(metric, {}).get(model, 'none')
                cell = ws_all_match.cell(row=row, column=col, value=alignment_type.upper())
                
                if alignment_type == 'perfect':
                    cell.fill = match_fill
                    cell.font = Font(color="000000", bold=True)
                elif alignment_type == 'partial':
                    cell.fill = partial_fill
                    cell.font = Font(color="000000")
                else:
                    cell.fill = no_match_fill
                    cell.font = Font(color="FFFFFF")
                col += 1
    
    # Sheet 4: Complete CID Analysis
    ws_complete = wb.create_sheet("Complete_CID_Analysis")
    
    # Headers
    complete_headers = ['CID', 'Has_At_Least_One_Match', 'All_Models_All_Metrics', 'Total_Matches'] + \
                      [f'{metric}_{model}' for metric in METRICS for model in AI_MODELS]
    
    for col, header in enumerate(complete_headers, 1):
        cell = ws_complete.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
    
    # Data rows
    for row, cid_data in enumerate(results['detailed_cid_analysis'], 2):
        ws_complete.cell(row=row, column=1, value=cid_data['cid'])
        
        # At least one match
        cell = ws_complete.cell(row=row, column=2, value="Yes" if cid_data['has_at_least_one_match'] else "No")
        cell.fill = match_fill if cid_data['has_at_least_one_match'] else no_match_fill
        cell.font = Font(color="FFFFFF" if not cid_data['has_at_least_one_match'] else "000000")
        
        # All models all metrics
        cell = ws_complete.cell(row=row, column=3, value="Yes" if cid_data['all_models_match_all_metrics'] else "No")
        cell.fill = match_fill if cid_data['all_models_match_all_metrics'] else no_match_fill
        cell.font = Font(color="FFFFFF" if not cid_data['all_models_match_all_metrics'] else "000000")
        
        # Total matches
        ws_complete.cell(row=row, column=4, value=cid_data['total_matches'])
        
        # Individual alignment type data
        col = 5
        for metric in METRICS:
            for model in AI_MODELS:
                alignment_type = cid_data.get('alignment_types_by_metric', {}).get(metric, {}).get(model, 'none')
                cell = ws_complete.cell(row=row, column=col, value=alignment_type.upper())
                
                if alignment_type == 'perfect':
                    cell.fill = match_fill
                    cell.font = Font(color="000000", bold=True)
                elif alignment_type == 'partial':
                    cell.fill = partial_fill
                    cell.font = Font(color="000000")
                else:
                    cell.fill = no_match_fill
                    cell.font = Font(color="FFFFFF")
                col += 1
    
    # Auto-adjust column widths for all sheets
    for ws in [ws_summary, ws_at_least_one, ws_all_match, ws_complete]:
        for col in range(1, ws.max_column + 1):
            ws.column_dimensions[get_column_letter(col)].width = 15
    
    # Save workbook
    wb.save(output_filename)
    print(f"✅ Excel analysis saved to: {output_filename}")
    
    return output_filename

def print_summary_results(results):
    """Print comprehensive summary of alignment analysis."""
    
    print("\n" + "="*80)
    print("🎯 HUMAN-AI ALIGNMENT ANALYSIS RESULTS")
    print("="*80)
    
    # Question 1: CIDs where Human Score matches exactly with at least one model
    at_least_one_count = len(results['cids_with_at_least_one_match'])
    print(f"\n📊 QUESTION 1: CIDs where Human Score matches exactly with AT LEAST ONE model")
    print(f"   Answer: {at_least_one_count} CIDs")
    
    # Question 2: CIDs where Human Score matches exactly with ALL models for ALL parameters
    all_match_count = len(results['cids_with_all_models_match_all_metrics'])
    print(f"\n📊 QUESTION 2: CIDs where Human Score matches exactly with ALL models for ALL metrics")
    print(f"   Answer: {all_match_count} CIDs")
    
    # Question 3: Which LLMs most closely match human judgments
    print(f"\n📊 QUESTION 3: LLM Performance Ranking (Total exact matches)")
    print("-" * 50)
    
    model_rankings = sorted(results['model_match_counts'].items(), 
                           key=lambda x: x[1], reverse=True)
    
    total_possible = len(results['detailed_cid_analysis']) * len(METRICS)
    
    for rank, (model, count) in enumerate(model_rankings, 1):
        percentage = (count / total_possible) * 100 if total_possible > 0 else 0
        print(f"   {rank}. {model:<15}: {count:3d} exact matches ({percentage:5.1f}%)")
    
    return {
        'at_least_one_match_count': at_least_one_count,
        'all_models_all_metrics_count': all_match_count,
        'model_rankings': model_rankings,
        'total_cids': len(results['detailed_cid_analysis'])
    }

if __name__ == "__main__":
    # Load and analyze the data
    df = load_and_analyze_excel("Batch_Results_Analysis_Complete.xlsx")
    
    # Perform alignment analysis
    results = analyze_alignment_patterns(df)
    
    # Print comprehensive results
    summary = print_summary_results(results)
    
    # Create Excel output with detailed CID analysis
    output_file = create_excel_output(results)
    
    print("\n" + "="*80)
    print("✅ ANALYSIS COMPLETE!")
    print(f"📊 Detailed results saved to: {output_file}")
    print("="*80)