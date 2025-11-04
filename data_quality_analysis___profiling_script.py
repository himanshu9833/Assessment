"""
data_quality_analysis.py
Author: Data Analytics Team
Date: 2025-01-15
Description: Comprehensive data quality profiling and analysis for news events dataset
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Load the dataset
print("Loading dataset...")
df = pd.read_csv('news_events_combined.csv', low_memory=False)
print(f"Dataset loaded successfully. Shape: {df.shape}")

# Initialize results dictionary
results = {}

# ==============================================================================
# BASIC PROFILING
# ==============================================================================
print("\n" + "="*80)
print("BASIC DATA PROFILING")
print("="*80)

basic_stats = {
    'total_rows': len(df),
    'total_columns': len(df.columns),
    'memory_usage_mb': round(df.memory_usage(deep=True).sum() / (1024*1024), 2),
    'duplicate_rows': df.duplicated().sum()
}

print(f"\nTotal Rows: {basic_stats['total_rows']:,}")
print(f"Total Columns: {basic_stats['total_columns']}")
print(f"Memory Usage: {basic_stats['memory_usage_mb']} MB")
print(f"Duplicate Rows: {basic_stats['duplicate_rows']:,}")

results['basic_stats'] = basic_stats

# Column-level profiling
print("\n" + "-"*80)
print("COLUMN-LEVEL ANALYSIS")
print("-"*80)

column_stats = {}
for col in df.columns:
    missing_count = df[col].isna().sum()
    missing_pct = (missing_count / len(df)) * 100
    unique_count = df[col].nunique()
    
    col_info = {
        'dtype': str(df[col].dtype),
        'missing_count': int(missing_count),
        'missing_percentage': round(missing_pct, 2),
        'unique_count': int(unique_count),
        'unique_percentage': round((unique_count / len(df)) * 100, 2)
    }
    
    # Get top values for non-numeric columns
    if df[col].dtype == 'object':
        try:
            top_values = df[col].value_counts().head(5).to_dict()
            col_info['top_values'] = {str(k): int(v) for k, v in top_values.items()}
        except:
            pass
    
    # Get numeric stats
    if df[col].dtype in ['int64', 'float64']:
        col_info['min'] = float(df[col].min()) if not pd.isna(df[col].min()) else None
        col_info['max'] = float(df[col].max()) if not pd.isna(df[col].max()) else None
        col_info['mean'] = round(float(df[col].mean()), 2) if not pd.isna(df[col].mean()) else None
        col_info['median'] = float(df[col].median()) if not pd.isna(df[col].median()) else None
    
    column_stats[col] = col_info
    
    # Print summary
    print(f"\n{col}:")
    print(f"  Type: {col_info['dtype']}")
    print(f"  Missing: {col_info['missing_count']:,} ({col_info['missing_percentage']}%)")
    print(f"  Unique: {col_info['unique_count']:,} ({col_info['unique_percentage']}%)")

results['column_stats'] = column_stats

# ==============================================================================
# DIMENSION 1: COMPLETENESS
# ==============================================================================
print("\n" + "="*80)
print("DIMENSION 1: COMPLETENESS ANALYSIS")
print("="*80)

total_cells = df.shape[0] * df.shape[1]
missing_cells = df.isna().sum().sum()
overall_completeness = round(((total_cells - missing_cells) / total_cells) * 100, 2)

print(f"\nOverall Completeness: {overall_completeness}%")
print(f"Total Cells: {total_cells:,}")
print(f"Missing Cells: {missing_cells:,}")

# Find columns with low completeness
print("\nColumns with Missing Data:")
completeness_issues = []
for col in df.columns:
    missing = df[col].isna().sum()
    if missing > 0:
        pct = round((missing / len(df)) * 100, 2)
        status = "CRITICAL" if pct > 10 else "WARNING" if pct > 5 else "OK"
        print(f"  {col}: {missing:,} missing ({pct}%) - {status}")
        
        if pct > 5:
            completeness_issues.append({
                'column': col,
                'missing_count': int(missing),
                'percentage': pct,
                'severity': status
            })

results['completeness'] = {
    'overall_score': overall_completeness,
    'issues': completeness_issues
}

# ==============================================================================
# DIMENSION 2: UNIQUENESS
# ==============================================================================
print("\n" + "="*80)
print("DIMENSION 2: UNIQUENESS ANALYSIS")
print("="*80)

# Check duplicate rows
duplicate_rows = df.duplicated().sum()
duplicate_pct = round((duplicate_rows / len(df)) * 100, 2)

print(f"\nDuplicate Rows: {duplicate_rows:,} ({duplicate_pct}%)")

uniqueness_issues = []
if duplicate_rows > 0:
    uniqueness_issues.append({
        'issue_type': 'duplicate_rows',
        'count': int(duplicate_rows),
        'percentage': duplicate_pct
    })

# Check ID columns for duplicates
print("\nChecking ID Columns:")
id_columns = [col for col in df.columns if 'id' in col.lower()]

for col in id_columns:
    unique_count = df[col].nunique()
    total_count = df[col].notna().sum()
    duplicates = total_count - unique_count
    
    if duplicates > 0:
        dup_pct = round((duplicates / total_count) * 100, 2)
        print(f"  {col}: {duplicates:,} duplicates ({dup_pct}%)")
        uniqueness_issues.append({
            'issue_type': 'duplicate_ids',
            'column': col,
            'count': int(duplicates),
            'percentage': dup_pct
        })
    else:
        print(f"  {col}: No duplicates (100% unique)")

results['uniqueness'] = {
    'duplicate_rows': int(duplicate_rows),
    'duplicate_percentage': duplicate_pct,
    'issues': uniqueness_issues
}

# ==============================================================================
# DIMENSION 3: VALIDITY
# ==============================================================================
print("\n" + "="*80)
print("DIMENSION 3: VALIDITY ANALYSIS")
print("="*80)

validity_issues = []

# Check date columns
print("\nValidating Date Columns:")
date_columns = [col for col in df.columns if 'date' in col.lower() or 'time' in col.lower()]

for col in date_columns:
    if col in df.columns:
        try:
            parsed_dates = pd.to_datetime(df[col], errors='coerce')
            invalid_count = parsed_dates.isna().sum() - df[col].isna().sum()
            
            if invalid_count > 0:
                invalid_pct = round((invalid_count / df[col].notna().sum()) * 100, 2)
                print(f"  {col}: {invalid_count:,} invalid formats ({invalid_pct}%)")
                validity_issues.append({
                    'column': col,
                    'issue': 'invalid_date_format',
                    'count': int(invalid_count),
                    'percentage': invalid_pct
                })
            else:
                print(f"  {col}: All dates valid")
        except:
            print(f"  {col}: Could not validate")

# Check URL columns
print("\nValidating URL Columns:")
url_columns = [col for col in df.columns if 'url' in col.lower() or 'link' in col.lower()]

for col in url_columns:
    if col in df.columns and df[col].dtype == 'object':
        valid_urls = df[col].astype(str).str.match(r'^https?://').sum()
        non_null = df[col].notna().sum()
        invalid_urls = non_null - valid_urls
        
        if invalid_urls > 0:
            invalid_pct = round((invalid_urls / non_null) * 100, 2)
            print(f"  {col}: {invalid_urls:,} invalid URLs ({invalid_pct}%)")
            validity_issues.append({
                'column': col,
                'issue': 'invalid_url_format',
                'count': int(invalid_urls),
                'percentage': invalid_pct
            })
        else:
            print(f"  {col}: All URLs valid")

# Check for empty strings
print("\nChecking for Empty Strings:")
empty_string_cols = []
for col in df.columns:
    if df[col].dtype == 'object':
        empty_count = (df[col] == '').sum()
        if empty_count > 0:
            empty_pct = round((empty_count / len(df)) * 100, 2)
            print(f"  {col}: {empty_count:,} empty strings ({empty_pct}%)")
            empty_string_cols.append(col)
            validity_issues.append({
                'column': col,
                'issue': 'empty_strings',
                'count': int(empty_count),
                'percentage': empty_pct
            })

results['validity'] = {
    'issues': validity_issues,
    'total_issues': len(validity_issues)
}

# ==============================================================================
# DIMENSION 4: CONSISTENCY
# ==============================================================================
print("\n" + "="*80)
print("DIMENSION 4: CONSISTENCY ANALYSIS")
print("="*80)

consistency_issues = []

# Check for case inconsistencies in text columns
print("\nChecking Case Consistency:")
for col in df.columns:
    if df[col].dtype == 'object':
        non_null = df[col].dropna()
        if len(non_null) > 0:
            unique_values = set(non_null.astype(str))
            lower_values = set(non_null.astype(str).str.lower())
            
            if len(unique_values) > len(lower_values):
                case_issues = len(unique_values) - len(lower_values)
                print(f"  {col}: {case_issues} case inconsistencies found")
                consistency_issues.append({
                    'column': col,
                    'issue': 'case_inconsistency',
                    'count': case_issues
                })

# Check whitespace issues
print("\nChecking Whitespace Issues:")
for col in df.columns:
    if df[col].dtype == 'object':
        has_whitespace = df[col].astype(str).str.strip() != df[col].astype(str)
        whitespace_count = has_whitespace.sum()
        
        if whitespace_count > 0:
            ws_pct = round((whitespace_count / df[col].notna().sum()) * 100, 2)
            print(f"  {col}: {whitespace_count:,} values with leading/trailing whitespace ({ws_pct}%)")
            consistency_issues.append({
                'column': col,
                'issue': 'whitespace',
                'count': int(whitespace_count),
                'percentage': ws_pct
            })

results['consistency'] = {
    'issues': consistency_issues,
    'total_issues': len(consistency_issues)
}

# ==============================================================================
# DIMENSION 5: ACCURACY
# ==============================================================================
print("\n" + "="*80)
print("DIMENSION 5: ACCURACY ANALYSIS")
print("="*80)

accuracy_issues = []

# Outlier detection for numeric columns
print("\nOutlier Detection (IQR Method):")
numeric_cols = df.select_dtypes(include=[np.number]).columns

for col in numeric_cols:
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1
    
    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR
    
    outliers = ((df[col] < lower_bound) | (df[col] > upper_bound)).sum()
    
    if outliers > 0:
        outlier_pct = round((outliers / df[col].notna().sum()) * 100, 2)
        print(f"  {col}: {outliers:,} outliers detected ({outlier_pct}%)")
        print(f"    Range: [{lower_bound:.2f}, {upper_bound:.2f}]")
        print(f"    Actual Range: [{df[col].min():.2f}, {df[col].max():.2f}]")
        
        accuracy_issues.append({
            'column': col,
            'issue': 'outliers',
            'count': int(outliers),
            'percentage': outlier_pct,
            'expected_range': [float(lower_bound), float(upper_bound)]
        })

# Check for negative values where they shouldn't be
print("\nChecking for Negative Values:")
for col in numeric_cols:
    if 'count' in col.lower() or 'id' in col.lower():
        negative_count = (df[col] < 0).sum()
        if negative_count > 0:
            print(f"  {col}: {negative_count:,} negative values (unexpected)")
            accuracy_issues.append({
                'column': col,
                'issue': 'negative_values',
                'count': int(negative_count)
            })

results['accuracy'] = {
    'issues': accuracy_issues,
    'total_issues': len(accuracy_issues)
}

# ==============================================================================
# SUMMARY REPORT
# ==============================================================================
print("\n" + "="*80)
print("DATA QUALITY SUMMARY")
print("="*80)

total_issues = (len(completeness_issues) + len(uniqueness_issues) + 
                len(validity_issues) + len(consistency_issues) + len(accuracy_issues))

print(f"\nTotal Issues Found: {total_issues}")
print(f"\nIssues by Dimension:")
print(f"  Completeness: {len(completeness_issues)}")
print(f"  Uniqueness: {len(uniqueness_issues)}")
print(f"  Validity: {len(validity_issues)}")
print(f"  Consistency: {len(consistency_issues)}")
print(f"  Accuracy: {len(accuracy_issues)}")

# Calculate overall DQ score
# Simple weighted scoring
completeness_score = overall_completeness
uniqueness_score = 100 - duplicate_pct
validity_score = 100 - (len(validity_issues) / len(df.columns) * 100)
consistency_score = 100 - (len(consistency_issues) / len(df.columns) * 100)
accuracy_score = 100 - (len(accuracy_issues) / len(numeric_cols) * 100) if len(numeric_cols) > 0 else 100

overall_dq_score = round((completeness_score + uniqueness_score + validity_score + 
                         consistency_score + accuracy_score) / 5, 2)

print(f"\n" + "="*80)
print("DATA QUALITY SCORES")
print("="*80)
print(f"Completeness Score: {completeness_score:.2f}%")
print(f"Uniqueness Score: {uniqueness_score:.2f}%")
print(f"Validity Score: {validity_score:.2f}%")
print(f"Consistency Score: {consistency_score:.2f}%")
print(f"Accuracy Score: {accuracy_score:.2f}%")
print(f"\nOVERALL DATA QUALITY SCORE: {overall_dq_score:.2f}%")

results['summary'] = {
    'total_issues': total_issues,
    'completeness_score': round(completeness_score, 2),
    'uniqueness_score': round(uniqueness_score, 2),
    'validity_score': round(validity_score, 2),
    'consistency_score': round(consistency_score, 2),
    'accuracy_score': round(accuracy_score, 2),
    'overall_dq_score': overall_dq_score
}

# Export results
output_file = 'dq_analysis_results.json'
with open(output_file, 'w') as f:
    json.dump(results, f, indent=2)

print(f"\n✓ Analysis complete. Results exported to {output_file}")
print("="*80)