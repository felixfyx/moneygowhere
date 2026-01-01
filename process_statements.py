#!/usr/bin/env python3
"""
Master Script - Process Bank Statements
Runs all three steps: Extract → Categorize → Analyze
"""

import sys
import subprocess
from pathlib import Path


def run_script(script_name, args, description):
    """Run a Python script with arguments"""
    print("\n" + "=" * 70)
    print(f"STEP: {description}")
    print("=" * 70)

    cmd = ['python3', script_name] + args
    result = subprocess.run(cmd, capture_output=False, text=True)

    if result.returncode != 0:
        print(f"\n⚠ Error running {script_name}")
        return False

    return True


def main(month=None, year=2025):
    """Run the complete processing pipeline"""

    # Get the base directory
    base_dir = Path(__file__).parent

    # Prepare arguments
    if month:
        args = [month, str(year)]
        period = f"{month} {year}"
    else:
        args = []
        period = "default period"

    print("=" * 70)
    print("💰 MONEYGOWHERE - Bank Statement Processing Pipeline")
    print("=" * 70)
    print(f"\nProcessing statements for: {period}\n")

    # Step 1: Extract transactions from PDFs
    if not run_script(
        str(base_dir / 'extract_transactions.py'),
        args,
        "Extracting transactions from PDF statements"
    ):
        print("\n❌ Pipeline failed at extraction step")
        return False

    # Step 1.5: Integrate with transaction history
    if month:
        print("\n" + "=" * 70)
        print(f"STEP: Integrating with transaction history data")
        print("=" * 70)

        cmd = ['python3', str(base_dir / 'integrate_transaction_history.py')] + args
        result = subprocess.run(cmd, capture_output=False, text=True)

        if result.returncode != 0:
            print("\n⚠️  Warning: Could not integrate transaction history")
            print("     Continuing with PDF statements only...")
            # Don't fail the pipeline - continue with what we have

    # Step 2: Categorize merchants
    print("\n" + "=" * 70)
    print(f"STEP: Categorizing transactions using merchant mappings")
    print("=" * 70)

    cmd = ['python3', str(base_dir / 'categorize_merchants.py')] + args
    result = subprocess.run(cmd, capture_output=False, text=True)

    if result.returncode == 2:
        # Exit code 2 means uncategorized merchants were found
        print("\n" + "=" * 70)
        print("⚠️  PIPELINE PAUSED - UNCATEGORIZED MERCHANTS FOUND")
        print("=" * 70)
        print("\nPlease:")
        print("  1. Open merchant_mappings.csv")
        print("  2. Find merchants with 'TODO: Categorize this merchant'")
        print("  3. Fill in the category and subcategory columns")
        print("  4. Re-run this script to continue")
        return False
    elif result.returncode != 0:
        print("\n❌ Pipeline failed at categorization step")
        return False

    # Step 3: Analyze spending
    if not run_script(
        str(base_dir / 'analyze_spending.py'),
        args,
        "Analyzing spending patterns (Kakeibo method)"
    ):
        print("\n❌ Pipeline failed at analysis step")
        return False

    # Success!
    print("\n" + "=" * 70)
    print("✅ PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 70)
    print(f"\nAll steps completed for {period}")

    if month:
        print(f"\n📁 Output files generated:")
        print(f"  • csv_outputs/transactions_{month}{year}_raw.csv")
        print(f"  • csv_outputs/transactions_{month}{year}_categorized.csv")
        print(f"  • Results/Result_{month}{year}.txt")
        print(f"\n📊 View your financial analysis in Results/Result_{month}{year}.txt")

    return True


if __name__ == '__main__':
    # Check if command-line arguments are provided
    if len(sys.argv) >= 2:
        month = sys.argv[1]
        year = int(sys.argv[2]) if len(sys.argv) >= 3 else 2025
        success = main(month, year)
    else:
        print("Usage: python3 process_statements.py <month> [year]")
        print("Example: python3 process_statements.py Jan 2025")
        print("\nThis will run all three steps:")
        print("  1. Extract transactions from PDF statements")
        print("  2. Categorize transactions using merchant mappings")
        print("  3. Analyze spending patterns (Kakeibo method)")
        sys.exit(1)

    sys.exit(0 if success else 1)
