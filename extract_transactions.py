#!/usr/bin/env python3
"""
POSB/DBS Statement Parser - Extract Only
Extracts transactions from PDF statements without categorization
"""

import pdfplumber
import pandas as pd
import re
from datetime import datetime
from pathlib import Path


class StatementParser:
    def __init__(self):
        self.transactions = []
        
    def parse_credit_card(self, pdf_path):
        """Parse DBS Credit Card statement"""
        transactions = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                lines = text.split('\n')
                
                for line in lines:
                    # Match pattern: DATE MERCHANT NAME AMOUNT [CR]
                    # Example: "14 DEC UNIQLO SUNTEC CITY 99.90"
                    # Example credit: "18 DEC BONUS REWARDS - SHOPPING 48.15 CR"
                    match = re.match(r'(\d{2}\s+[A-Z]{3})\s+(.+?)\s+(\d+\.\d{2})(\s+CR)?$', line)
                    if match:
                        date_str, merchant, amount, is_credit = match.groups()
                        # Determine year (if Dec and we're in Jan, it's previous year)
                        month = date_str.split()[1]
                        current_month = datetime.now().month
                        year = datetime.now().year
                        if month == 'DEC' and current_month <= 2:
                            year -= 1
                        
                        # If it has 'CR' suffix, it's a credit (money IN), make it negative
                        amount_value = float(amount)
                        if is_credit:
                            amount_value = -amount_value
                        
                        transactions.append({
                            'date': f"{date_str} {year}",
                            'merchant': merchant.strip(),
                            'amount': amount_value,
                            'source': 'credit_card',
                            'type': 'credit' if is_credit else 'debit'
                        })
        return transactions
    
    def parse_debit_card(self, pdf_path):
        """Parse POSB Debit Card statement"""
        transactions = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                lines = text.split('\n')
                
                for line in lines:
                    # Match pattern: DATE MERCHANT LOCATION DATE AMOUNT
                    # Example: "10 Dec DON DON DONKI-CLARKE Q SINGAPORE SGP 06 DEC $ 34.30"
                    match = re.match(r'(\d{2}\s+\w{3})\s+(.+?)\s+(?:SINGAPORE\s+)?SGP\s+\d{2}\s+\w{3}\s+\$?\s*(\d+\.\d{2})', line)
                    if match:
                        date_str, merchant, amount = match.groups()
                        year = datetime.now().year
                        
                        transactions.append({
                            'date': f"{date_str} {year}",
                            'merchant': merchant.strip(),
                            'amount': float(amount),
                            'source': 'debit_card',
                            'type': 'debit'  # All debit card transactions are debits
                        })
        return transactions
    
    def parse_deposit_account(self, pdf_path):
        """Parse DBS Multiplier/Savings Account statement"""
        transactions = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                lines = text.split('\n')
                
                for line in lines:
                    # Skip deposits (salary, transfers in, interest)
                    if any(x in line for x in ['GIRO Salary', 'Interest Earned', 'Balance Brought', 'Balance Carried']):
                        continue
                    
                    # Match withdrawal transactions with amounts
                    # Pattern: DATE DESCRIPTION ... AMOUNT BALANCE
                    match = re.match(r'(\d{2}\s+\w{3})\s+(.+?)\s+(\d{1,3}(?:,\d{3})*\.\d{2})\s+\d', line)
                    if match:
                        date_str, description, amount = match.groups()
                        year = datetime.now().year
                        
                        # Clean up amount (remove commas)
                        amount = float(amount.replace(',', ''))
                        
                        # Extract merchant from description (take first part before colon or dash)
                        merchant = description.split(':')[0].split('-')[0].strip()
                        
                        # Skip if it's just generic transfer
                        if merchant in ['Advice Funds Transfer', 'Advice FAST Payment']:
                            # Try to extract actual recipient from next part
                            if ':' in description:
                                parts = description.split(':')
                                if len(parts) > 1:
                                    merchant = parts[1].strip()
                        
                        transactions.append({
                            'date': f"{date_str} {year}",
                            'merchant': merchant,
                            'amount': amount,
                            'source': 'bank_account',
                            'type': 'debit'  # All withdrawals are debits
                        })
        return transactions
    
    def parse_all_statements(self, credit_pdf=None, debit_pdf=None, deposit_pdf=None):
        """Parse all provided statement PDFs"""
        all_transactions = []
        
        if credit_pdf and Path(credit_pdf).exists():
            print(f"Parsing credit card: {credit_pdf}")
            all_transactions.extend(self.parse_credit_card(credit_pdf))
        
        if debit_pdf and Path(debit_pdf).exists():
            print(f"Parsing debit card: {debit_pdf}")
            all_transactions.extend(self.parse_debit_card(debit_pdf))
        
        if deposit_pdf and Path(deposit_pdf).exists():
            print(f"Parsing bank account: {deposit_pdf}")
            all_transactions.extend(self.parse_deposit_account(deposit_pdf))
        
        # Sort by date
        all_transactions.sort(key=lambda x: datetime.strptime(x['date'], '%d %b %Y'))
        
        return all_transactions
    
    def to_csv(self, transactions, output_path):
        """Export transactions to CSV"""
        df = pd.DataFrame(transactions)
        
        # Add empty columns for manual categorization
        df['category'] = ''
        df['subcategory'] = ''
        df['notes'] = ''
        
        # Reorder columns
        df = df[['date', 'merchant', 'amount', 'source', 'type', 'category', 'subcategory', 'notes']]
        
        df.to_csv(output_path, index=False)
        print(f"\n✓ Exported {len(transactions)} transactions to {output_path}")
        
        # Show summary of credits vs debits
        credits = df[df['type'] == 'credit']
        debits = df[df['type'] == 'debit']
        if len(credits) > 0:
            print(f"  Credits (money in): {len(credits)} transactions, ${abs(credits['amount'].sum()):.2f}")
        if len(debits) > 0:
            print(f"  Debits (money out): {len(debits)} transactions, ${debits['amount'].sum():.2f}")
        
        return df


