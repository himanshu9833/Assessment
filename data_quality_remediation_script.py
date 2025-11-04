"""
data_remediation.py
Created: Jan 2025
Purpose: Clean the news events dataset based on issues found in analysis
"""

import pandas as pd
import numpy as np
from datetime import datetime

# File paths
input_file = 'news_events_combined.csv'
output_file = 'news_events_cleaned.csv'
log_file = 'cleaning_log.csv'

print("Starting data cleaning process...")
print("="*70)

# Load the data
df = pd.read_csv(input_file, low_memory=False)
print(f"\nLoaded data: {len(df)} rows, {len(df.columns)} columns")

# Keep a copy for comparison
df_original = df.copy()

# Track what we change
changes = []

# ==============================================================================
# 1. Remove duplicate rows
# ==============================================================================
print("\n" + "="*70)
print("Step 1: Removing duplicates")
print("="*70)

before = len(df)
df.drop_duplicates(inplace=True)
after = len(df)
removed = before - after

print(f"Before: {before} rows")
print(f"After: {after} rows")
print(f"Removed: {removed} duplicate rows")

if removed > 0:
    changes.append({
        'step': 'remove_duplicates',
        'action': 'Dropped duplicate rows',
        'records_affected': removed,
        'timestamp': datetime.now()
    })

# ==============================================================================
# 2. Fix missing values
# ==============================================================================
print("\n" + "="*70)
print("Step 2: Handling missing values")
print("="*70)

# Check what's missing first
print("\nMissing values by column:")
for col in df.columns:
    missing = df[col].isna().sum()
    if missing > 0:
        pct = (missing/len(df))*100
        print(f"  {col}: {missing} ({pct:.1f}%)")

# Handle numeric columns - fill with median
numeric_cols = df.select_dtypes(include=[np.number]).columns
for col in numeric_cols:
    missing_before = df[col].isna().sum()
    if missing_before > 0:
        median_value = df[col].median()
        df[col].fillna(median_value, inplace=True)
        print(f"\nFilled {col} with median: {median_value}")
        changes.append({
            'step': 'fill_missing_numeric',
            'action': f'Filled {col} with median',
            'records_affected': missing_before,
            'timestamp': datetime.now()
        })

# Handle text columns
text_cols = df.select_dtypes(include=['object']).columns
for col in text_cols:
    missing_before = df[col].isna().sum()
    if missing_before > 0:
        # Skip ID columns - those need manual review
        if 'id' in col.lower():
            print(f"\nSkipping {col} - needs manual review")
            continue
        
        # Skip date columns
        if 'date' in col.lower() or 'time' in col.lower():
            print(f"\nSkipping {col} - date field")
            continue
        
        # For other text fields, use mode if available
        mode_val = df[col].mode()
        if len(mode_val) > 0:
            df[col].fillna(mode_val[0], inplace=True)
            print(f"\nFilled {col} with most common value: {mode_val[0]}")
        else:
            df[col].fillna('Unknown', inplace=True)
            print(f"\nFilled {col} with 'Unknown'")
        
        changes.append({
            'step': 'fill_missing_text',
            'action': f'Filled missing in {col}',
            'records_affected': missing_before,
            'timestamp': datetime.now()
        })

# ==============================================================================
# 3. Clean text fields
# ==============================================================================
print("\n" + "="*70)
print("Step 3: Cleaning text fields")
print("="*70)

for col in text_cols:
    # Remove extra whitespace
    before_strip = df[col].astype(str).str.len().sum()
    df[col] = df[col].astype(str).str.strip()
    after_strip = df[col].astype(str).str.len().sum()
    
    if before_strip != after_strip:
        print(f"Cleaned whitespace in {col}")
    
    # Convert empty strings to NaN
    empty_count = (df[col] == '').sum()
    if empty_count > 0:
        df[col].replace('', np.nan, inplace=True)
        print(f"Converted {empty_count} empty strings to NaN in {col}")
        changes.append({
            'step': 'clean_text',
            'action': f'Cleaned {col}',
            'records_affected': empty_count,
            'timestamp': datetime.now()
        })

# ==============================================================================
# 4. Fix data types
# ==============================================================================
print("\n" + "="*70)
print("Step 4: Converting data types")
print("="*70)

# Try to convert date columns
for col in df.columns:
    if 'date' in col.lower() or 'time' in col.lower():
        try:
            df[col] = pd.to_datetime(df[col], errors='coerce')
            print(f"Converted {col} to datetime")
            changes.append({
                'step': 'convert_types',
                'action': f'Converted {col} to datetime',
                'records_affected': 0,
                'timestamp': datetime.now()
            })
        except:
            print(f"Could not convert {col} to datetime")

