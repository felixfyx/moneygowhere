#!/usr/bin/env python3
"""
Merchant Categorization System
Uses a CSV file to map merchant names to categories
"""

import pandas as pd
import re
import sys
from pathlib import Path


class MerchantCategorizer:
    def __init__(self, mapping_csv_path):
        """
        Initialize categorizer with a CSV file
        
        CSV format:
        merchant_pattern,category,subcategory,notes
        DON DON DONKI,Survival (Needs),Groceries,Japanese supermarket
        GRAB,Survival (Needs),Transport,Ride-hailing
        """
        self.mapping_csv_path = mapping_csv_path
        self.mappings = None
        self.load_mappings()
    
    def load_mappings(self):
        """Load merchant mappings from CSV"""
        if Path(self.mapping_csv_path).exists():
            self.mappings = pd.read_csv(self.mapping_csv_path)
            print(f"✓ Loaded {len(self.mappings)} merchant mappings from {self.mapping_csv_path}")
        else:
            print(f"⚠ Mapping file not found: {self.mapping_csv_path}")
            print("  Creating template...")
            self.create_template()
    
    def create_template(self):
        """Create a template merchant mapping CSV"""
        template_data = {
            'merchant_pattern': [
                'DON DON DONKI',
                'SHENG SIONG',
                'COLD STORAGE',
                'FAIRPRICE',
                'GRAB',
                'BUS/MRT',
                'SINGTEL',
                'STARBUCKS',
                'CHALLENGER',
            ],
            'category': [
                'Survival (Needs)',
                'Survival (Needs)',
                'Survival (Needs)',
                'Survival (Needs)',
                'Survival (Needs)',
                'Survival (Needs)',
                'Survival (Needs)',
                'Culture (Wants)',
                'Culture (Wants)',
            ],
            'subcategory': [
                'Groceries',
                'Groceries',
                'Groceries',
                'Groceries',
                'Transport',
                'Transport',
                'Utilities',
                'Dining Out',
                'Shopping',
            ],
            'notes': [
                'Japanese supermarket',
                'Local supermarket',
                'Supermarket',
                'Supermarket',
                'Ride-hailing',
                'Public transport',
                'Mobile/Internet',
                'Coffee shop',
                'Electronics',
            ]
        }
        
        self.mappings = pd.DataFrame(template_data)
        self.mappings.to_csv(self.mapping_csv_path, index=False)
        print(f"✓ Created template at {self.mapping_csv_path}")
        print("  Edit this file to add your own merchant mappings")
    
    def categorize_merchant(self, merchant_name):
        """
        Find category for a merchant
        Returns: (category, subcategory, notes) or (None, None, None) if not found
        """
        if self.mappings is None:
            return None, None, None
        
        merchant_upper = merchant_name.upper()
        
        # Try to find a match
        for _, row in self.mappings.iterrows():
            pattern = str(row['merchant_pattern']).upper()
            if pattern in merchant_upper:
                return row['category'], row['subcategory'], row.get('notes', '')
        
        return None, None, None
    
    def categorize_transactions(self, transactions_df):
        """
        Apply categorization to a dataframe of transactions
        Adds category, subcategory, mapping_notes columns
        """
        df = transactions_df.copy()

        # Mark transfers automatically
        if 'type' in df.columns:
            df['category'] = df.apply(
                lambda row: 'Transfer' if row['type'] == 'transfer' else '', axis=1
            )
            df['subcategory'] = df.apply(
                lambda row: 'Own Account' if row['type'] == 'transfer' else '', axis=1
            )
            df['mapping_notes'] = df.apply(
                lambda row: 'Internal transfer' if row['type'] == 'transfer' else '', axis=1
            )
        else:
            df['category'] = ''
            df['subcategory'] = ''
            df['mapping_notes'] = ''

        # Only categorize non-transfer transactions using merchant mappings
        for idx, row in df.iterrows():
            if row.get('type') == 'transfer':
                continue  # Skip transfers, already categorized

            category, subcategory, notes = self.categorize_merchant(row['merchant'])
            if category:
                df.at[idx, 'category'] = category
                df.at[idx, 'subcategory'] = subcategory
                df.at[idx, 'mapping_notes'] = notes

        # Count how many were categorized (excluding transfers)
        non_transfers = df[df.get('type', '') != 'transfer']
        categorized = (non_transfers['category'].notna() &
                      (non_transfers['category'] != '') &
                      (non_transfers['category'] != 'Transfer'))

        if 'type' in df.columns:
            transfers = df[df['type'] == 'transfer']
            print(f"\n✓ Auto-categorized {categorized.sum()} out of {len(non_transfers)} transactions")
            print(f"  Marked {len(transfers)} internal transfers")
            print(f"  {len(non_transfers) - categorized.sum()} transactions need manual review")
        else:
            print(f"\n✓ Auto-categorized {categorized.sum()} out of {len(df)} transactions")
            print(f"  {len(df) - categorized.sum()} transactions need manual review")

        return df
    
    def get_uncategorized_merchants(self, transactions_df):
        """Get list of merchants that aren't in the mapping CSV"""
        df = self.categorize_transactions(transactions_df)
        # Exclude transfers from uncategorized list
        if 'type' in df.columns:
            df = df[df['type'] != 'transfer']
        uncategorized = df[df['category'] == '']['merchant'].unique()
        return sorted(uncategorized)
    
    def add_merchant_mapping(self, merchant_pattern, category, subcategory, notes=''):
        """Add a new merchant mapping to the CSV"""
        new_row = pd.DataFrame([{
            'merchant_pattern': merchant_pattern,
            'category': category,
            'subcategory': subcategory,
            'notes': notes
        }])

        self.mappings = pd.concat([self.mappings, new_row], ignore_index=True)
        self.mappings.to_csv(self.mapping_csv_path, index=False)
        print(f"✓ Added mapping: {merchant_pattern} → {category}/{subcategory}")

    def auto_add_uncategorized_merchants(self, transactions_df):
        """
        Automatically add all uncategorized merchants to the mapping CSV
        with empty category/subcategory for manual filling later

        Returns: number of uncategorized merchants added
        """
        uncategorized = self.get_uncategorized_merchants(transactions_df)

        if not uncategorized:
            print("\n✓ All merchants are already categorized!")
            return 0

        print(f"\n📝 Adding {len(uncategorized)} uncategorized merchants to mappings file...")

        added_count = 0
        for merchant in uncategorized:
            # Add with empty category/subcategory for user to fill in
            new_row = pd.DataFrame([{
                'merchant_pattern': merchant,
                'category': '',
                'subcategory': '',
                'notes': 'TODO: Categorize this merchant'
            }])

            self.mappings = pd.concat([self.mappings, new_row], ignore_index=True)
            print(f"  + {merchant}")
            added_count += 1

        # Save to CSV
        self.mappings.to_csv(self.mapping_csv_path, index=False)
        print(f"\n⚠️  Found {added_count} uncategorized merchants!")
        print(f"  Added them to {self.mapping_csv_path}")
        print(f"  Please categorize these merchants before running analysis")

        return added_count


