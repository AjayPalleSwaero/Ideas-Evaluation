"""
Strategic Sampling Script for SIM-AI Project
Creates representative samples from the combined L1-L2 dataset for model evaluation
"""

import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from utils.text_cleaning import apply_cleaning_to_columns

def stratified_sample_by_status(df: pd.DataFrame, 
                               status_column: str = 'Status',
                               accepted_samples: int = 50,
                               rejected_samples: int = 50) -> pd.DataFrame:
    """
    Create stratified sample based on acceptance status.
    
    Args:
        df: Input dataframe
        status_column: Column name containing accept/reject status
        accepted_samples: Number of accepted submissions to sample
        rejected_samples: Number of rejected submissions to sample
        
    Returns:
        Stratified sample dataframe
    """
    # Filter by status
    accepted = df[df[status_column].str.contains('Accept', case=False, na=False)]
    rejected = df[df[status_column].str.contains('Reject', case=False, na=False)]
    
    print(f"Available Accepted: {len(accepted)}")
    print(f"Available Rejected: {len(rejected)}")
    
    # Sample from each group
    accepted_sample = accepted.sample(n=min(accepted_samples, len(accepted)), random_state=42)
    rejected_sample = rejected.sample(n=min(rejected_samples, len(rejected)), random_state=42)
    
    # Combine samples
    sample_df = pd.concat([accepted_sample, rejected_sample], ignore_index=True)
    
    print(f"Sampled Accepted: {len(accepted_sample)}")
    print(f"Sampled Rejected: {len(rejected_sample)}")
    print(f"Total Sample Size: {len(sample_df)}")
    
    return sample_df

def language_proportional_sample(df: pd.DataFrame, 
                                language_column: str = 'Language',
                                total_samples: int = 100) -> pd.DataFrame:
    """
    Create sample maintaining language proportions.
    
    Args:
        df: Input dataframe
        language_column: Column containing language information
        total_samples: Total number of samples needed
        
    Returns:
        Language-proportional sample
    """
    if language_column not in df.columns:
        print(f"Warning: {language_column} column not found. Using random sampling.")
        return df.sample(n=min(total_samples, len(df)), random_state=42)
    
    # Calculate language proportions
    language_counts = df[language_column].value_counts()
    language_props = language_counts / len(df)
    
    print("Language Distribution:")
    for lang, prop in language_props.items():
        print(f"  {lang}: {prop:.2%} ({int(prop * total_samples)} samples)")
    
    # Sample proportionally from each language
    samples = []
    for language, proportion in language_props.items():
        lang_df = df[df[language_column] == language]
        sample_size = int(proportion * total_samples)
        if sample_size > 0:
            lang_sample = lang_df.sample(n=min(sample_size, len(lang_df)), random_state=42)
            samples.append(lang_sample)
    
    return pd.concat(samples, ignore_index=True)

def create_representative_sample(input_file: str = None, 
                               output_file: str = None,
                               sample_size: int = 100,
                               strategy: str = "language",
                               filter_accepted_only: bool = True) -> pd.DataFrame:
    """
    Create representative sample using specified strategy.
    
    Args:
        input_file: Path to input file (defaults to processed combined data)
        output_file: Path to save sample (defaults to samples directory)
        sample_size: Total sample size
        strategy: Sampling strategy ("stratified", "language", "random")
        
    Returns:
        Sample dataframe
    """
    # Define paths
    data_dir = Path(__file__).parent.parent / "data"
    processed_dir = data_dir / "processed"
    samples_dir = data_dir / "samples"
    samples_dir.mkdir(exist_ok=True)
    
    # Set default paths
    if input_file is None:
        input_file = processed_dir / "l1_l2_combined.xlsx"
    
    if output_file is None:
        output_file = samples_dir / f"sample_{strategy}_{sample_size}.xlsx"
    
    print(f"Loading data from: {input_file}")
    df = pd.read_excel(input_file)
    
    print(f"Original dataset size: {len(df)}")
    
    # Filter for accepted submissions only if requested
    if filter_accepted_only:
        # Look for status column (might be 'Status', 'L1 Status', etc.)
        status_cols = [col for col in df.columns if 'status' in col.lower()]
        if status_cols:
            status_col = status_cols[0]
            original_size = len(df)
            df = df[df[status_col].str.contains('Accept', case=False, na=False)]
            print(f"Filtered to accepted only: {len(df)} (from {original_size})")
        else:
            print("Warning: No status column found, using all data")
    
    # Apply sampling strategy
    if strategy == "stratified":
        # Assume equal split for accepted/rejected
        half_size = sample_size // 2
        sample_df = stratified_sample_by_status(df, 
                                              accepted_samples=half_size,
                                              rejected_samples=half_size)
    elif strategy == "language":
        sample_df = language_proportional_sample(df, total_samples=sample_size)
    elif strategy == "random":
        sample_df = df.sample(n=min(sample_size, len(df)), random_state=42)
        print(f"Random sample size: {len(sample_df)}")
    else:
        raise ValueError(f"Unknown strategy: {strategy}")
    
    # Clean text in sample
    print("Cleaning sample text...")
    sample_df = apply_cleaning_to_columns(sample_df, ['Problem', 'Solution'])
    
    # Save sample
    sample_df.to_excel(output_file, index=False)
    print(f"Sample saved to: {output_file}")
    
    return sample_df

if __name__ == "__main__":
    # Create language-proportional sample from accepted submissions only
    print("Creating language-proportional sample (accepted only)...")
    language_sample = create_representative_sample(
        sample_size=100,
        strategy="language",
        filter_accepted_only=True
    )
    
    # Random sample from accepted for comparison
    print("\nCreating random sample (accepted only)...")
    random_sample = create_representative_sample(
        sample_size=100,
        strategy="random",
        filter_accepted_only=True
    )