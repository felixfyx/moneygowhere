#!/usr/bin/env python3
"""
Transaction History Integration
Merges transaction history data with monthly statements for complete financial analysis
"""

import pandas as pd
import sys
from pathlib import Path
from datetime import datetime


def convert_transaction_history_to_statement_format(history_csv, output_csv, month=None, year=None):
    """
    Convert transaction history CSV to the same format as monthly statements

    Transaction history format:
    - date, merchant, amount, source, type, source_file, code, raw_description, is_internal_transfer

    Statement format:
    - date, merchant, amount, source, type, source_file

    Args:
        history_csv: Path to transaction_history_all.csv
        output_csv: Path to output CSV file
        month: Optional month name (e.g., 'Jul') to filter
        year: Optional year (e.g., 2025) to filter
    """

    if not Path(history_csv).exists():
        print(f"⚠️  Transaction history file not found: {history_csv}")
        return False

    # Load transaction history
    df = pd.read_csv(history_csv)
    print(f"📊 Loaded {len(df)} transactions from transaction history")

    # Filter by month/year if specified
    if month and year:
        # Parse dates
        df['date_parsed'] = pd.to_datetime(df['date'], format='%d %b %Y')

        # Map month name to number
        month_map = {
            'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
            'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12,
            'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
            'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
        }

        target_month = month_map.get(month, None)
        if target_month is None:
            print(f"⚠️  Invalid month: {month}")
            return False

        # Filter by month and year
        df = df[(df['date_parsed'].dt.month == target_month) &
                (df['date_parsed'].dt.year == year)]

        print(f"   Filtered to {len(df)} transactions for {month} {year}")

        if len(df) == 0:
            print(f"⚠️  No transactions found for {month} {year}")
            return False

    # Convert to statement format
    # Keep only the columns that match the statement format
    statement_df = pd.DataFrame({
        'date': df['date'],
        'merchant': df['merchant'],
        'amount': df['amount'],
        'source': df['source'],
        'type': df['type'],
        'source_file': df['source_file']
    })

    # Save to CSV
    output_file = Path(output_csv)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    statement_df.to_csv(output_file, index=False)

    print(f"✓ Saved {len(statement_df)} transactions to {output_file.name}")

    # Show summary
    credits = statement_df[statement_df['type'] == 'credit']
    debits = statement_df[statement_df['type'] == 'debit']
    transfers = statement_df[statement_df['type'] == 'transfer']

    print(f"\n  Summary:")
    print(f"    Credits: {len(credits)} transactions, ${credits['amount'].sum():,.2f}")
    print(f"    Debits: {len(debits)} transactions, ${debits['amount'].sum():,.2f}")
    print(f"    Transfers: {len(transfers)} transactions, ${transfers['amount'].sum():,.2f}")

    return True


def merge_with_monthly_statements(history_csv, monthly_csv, output_csv):
    """
    Merge transaction history with monthly statement data
    Removes duplicates and creates a comprehensive dataset

    Args:
        history_csv: Path to converted transaction history CSV
        monthly_csv: Path to monthly statement CSV
        output_csv: Path to output merged CSV
    """

    # Load both files
    history_df = None
    monthly_df = None

    if Path(history_csv).exists():
        history_df = pd.read_csv(history_csv)
        print(f"📊 Loaded {len(history_df)} transactions from transaction history")

    if Path(monthly_csv).exists():
        monthly_df = pd.read_csv(monthly_csv)
        print(f"📊 Loaded {len(monthly_df)} transactions from monthly statements")

    # If only one exists, use that one
    if history_df is None and monthly_df is None:
        print("⚠️  No data files found")
        return False
    elif history_df is None:
        merged_df = monthly_df
        print("ℹ️  Using only monthly statements (no transaction history)")
    elif monthly_df is None:
        merged_df = history_df
        print("ℹ️  Using only transaction history (no monthly statements)")
    else:
        # Merge both datasets
        # Concatenate
        merged_df = pd.concat([history_df, monthly_df], ignore_index=True)

        # Remove duplicates based on date, merchant, and amount
        # (same transaction might appear in both sources)
        initial_count = len(merged_df)
        merged_df = merged_df.drop_duplicates(subset=['date', 'merchant', 'amount'], keep='first')
        duplicates_removed = initial_count - len(merged_df)

        print(f"✓ Merged datasets: {len(merged_df)} transactions ({duplicates_removed} duplicates removed)")

    # Sort by date
    merged_df['date_parsed'] = pd.to_datetime(merged_df['date'], format='%d %b %Y')
    merged_df = merged_df.sort_values('date_parsed')
    merged_df = merged_df.drop('date_parsed', axis=1)

    # Save merged data
    output_file = Path(output_csv)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    merged_df.to_csv(output_file, index=False)

    print(f"✓ Saved {len(merged_df)} merged transactions to {output_file.name}")

    return True


def main():
    """Main function"""

    # Parse arguments
    if len(sys.argv) < 2:
        print("Usage: python3 integrate_transaction_history.py <month> [year]")
        print("Example: python3 integrate_transaction_history.py Jul 2025")
        return 1

    month = sys.argv[1]
    year = int(sys.argv[2]) if len(sys.argv) > 2 else 2025

    # Get base directory
    base_dir = Path(__file__).parent

    # File paths
    history_all_csv = base_dir / 'csv_outputs' / 'transaction_history_all.csv'
    history_monthly_csv = base_dir / 'csv_outputs' / f'transaction_history_{month}{year}.csv'
    monthly_statements_csv = base_dir / 'csv_outputs' / f'transactions_{month}{year}_raw.csv'
    merged_output_csv = base_dir / 'csv_outputs' / f'transactions_{month}{year}_raw.csv'

    print("=" * 70)
    print("📊 TRANSACTION HISTORY INTEGRATION")
    print("=" * 70)
    print(f"\nProcessing: {month} {year}\n")

    # Step 1: Convert transaction history to statement format for the specific month
    print("Step 1: Extracting transactions from transaction history")
    print("-" * 70)

    if not convert_transaction_history_to_statement_format(
        history_all_csv,
        history_monthly_csv,
        month,
        year
    ):
        print("\n⚠️  Failed to convert transaction history")
        # Continue anyway - maybe monthly statements exist

    # Step 2: Check if monthly statements exist
    print("\n" + "=" * 70)
    print("Step 2: Checking for monthly statements from PDFs")
    print("-" * 70)

    if Path(monthly_statements_csv).exists():
        print(f"✓ Found monthly statements: {monthly_statements_csv.name}")

        # Merge with transaction history
        print("\n" + "=" * 70)
        print("Step 3: Merging transaction history with monthly statements")
        print("-" * 70)

        if not merge_with_monthly_statements(
            history_monthly_csv,
            monthly_statements_csv,
            merged_output_csv
        ):
            print("\n⚠️  Failed to merge datasets")
            return 1
    else:
        print(f"ℹ️  No monthly statements found: {monthly_statements_csv.name}")
        print(f"ℹ️  Using transaction history as the raw data source")

        # Copy transaction history to the expected location
        if Path(history_monthly_csv).exists():
            import shutil
            shutil.copy(history_monthly_csv, merged_output_csv)
            print(f"✓ Copied transaction history to {merged_output_csv.name}")

    print("\n" + "=" * 70)
    print("✅ INTEGRATION COMPLETE")
    print("=" * 70)
    print(f"\n📁 Output file: {merged_output_csv}")
    print("\nYou can now run:")
    print(f"  python3 categorize_merchants.py {month} {year}")
    print(f"  python3 analyze_spending.py {month} {year}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