def main(month=None, year=2025):
    """Demo of merchant categorization system"""

    # Get the base directory
    base_dir = Path(__file__).parent

    # Paths
    mapping_csv = base_dir / 'merchant_mappings.csv'

    if month:
        transactions_csv = base_dir / 'csv_outputs' / f'transactions_{month}{year}_raw.csv'
        output_csv = base_dir / 'csv_outputs' / f'transactions_{month}{year}_categorized.csv'
    else:
        transactions_csv = base_dir / 'csv_outputs' / 'transactions_raw.csv'
        output_csv = base_dir / 'csv_outputs' / 'transactions_categorized.csv'

    # Create categorizer
    categorizer = MerchantCategorizer(mapping_csv)

    # Load transactions
    if Path(transactions_csv).exists():
        df = pd.read_csv(transactions_csv)
        print(f"\n📊 Loaded {len(df)} transactions from {transactions_csv.name}")

        # Show transaction type breakdown
        if 'type' in df.columns:
            credits = df[df['type'] == 'credit']
            debits = df[df['type'] == 'debit']
            print(f"  Income (credits): {len(credits)} transactions")
            print(f"  Expenses (debits): {len(debits)} transactions")

        # Apply categorization
        categorized_df = categorizer.categorize_transactions(df)

        # Auto-add uncategorized merchants to the mapping file
        uncategorized_count = categorizer.auto_add_uncategorized_merchants(df)

        if uncategorized_count > 0:
            # Save categorized transactions even with uncategorized merchants
            categorized_df.to_csv(output_csv, index=False)
            print(f"\n✓ Saved categorized transactions to {output_csv}")
            # Return special exit code to indicate uncategorized merchants found
            return None  # Will trigger sys.exit(2) below

        # Reload mappings and re-categorize after adding new merchants
        categorizer.load_mappings()
        categorized_df = categorizer.categorize_transactions(df)

        # Save categorized transactions
        categorized_df.to_csv(output_csv, index=False)
        print(f"\n✓ Saved categorized transactions to {output_csv}")

        return output_csv
    else:
        print(f"\n⚠ No transactions file found at {transactions_csv}")
        print("  Run extract_transactions.py first")
        return False


if __name__ == '__main__':
    # Check if command-line arguments are provided
    if len(sys.argv) >= 2:
        month = sys.argv[1]
        year = int(sys.argv[2]) if len(sys.argv) >= 3 else 2025
        result = main(month, year)
    else:
        # Run without month/year specification
        result = main()

    # Exit with code 2 if uncategorized merchants were found
    if result is None:
        sys.exit(2)
    elif result is False:
        sys.exit(1)
    else:
        sys.exit(0)