def main():
    parser = StatementParser()
    
    # File paths
    credit_pdf = '/mnt/user-data/uploads/Credit_Cards_Consolidated_Statement_Jan2025.pdf'
    debit_pdf = '/mnt/user-data/uploads/Debit_Card_Statement_Jan2025.pdf'
    deposit_pdf = '/mnt/user-data/uploads/Deposit_Account_Statement_Jan2025.pdf'
    
    # Parse all statements
    print("=" * 60)
    print("POSB/DBS Statement Parser")
    print("=" * 60)
    transactions = parser.parse_all_statements(credit_pdf, debit_pdf, deposit_pdf)
    
    # Export to CSV
    output_csv = '/mnt/user-data/outputs/transactions_raw.csv'
    df = parser.to_csv(transactions, output_csv)
    
    # Show summary
    print(f"\nTotal transactions: {len(transactions)}")
    print(f"Total debits (spending): ${df[df['amount'] > 0]['amount'].sum():.2f}")
    if len(df[df['amount'] < 0]) > 0:
        print(f"Total credits (rewards/refunds): ${abs(df[df['amount'] < 0]['amount'].sum()):.2f}")
        print(f"Net spending: ${df['amount'].sum():.2f}")
    
    print(f"\nTop 10 merchants by spending:")
    # Only show debits (positive amounts) in top merchants
    debits_only = df[df['amount'] > 0]
    top_merchants = debits_only.groupby('merchant')['amount'].sum().sort_values(ascending=False).head(10)
    for merchant, amount in top_merchants.items():
        print(f"  ${amount:7.2f} - {merchant}")
    
    print(f"\n📝 Next step: Open {output_csv} and manually categorize each transaction")
    
    return output_csv


if __name__ == '__main__':
    main()