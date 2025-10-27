#!/usr/bin/env python3
"""
Process batch JSON results and create formatted Excel output
Similar to step2_format.py but adapted for the new JSON structure
"""

import json
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import ColorScaleRule
from typing import Dict, List, Any, Optional

# Metrics to extract from evaluation scores
METRICS = ["novelty", "usefulness", "feasibility", "scalability", "sustainability"]

def score_to_range_group(score: Optional[float]) -> tuple[str, str]:
    """Convert numerical score to range and performance group."""
    if score is None: 
        return ("", "")
    try: 
        s = float(score)
    except Exception: 
        return ("", "")
    
    # Clamp score to valid range
    s = max(1.0, min(10.0, s))
    
    # Calculate range bucket
    bucket = int((s-1)//2)
    start = 1 + bucket*2
    end = start + 1
    rng = f"{start}-{end}"
    
    # Determine performance group
    if s < 7:
        grp = "Low"
    elif s < 9:
        grp = "Mid"
    else:
        grp = "High"
    
    return rng, grp

def extract_problem_solution(input_dir: Path) -> Dict[str, Dict[str, str]]:
    """Extract problem/solution pairs by CID from any available JSON file."""
    problem_solution_map = {}
    
    for json_file in input_dir.glob("*.json"):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            cid = data.get('metadata', {}).get('cid')
            if cid and cid not in problem_solution_map:
                input_data = data.get('input', {})
                problem_solution_map[cid] = {
                    'problem': input_data.get('problem', ''),
                    'solution': input_data.get('solution', '')
                }
        except Exception as e:
            print(f"Error reading {json_file}: {e}")
            continue
    
    return problem_solution_map

def load_human_scores(human_csv_path: Path) -> Dict[str, Dict[str, str]]:
    """Load human evaluation scores from CSV file."""
    import pandas as pd
    
    try:
        df = pd.read_csv(human_csv_path)
        human_scores = {}
        
        for _, row in df.iterrows():
            cid = str(row['CID'])
            human_scores[cid] = {
                'novelty': row['Human_Novelty'],
                'usefulness': row['Human_Usefulness'], 
                'feasibility': row['Human_Feasibility'],
                'scalability': row['Human_Scalability'],
                'sustainability': row['Human_Sustainability']
            }
        
        return human_scores
    except Exception as e:
        print(f"Error loading human scores: {e}")
        return {}

def range_to_group(range_str: str) -> str:
    """Convert range string (e.g., '1-2') to performance group."""
    if not range_str:
        return ""
    
    try:
        # Extract the start value from range like "1-2"
        start_val = int(range_str.split('-')[0])
        if start_val < 7:
            return "Low"
        elif start_val < 9:
            return "Mid"
        else:
            return "High"
    except:
        return ""

def process_batch_results(input_dir: Path, output_path: Path, human_csv_path: Path = None):
    """Process all JSON files in batch results directory and create Excel output."""
    
    # First, extract problem/solution mappings
    problem_solution_map = extract_problem_solution(input_dir)
    
    # Load human scores if provided
    human_scores = {}
    if human_csv_path and human_csv_path.exists():
        human_scores = load_human_scores(human_csv_path)
        print(f"Loaded human scores for {len(human_scores)} CIDs")
    
    # Group files by CID and model
    results_by_cid = {}
    
    for json_file in input_dir.glob("*.json"):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            cid = data.get('metadata', {}).get('cid')
            model = data.get('metadata', {}).get('llm_model')
            
            if not cid or not model:
                continue
                
            if cid not in results_by_cid:
                results_by_cid[cid] = {}
            
            # Store evaluation scores and feedback
            evaluation = data.get('evaluation', {}).get('scores', {})
            feedback = data.get('feedback', {}).get('student_feedback', '')
            
            results_by_cid[cid][model] = {
                'evaluation': evaluation,
                'feedback': feedback
            }
            
        except Exception as e:
            print(f"Error processing {json_file}: {e}")
            continue
    
    # Create intermediary dataset with all columns
    intermediary_data = []
    
    for cid, models_data in results_by_cid.items():
        # Base information
        problem_solution = problem_solution_map.get(cid, {'problem': '', 'solution': ''})
        human_eval = human_scores.get(cid, {})
        
        # Collect all data for this CID
        row_data = {
            'cid': cid,
            'language': 'English',
            'problem': problem_solution['problem'],
            'solution': problem_solution['solution']
        }
        
        # Add model evaluations and feedback
        for model, model_data in models_data.items():
            model_key = 'gpt4_mini' if 'gpt-4o-mini' in model else ('gpt5' if 'gpt-5' in model else 'gemini')
            
            evaluation = model_data.get('evaluation', {})
            feedback = model_data.get('feedback', '')
            
            # Store evaluation scores
            for metric in METRICS:
                if metric in evaluation:
                    row_data[f'{model_key}_{metric}_score'] = evaluation[metric].get('score')
                    row_data[f'{model_key}_{metric}_reason'] = evaluation[metric].get('reason', '')
                else:
                    row_data[f'{model_key}_{metric}_score'] = None
                    row_data[f'{model_key}_{metric}_reason'] = ''
            
            # Store feedback
            row_data[f'{model_key}_feedback'] = feedback
        
        # Add human scores
        for metric in METRICS:
            human_range = human_eval.get(metric, '')
            row_data[f'human_{metric}_range'] = human_range
            row_data[f'human_{metric}_group'] = range_to_group(human_range)
        
        intermediary_data.append(row_data)
    
    # Now create final Excel structure
    rows = []
    
    for data in intermediary_data:
        base_row = [
            data['cid'],
            data['language'],
            data['problem'],
            data['solution']
        ]
        
        row = base_row.copy()
        
        # Process each metric - evaluation scores first
        for metric in METRICS:
            # Get scores for each model
            gpt4_mini_score = data.get(f'gpt4_mini_{metric}_score')
            gpt5_score = data.get(f'gpt5_{metric}_score')
            gemini_score = data.get(f'gemini_{metric}_score')
            
            # Get human range and group
            human_range = data.get(f'human_{metric}_range', '')
            human_group = data.get(f'human_{metric}_group', '')
            
            # Get reasons
            gpt4_mini_reason = data.get(f'gpt4_mini_{metric}_reason', '')
            gpt5_reason = data.get(f'gpt5_{metric}_reason', '')
            gemini_reason = data.get(f'gemini_{metric}_reason', '')
            
            # Calculate ranges and groups for model scores
            gpt4_mini_range, gpt4_mini_group = score_to_range_group(gpt4_mini_score)
            gpt5_range, gpt5_group = score_to_range_group(gpt5_score)
            gemini_range, gemini_group = score_to_range_group(gemini_score)
            
            # Add evaluation data: scores, reasons, ranges, groups
            row.extend([
                gpt4_mini_score, gpt5_score, gemini_score, human_range,
                gpt4_mini_reason, gpt5_reason, gemini_reason, '',  # No human reason
                gpt4_mini_range, gpt5_range, gemini_range, human_range,
                gpt4_mini_group, gpt5_group, gemini_group, human_group
            ])
        
        # Add feedback columns after evaluation
        gpt4_mini_feedback = data.get('gpt4_mini_feedback', '')
        gpt5_feedback = data.get('gpt5_feedback', '')
        gemini_feedback = data.get('gemini_feedback', '')
        
        row.extend([gpt4_mini_feedback, gpt5_feedback, gemini_feedback])
        
        # Add matching columns for each parameter
        matching_columns = []
        for metric in METRICS:
            # Get human range for this metric
            human_range = data.get(f'human_{metric}_range', '')
            
            # Get AI model ranges for this metric
            gpt4_mini_range = score_to_range_group(data.get(f'gpt4_mini_{metric}_score'))[0]
            gpt5_range = score_to_range_group(data.get(f'gpt5_{metric}_score'))[0]
            gemini_range = score_to_range_group(data.get(f'gemini_{metric}_score'))[0]
            
            # Check if any model matches human range
            is_match = "No"
            if human_range:
                if (str(gpt4_mini_range) == str(human_range) or 
                    str(gpt5_range) == str(human_range) or 
                    str(gemini_range) == str(human_range)):
                    is_match = "Yes"
            
            matching_columns.append(is_match)
        
        row.extend(matching_columns)
        
        # Add final is_matched column (Yes if any parameter has a match)
        final_match = "Yes" if "Yes" in matching_columns else "No"
        row.append(final_match)
        
        rows.append(row)
    
    # Create Excel workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Batch_Results_Analysis"
    
    # Build headers
    base_headers = ["CID", "Language", "Problem", "Solution"]
    
    # Create multi-level headers
    top_headers = base_headers.copy()
    sub_headers = base_headers.copy()
    
    for metric in METRICS:
        # Each metric gets 16 columns (4 models × 4 data types each)
        top_headers.extend([metric.title()] * 16)
        sub_headers.extend([
            "GPT-4o-mini_score", "GPT-5_score", "Gemini_score", "Human_score",
            "GPT-4o-mini_reason", "GPT-5_reason", "Gemini_reason", "Human_reason",
            "GPT-4o-mini_range", "GPT-5_range", "Gemini_range", "Human_range",
            "GPT-4o-mini_group", "GPT-5_group", "Gemini_group", "Human_group"
        ])
    
    # Add feedback headers
    top_headers.extend(["Feedback"] * 3)
    sub_headers.extend(["GPT-4o-mini_feedback", "GPT-5_feedback", "Gemini_feedback"])
    
    # Add matching headers for each parameter
    top_headers.extend(["Parameter Matching"] * len(METRICS))
    for metric in METRICS:
        sub_headers.append(f"is_{metric}_matches")
    
    # Add final matching header
    top_headers.append("Overall Matching")
    sub_headers.append("is_matched")
    
    # Write headers
    for j, (top, sub) in enumerate(zip(top_headers, sub_headers), start=1):
        if j <= len(base_headers):
            ws.cell(row=1, column=j, value="")
        else:
            ws.cell(row=1, column=j, value=top)
        ws.cell(row=2, column=j, value=sub)
    
    # Write data
    for i, row in enumerate(rows, start=3):
        for j, value in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=value)
    
    # Merge headers for metrics and feedback
    col_idx = len(base_headers) + 1
    for metric in METRICS:
        ws.merge_cells(start_row=1, end_row=1, start_column=col_idx, end_column=col_idx + 15)
        col_idx += 16
    
    # Merge feedback header
    ws.merge_cells(start_row=1, end_row=1, start_column=col_idx, end_column=col_idx + 2)
    col_idx += 3
    
    # Merge parameter matching header
    ws.merge_cells(start_row=1, end_row=1, start_column=col_idx, end_column=col_idx + len(METRICS) - 1)
    col_idx += len(METRICS)
    
    # Overall matching header (single column, no merge needed)
    
    # Apply styling
    apply_excel_styling(ws, len(top_headers), len(rows) + 2)
    
    # Save workbook
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"Excel file saved to: {output_path}")
    return output_path

