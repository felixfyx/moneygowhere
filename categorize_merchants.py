#!/usr/bin/env python3
"""
Merchant Categorization System
Uses a CSV file to map merchant names to categories
"""

import pandas as pd
import re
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
        
        results = df['merchant'].apply(self.categorize_merchant)
        
        df['category'] = [r[0] if r[0] else '' for r in results]
        df['subcategory'] = [r[1] if r[1] else '' for r in results]
        df['mapping_notes'] = [r[2] if r[2] else '' for r in results]
        
        # Count how many were categorized
        categorized = df['category'].notna() & (df['category'] != '')
        print(f"\n✓ Auto-categorized {categorized.sum()} out of {len(df)} transactions")
        print(f"  {len(df) - categorized.sum()} transactions need manual review")
        
        return df
    
    def get_uncategorized_merchants(self, transactions_df):
        """Get list of merchants that aren't in the mapping CSV"""
        df = self.categorize_transactions(transactions_df)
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


def main():
    """Demo of merchant categorization system"""
    
    # Paths
    mapping_csv = '/mnt/user-data/outputs/merchant_mappings.csv'
    transactions_csv = '/mnt/user-data/outputs/transactions_raw.csv'
    
    # Create categorizer
    categorizer = MerchantCategorizer(mapping_csv)
    
    # Load transactions
    if Path(transactions_csv).exists():
        df = pd.read_csv(transactions_csv)
        print(f"\n📊 Loaded {len(df)} transactions from {transactions_csv}")
        
        # Apply categorization
        categorized_df = categorizer.categorize_transactions(df)
        
        # Show uncategorized merchants
        uncategorized = categorizer.get_uncategorized_merchants(df)
        if uncategorized:
            print(f"\n⚠ Uncategorized merchants ({len(uncategorized)}):")
            for merchant in uncategorized[:20]:  # Show first 20
                print(f"  - {merchant}")
            if len(uncategorized) > 20:
                print(f"  ... and {len(uncategorized) - 20} more")
        
        # Save categorized transactions
        output_path = '/mnt/user-data/outputs/transactions_categorized.csv'
        categorized_df.to_csv(output_path, index=False)
        print(f"\n✓ Saved categorized transactions to {output_path}")
        
        return output_path
    else:
        print(f"\n⚠ No transactions file found at {transactions_csv}")
        print("  Run extract_transactions.py first")


if __name__ == '__main__':
    main()
