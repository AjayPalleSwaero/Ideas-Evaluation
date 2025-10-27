"""
Text Cleaning Utilities for SIM-AI Project
Modular functions for cleaning text before LLM processing
"""

import pandas as pd
import unicodedata
import re
from typing import Union


def clean_text(text: Union[str, object]) -> Union[str, object]:
    """
    Clean a single text input without changing meaning.
    
    Args:
        text: Input text (string, NaN, or other types)
        
    Returns:
        Cleaned text string or original value if NaN
    """
    if pd.isna(text):
        return text
    
    s = str(text)
    
    # Normalize unicode (quotes, accents, etc.)
    s = unicodedata.normalize("NFKC", s)
    
    # Remove zero-width characters and special spacing chars
    s = re.sub(r'[\u200b-\u200f\u2028-\u202f\u205f-\u206f\ufeff]', '', s)
    
    # Collapse multiple whitespace to single space
    s = re.sub(r"\s+", " ", s)
    
    return s.strip()


def apply_cleaning_to_columns(df: pd.DataFrame, columns: list) -> pd.DataFrame:
    """
    Apply text cleaning to specified columns in dataframe.
    
    Args:
        df: Input dataframe
        columns: List of column names to clean
        
    Returns:
        Dataframe with cleaned columns
    """
    df_cleaned = df.copy()
    
    for col in columns:
        if col in df_cleaned.columns:
            df_cleaned[col] = df_cleaned[col].apply(clean_text)
            print(f"Cleaned column: {col}")
        else:
            print(f"Warning: Column '{col}' not found in dataframe")
    
    return df_cleaned


if __name__ == "__main__":
    # Test the function
    test_text = "This is a   test with   multiple   spaces and unicode quotes ""
    cleaned = clean_text(test_text)
    print(f"Original: {repr(test_text)}")
    print(f"Cleaned: {repr(cleaned)}")
    
    # Test with dataframe
    test_df = pd.DataFrame({
        'Problem': ['Problem   with   spaces', 'Another problem'],
        'Solution': ['Solution  text', 'Another solution']
    })
    
    cleaned_df = apply_cleaning_to_columns(test_df, ['Problem', 'Solution'])
    print("\nOriginal DataFrame:")
    print(test_df)
    print("\nCleaned DataFrame:")
    print(cleaned_df)