# Try to convert numeric columns that are stored as text
for col in df.select_dtypes(include=['object']).columns:
    # Skip obvious text fields
    if col in ['title', 'description', 'text', 'content', 'name', 'url']:
        continue
    
    try:
        # Try converting to number
        temp = pd.to_numeric(df[col], errors='coerce')
        # If most values convert successfully, use it
        if temp.notna().sum() / len(df) > 0.7:
            df[col] = temp
            print(f"Converted {col} to numeric")
            changes.append({
                'step': 'convert_types',
                'action': f'Converted {col} to numeric',
                'records_affected': 0,
                'timestamp': datetime.now()
            })
    except:
        pass

# ==============================================================================
# 5. Handle outliers
# ==============================================================================
print("\n" + "="*70)
print("Step 5: Handling outliers")
print("="*70)

for col in df.select_dtypes(include=[np.number]).columns:
    # Calculate IQR
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1
    
    # Define bounds
    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR
    
    # Count outliers
    outliers = ((df[col] < lower) | (df[col] > upper)).sum()
    
    if outliers > 0:
        print(f"\n{col}:")
        print(f"  Found {outliers} outliers")
        print(f"  Expected range: [{lower:.2f}, {upper:.2f}]")
        print(f"  Actual range: [{df[col].min():.2f}, {df[col].max():.2f}]")
        
        # Cap the outliers
        df[col] = df[col].clip(lower=lower, upper=upper)
        print(f"  Capped outliers to acceptable range")
        
        changes.append({
            'step': 'handle_outliers',
            'action': f'Capped outliers in {col}',
            'records_affected': outliers,
            'timestamp': datetime.now()
        })

# ==============================================================================
# 6. Remove duplicate IDs
# ==============================================================================
print("\n" + "="*70)
print("Step 6: Checking for duplicate IDs")
print("="*70)

# Find ID columns
id_cols = [col for col in df.columns if 'id' in col.lower()]

for col in id_cols:
    dup_count = df[col].duplicated().sum()
    if dup_count > 0:
        print(f"\n{col} has {dup_count} duplicates")
        before_len = len(df)
        # Keep the first occurrence
        df.drop_duplicates(subset=[col], keep='first', inplace=True)
        after_len = len(df)
        print(f"Removed {before_len - after_len} rows with duplicate {col}")
        
        changes.append({
            'step': 'deduplicate_ids',
            'action': f'Removed duplicate {col}',
            'records_affected': before_len - after_len,
            'timestamp': datetime.now()
        })

# ==============================================================================
# 7. Standardize formats
# ==============================================================================
print("\n" + "="*70)
print("Step 7: Standardizing formats")
print("="*70)

# Convert categorical columns to lowercase
categorical_fields = ['category', 'type', 'status', 'source', 'country']
for col in categorical_fields:
    if col in df.columns and df[col].dtype == 'object':
        df[col] = df[col].str.lower()
        print(f"Standardized {col} to lowercase")
        changes.append({
            'step': 'standardize_format',
            'action': f'Converted {col} to lowercase',
            'records_affected': len(df),
            'timestamp': datetime.now()
        })

# ==============================================================================
# Summary
# ==============================================================================
print("\n" + "="*70)
print("CLEANING SUMMARY")
print("="*70)

print(f"\nOriginal dataset:")
print(f"  Rows: {len(df_original)}")
print(f"  Columns: {len(df_original.columns)}")
print(f"  Missing values: {df_original.isna().sum().sum()}")

print(f"\nCleaned dataset:")
print(f"  Rows: {len(df)}")
print(f"  Columns: {len(df.columns)}")
print(f"  Missing values: {df.isna().sum().sum()}")

print(f"\nChanges made:")
print(f"  Total changes: {len(changes)}")
print(f"  Rows removed: {len(df_original) - len(df)}")
print(f"  Missing values reduced by: {df_original.isna().sum().sum() - df.isna().sum().sum()}")

# ==============================================================================
# Save results
# ==============================================================================
print("\n" + "="*70)
print("Saving results...")
print("="*70)

# Save cleaned data
df.to_csv(output_file, index=False)
print(f"Saved cleaned data to: {output_file}")

# Save change log
if len(changes) > 0:
    log_df = pd.DataFrame(changes)
    log_df.to_csv(log_file, index=False)
    print(f"Saved cleaning log to: {log_file}")

# Create a summary file
summary = {
    'cleaning_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'original_rows': len(df_original),
    'cleaned_rows': len(df),
    'rows_removed': len(df_original) - len(df),
    'missing_before': int(df_original.isna().sum().sum()),
    'missing_after': int(df.isna().sum().sum()),
    'total_changes': len(changes)
}

import json
with open('cleaning_summary.json', 'w') as f:
    json.dump(summary, f, indent=2)
print(f"Saved summary to: cleaning_summary.json")

print("\n" + "="*70)
print("Data cleaning completed successfully!")
print("="*70)