def apply_excel_styling(ws, num_cols: int, num_rows: int):
    """Apply professional styling to the Excel worksheet."""
    
    # Professional header styles with hierarchy
    main_header_fill = PatternFill("solid", fgColor="1F4E79")    # Deep blue
    metric_header_fill = PatternFill("solid", fgColor="2E75B6")  # Medium blue  
    sub_header_fill = PatternFill("solid", fgColor="5B9BD5")     # Light blue
    feedback_header_fill = PatternFill("solid", fgColor="70AD47") # Green for feedback
    
    # Header fonts with hierarchy
    main_header_font = Font(color="FFFFFF", bold=True, size=14)
    metric_header_font = Font(color="FFFFFF", bold=True, size=12)
    sub_header_font = Font(color="FFFFFF", bold=True, size=10)
    
    # Alignments
    center = Alignment(wrap_text=True, horizontal="center", vertical="center")
    left = Alignment(wrap_text=True, horizontal="left", vertical="top")
    
    # Enhanced border styles
    thin = Side(style="thin", color="D0D0D0")
    medium = Side(style="medium", color="B0B0B0")
    thick = Side(style="thick", color="404040")
    
    # Different border types for visual hierarchy
    header_border = Border(top=thick, bottom=thick, left=medium, right=medium)
    sub_border = Border(top=medium, bottom=medium, left=thin, right=thin)
    data_border = Border(top=thin, bottom=thin, left=thin, right=thin)
    
    # BRIGHT AI vs Human comparison colors for high visibility
    perfect_match_fill = PatternFill("solid", fgColor="00C851")   # Bright green
    partial_match_fill = PatternFill("solid", fgColor="FFD700")   # Bright gold/yellow
    no_match_fill = PatternFill("solid", fgColor="FF4444")       # Bright red
    human_baseline_fill = PatternFill("solid", fgColor="A8E6CF")  # Soft mint green
    
    # Additional professional colors
    alternating_fill_1 = PatternFill("solid", fgColor="FFFFFF")   # White
    alternating_fill_2 = PatternFill("solid", fgColor="F8F9FA")   # Very light gray
    
    # Matching column colors
    match_yes_fill = PatternFill("solid", fgColor="90EE90")      # Light green for "Yes"
    match_no_fill = PatternFill("solid", fgColor="FFB6C1")       # Light pink for "No"
    match_overall_yes_fill = PatternFill("solid", fgColor="32CD32")  # Lime green for overall "Yes"
    match_overall_no_fill = PatternFill("solid", fgColor="FF69B4")   # Hot pink for overall "No"
    
    # Apply enhanced header styling with visual hierarchy
    for col in range(1, num_cols + 1):
        # Main header row - different colors for different sections
        cell1 = ws.cell(row=1, column=col)
        cell1.alignment = center
        cell1.border = header_border
        
        # Determine header type and apply appropriate styling
        header_value = cell1.value or ""
        if col <= 4:  # Base info columns
            cell1.fill = main_header_fill
            cell1.font = main_header_font
        elif "Feedback" in str(header_value):
            cell1.fill = feedback_header_fill  
            cell1.font = metric_header_font
        elif "Parameter Matching" in str(header_value):
            cell1.fill = PatternFill("solid", fgColor="9370DB")  # Medium slate blue for matching
            cell1.font = metric_header_font
        elif "Overall Matching" in str(header_value):
            cell1.fill = PatternFill("solid", fgColor="4B0082")  # Indigo for overall matching
            cell1.font = metric_header_font
        else:  # Metric columns
            cell1.fill = metric_header_fill
            cell1.font = metric_header_font
        
        # Sub-header row with enhanced styling
        cell2 = ws.cell(row=2, column=col)
        cell2.fill = sub_header_fill
        cell2.font = sub_header_font
        cell2.alignment = center
        cell2.border = sub_border
        
        # Add special formatting for specific column types
        sub_header_value = cell2.value or ""
        if "score" in sub_header_value:
            cell2.font = Font(color="FFFFFF", bold=True, size=10, italic=True)  # Italics for scores
        elif "range" in sub_header_value or "group" in sub_header_value:
            cell2.font = Font(color="FFFFFF", bold=True, size=10, underline="single")  # Underline for comparison cols
    
    # Apply data styling with AI vs Human comparison
    for r in range(3, num_rows + 1):
        # Collect human values for this row for comparison
        human_ranges = {}
        human_groups = {}
        
        # First pass: collect human baseline values
        current_metric = None
        for c in range(1, num_cols + 1):
            col_header = ws.cell(row=2, column=c).value or ""
            metric = ws.cell(row=1, column=c).value or ""
            
            # Track current metric (use the last non-empty metric seen)
            if metric:
                current_metric = metric
            
            if isinstance(col_header, str):
                if col_header == "Human_range" and current_metric:
                    human_ranges[current_metric] = ws.cell(row=r, column=c).value
                elif col_header == "Human_group" and current_metric:
                    human_groups[current_metric] = ws.cell(row=r, column=c).value
        
        # Second pass: apply styling based on comparison
        current_metric = None
        for c in range(1, num_cols + 1):
            cell = ws.cell(row=r, column=c)
            cell.alignment = left
            cell.border = data_border
            
            col_header = ws.cell(row=2, column=c).value or ""
            metric = ws.cell(row=1, column=c).value or ""
            
            # Track current metric (use the last non-empty metric seen)
            if metric:
                current_metric = metric
            
            # Enhanced alternating row colors
            default_fill = alternating_fill_1 if r % 2 else alternating_fill_2
            cell.fill = default_fill
            cell.border = data_border
            
            # Add subtle row highlighting for better readability
            if r % 10 == 3:  # Every 10th row gets slightly darker background
                cell.fill = PatternFill("solid", fgColor="F0F0F0")
            
            if isinstance(col_header, str):
                # ONLY COLOR RANGE AND GROUP COLUMNS - NOT SCORES!
                
                # Human range/group columns - always green (baseline) with enhanced styling
                if col_header.startswith("Human_") and (col_header.endswith("_range") or col_header.endswith("_group")):
                    cell.fill = human_baseline_fill
                    cell.font = Font(bold=True, size=10)  # Bold for human baseline
                    cell.border = Border(top=medium, bottom=medium, left=medium, right=medium)
                
                # AI model range/group columns - compare with human
                elif (col_header.endswith("_range") or col_header.endswith("_group")) and not col_header.startswith("Human_"):
                    if current_metric in human_ranges and current_metric in human_groups:
                        human_range = human_ranges[current_metric]
                        human_group = human_groups[current_metric]
                        
                        # Get AI model prefix (e.g., "GPT-4o-mini", "GPT-5", "Gemini")
                        model_prefix = col_header.rsplit('_', 1)[0]  # Remove "_range" or "_group"
                        
                        # Find corresponding range and group for this AI model in same metric
                        ai_range = None
                        ai_group = None
                        
                        # Use simpler approach - find the values by checking this metric's columns
                        temp_metric = None
                        for c2 in range(1, num_cols + 1):
                            h2 = ws.cell(row=2, column=c2).value or ""
                            m2 = ws.cell(row=1, column=c2).value or ""
                            
                            # Track metric in this inner loop too
                            if m2:
                                temp_metric = m2
                            
                            if temp_metric == current_metric:  # Same metric
                                if h2 == f"{model_prefix}_range":
                                    ai_range = ws.cell(row=r, column=c2).value
                                elif h2 == f"{model_prefix}_group":
                                    ai_group = ws.cell(row=r, column=c2).value
                        
                        # Apply enhanced color coding with visual indicators
                        if ai_range is not None and ai_group is not None and human_range and human_group:
                            range_match = (str(ai_range) == str(human_range))
                            group_match = (str(ai_group) == str(human_group))
                            
                            if range_match and group_match:
                                # Perfect match - bright green with bold font
                                cell.fill = perfect_match_fill  
                                cell.font = Font(bold=True, size=10, color="FFFFFF")
                                green_side = Side(style="medium", color="00C851")
                                cell.border = Border(top=medium, bottom=medium, left=green_side, right=green_side)
                            elif range_match or group_match:
                                # Partial match - bright gold with normal font
                                cell.fill = partial_match_fill
                                cell.font = Font(bold=False, size=10, color="000000")
                                gold_side = Side(style="medium", color="FFD700")
                                cell.border = Border(top=medium, bottom=medium, left=gold_side, right=gold_side)
                            else:
                                # No match - bright red with italic font
                                cell.fill = no_match_fill
                                cell.font = Font(bold=False, size=10, color="FFFFFF", italic=True)
                                red_side = Side(style="medium", color="FF4444")
                                cell.border = Border(top=medium, bottom=medium, left=red_side, right=red_side)
                
                # Score columns - ONLY center alignment, NO COLORING
                elif col_header.endswith("_score"):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    # NO COLOR CODING FOR SCORES!
                
                # Matching columns - color based on Yes/No values
                elif col_header.startswith("is_") and col_header.endswith("_matches"):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    cell_value = str(cell.value or "").strip()
                    if cell_value == "Yes":
                        cell.fill = match_yes_fill
                        cell.font = Font(bold=True, color="008000")  # Dark green text
                    elif cell_value == "No":
                        cell.fill = match_no_fill
                        cell.font = Font(bold=True, color="8B0000")  # Dark red text
                
                # Overall matching column - stronger colors
                elif col_header == "is_matched":
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    cell_value = str(cell.value or "").strip()
                    if cell_value == "Yes":
                        cell.fill = match_overall_yes_fill
                        cell.font = Font(bold=True, size=11, color="FFFFFF")  # White text
                        cell.border = Border(top=medium, bottom=medium, left=medium, right=medium)
                    elif cell_value == "No":
                        cell.fill = match_overall_no_fill
                        cell.font = Font(bold=True, size=11, color="FFFFFF")  # White text
                        cell.border = Border(top=medium, bottom=medium, left=medium, right=medium)
    
    # Enhanced column width settings for better readability
    for c in range(1, num_cols + 1):
        h2 = ws.cell(row=2, column=c).value or ""
        
        if h2 in ("Problem", "Solution"):
            w = 50  # Even wider for better text display
        elif h2 == "CID":
            w = 10  # Compact for ID
        elif h2 == "Language":
            w = 12  # Standard width
        elif isinstance(h2, str) and "reason" in h2:
            w = 45  # Wide for detailed explanations
        elif isinstance(h2, str) and "feedback" in h2:
            w = 55  # Extra wide for feedback text
        elif isinstance(h2, str) and h2.endswith("_score"):
            w = 14  # Slightly wider for score visibility
        elif isinstance(h2, str) and (h2.endswith("_range") or h2.endswith("_group")):
            w = 16  # Wider for the important comparison columns
        elif isinstance(h2, str) and (h2.startswith("is_") and h2.endswith("_matches")):
            w = 15  # Appropriate width for matching columns
        elif h2 == "is_matched":
            w = 12  # Compact width for overall matching
        else:
            w = 18  # Default wider width
            
        ws.column_dimensions[get_column_letter(c)].width = w
    
    # Add professional touches
    # 1. Auto-filter for easy data exploration
    ws.auto_filter.ref = f"A2:{get_column_letter(num_cols)}{num_rows}"
    
    # 2. Enhanced freeze panes - freeze first 4 columns + headers
    ws.freeze_panes = "E3"  # Freeze CID, Language, Problem, Solution + headers
    
    # 3. Set print settings for professional output
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0  # Allow multiple pages vertically
    
    # 4. Add professional margins
    ws.page_margins.left = 0.5
    ws.page_margins.right = 0.5
    ws.page_margins.top = 0.75
    ws.page_margins.bottom = 0.75
    ws.page_margins.header = 0.3
    ws.page_margins.footer = 0.3
    
    # NO COLOR SCALE FOR SCORE COLUMNS - we only color range/group columns!
    
    # 5. Add worksheet protection (optional - users can still sort/filter)
    # ws.protection.sheet = True
    # ws.protection.enable()
    
    print("✨ Applied professional Excel formatting with enhanced visual hierarchy!")

if __name__ == "__main__":
    # Set paths
    input_dir = Path("batch_results_20251004_010212")
    output_path = Path("Batch_Results_Analysis_Complete.xlsx")
    human_csv_path = Path("data/processed/human_eval_scores.csv")
    
    # Process the results
    process_batch_results(input_dir, output_path, human_csv_path)