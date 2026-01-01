#!/usr/bin/env python3
"""
Transaction History Processor
Processes all PDF statements in transaction_history folder and consolidates into a single CSV
"""

import pdfplumber
import pandas as pd
import re
from pathlib import Path
from datetime import datetime


class TransactionHistoryParser:
    def __init__(self):
        self.transactions = []

    def clean_merchant_name(self, merchant):
        """
        Clean merchant name by removing:
        - Credit card numbers
        - Dates
        - Location codes
        - Transaction IDs and extra whitespace
        """
        import re

        # First normalize whitespace and newlines
        merchant = ' '.join(merchant.split())

        # Remove credit card numbers (full or partial)
        # Pattern: XXXX-XXXX-XXXX-XXXX or fragments like "XXXX-XXXX-XXXX- XXXX"
        merchant = re.sub(r'\d{4}-\d{4}-\d{4}-\s*\d{0,4}', '', merchant)
        merchant = re.sub(r'\d{4}-\d{4}-\d{4}-?', '', merchant)

        # Remove dates in format: DDMonth (e.g., 30JUL, 01AUG)
        merchant = re.sub(r'\b\d{1,2}[A-Z]{3}\b', '', merchant)

        # Remove location codes
        merchant = re.sub(r'\bSI\s+SGP\b', '', merchant, flags=re.IGNORECASE)
        merchant = re.sub(r'\bSINGAPORE\s+SGP\b', '', merchant, flags=re.IGNORECASE)
        merchant = re.sub(r'\bSINGAPORE\b', '', merchant, flags=re.IGNORECASE)
        merchant = re.sub(r'\bSGP\b', '', merchant)
        merchant = re.sub(r'\bSI\b', '', merchant)

        # Remove standalone numbers at the end (ATM/transaction IDs)
        merchant = re.sub(r'\b\d{8,}\b', '', merchant)

        # Remove trailing commas and colons with nothing after
        merchant = re.sub(r'[,:]\s*$', '', merchant)

        # Clean up extra whitespace again
        merchant = ' '.join(merchant.split())

        return merchant.strip()

    def parse_bank_statement_pdf(self, pdf_path):
        """
        Parse bank statement PDFs from transaction_history folder
        Format: Web transaction history export from POSB/DBS
        Uses table extraction to properly detect debit vs credit columns
        """
        transactions = []
        pdf_filename = Path(pdf_path).name

        print(f"  Processing: {pdf_filename}")

        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                # Extract tables from the page
                tables = page.extract_tables()

                if not tables:
                    continue

                for table in tables:
                    for row in table:
                        # Skip if not enough columns or empty row
                        if not row or len(row) < 4:
                            continue

                        # Row structure: [None/Empty, Date, Code, Description, Debit, Credit, ...]
                        # Typical: [None, '03 Oct 2025', 'UMC-S', 'Debit Card Transaction...', 'S$10.80', '', None]
                        date_str = row[1] if len(row) > 1 and row[1] else ''
                        code = row[2] if len(row) > 2 and row[2] else ''
                        description = row[3] if len(row) > 3 and row[3] else ''
                        debit_col = row[4] if len(row) > 4 and row[4] else ''
                        credit_col = row[5] if len(row) > 5 and row[5] else ''

                        # Check if this is a valid transaction row (has date pattern)
                        if not date_str or not re.match(r'^\d{1,2}\s+\w{3}\s+\d{4}$', date_str.strip()):
                            continue

                        # Determine amount and type based on which column has the value
                        amount = None
                        tx_type = None

                        if debit_col and 'S$' in debit_col:
                            # Extract amount from debit column
                            amount_match = re.search(r'S\$(\d+(?:,\d{3})*\.\d{2})', debit_col)
                            if amount_match:
                                amount = float(amount_match.group(1).replace(',', ''))
                                tx_type = 'debit'

                        if credit_col and 'S$' in credit_col:
                            # Extract amount from credit column
                            amount_match = re.search(r'S\$(\d+(?:,\d{3})*\.\d{2})', credit_col)
                            if amount_match:
                                amount = float(amount_match.group(1).replace(',', ''))
                                tx_type = 'credit'

                        # Skip if no valid amount found
                        if amount is None or tx_type is None:
                            continue

                        # Clean up description
                        full_description = description.strip() if description else ''

                        # Check if this is an internal transfer
                        # ITR = Internal Transfer (all ITR codes are transfers)
                        is_internal_transfer = False
                        if code == 'ITR':
                            is_internal_transfer = True
                            tx_type = 'transfer'  # Mark as transfer, not debit/credit

                        # Extract merchant name
                        merchant = full_description

                        # Clean up common prefixes
                        for prefix in ['Debit Card Transaction', 'Funds Transfer', 'FAST / PayNow Transfer']:
                            if merchant.startswith(prefix):
                                merchant = merchant[len(prefix):].strip()
                                break

                        # Clean up transaction history noise (credit card numbers, dates, locations)
                        merchant = self.clean_merchant_name(merchant)

                        # Special handling for common patterns
                        if merchant.startswith('Cash Withdrawal'):
                            merchant = 'Cash Withdrawal'
                        elif merchant.startswith('TOP-UP TO PAYLAH!'):
                            merchant = 'TOP-UP TO PAYLAH!'
                        elif 'I-BANK' in merchant:
                            merchant = 'Internal Transfer (I-Banking)'

                        transactions.append({
                            'date': date_str.strip(),
                            'merchant': merchant,
                            'amount': amount,
                            'source': 'bank_account',
                            'type': tx_type,
                            'source_file': pdf_filename,
                            'code': code,
                            'raw_description': full_description,
                            'is_internal_transfer': is_internal_transfer
                        })

        print(f"    Found {len(transactions)} transactions")
        return transactions

    def process_all_pdfs(self, folder_path):
        """Process all PDF files in the given folder"""
        folder = Path(folder_path)

        if not folder.exists():
            print(f"❌ Folder not found: {folder_path}")
            return []

        # Find all PDF files
        pdf_files = sorted(folder.glob('*.pdf'))

        if not pdf_files:
            print(f"❌ No PDF files found in {folder_path}")
            return []

        print(f"\n📄 Found {len(pdf_files)} PDF file(s) to process\n")

        all_transactions = []

        for pdf_file in pdf_files:
            try:
                transactions = self.parse_bank_statement_pdf(pdf_file)
                all_transactions.extend(transactions)
            except Exception as e:
                print(f"  ⚠️  Error processing {pdf_file.name}: {e}")
                continue

        return all_transactions

    def save_to_csv(self, transactions, output_path):
        """Save transactions to CSV file"""
        if not transactions:
            print("\n⚠️  No transactions to save")
            return

        # Convert to DataFrame
        df = pd.DataFrame(transactions)

        # Sort by date
        df['date_sort'] = pd.to_datetime(df['date'], format='%d %b %Y')
        df = df.sort_values('date_sort')

        # Remove the temporary sort column
        df = df.drop('date_sort', axis=1)

        # Reorder columns
        columns = ['date', 'merchant', 'amount', 'source', 'type', 'source_file', 'code', 'raw_description', 'is_internal_transfer']
        df = df[columns]

        # Save to CSV
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_file, index=False)

        print(f"\n✓ Saved {len(df)} transactions to {output_file}")

        # Show summary
        credits = df[df['type'] == 'credit']
        debits = df[df['type'] == 'debit']
        transfers = df[df['type'] == 'transfer']

        print(f"\n📊 Summary:")
        print(f"  Total transactions: {len(df)}")
        print(f"  Credits (money in): {len(credits)} transactions, ${credits['amount'].sum():,.2f}")
        print(f"  Debits (money out): {len(debits)} transactions, ${debits['amount'].sum():,.2f}")
        print(f"  Internal transfers: {len(transfers)} transactions, ${transfers['amount'].sum():,.2f}")
        print(f"  Net (excluding transfers): ${(credits['amount'].sum() - debits['amount'].sum()):,.2f}")

        # Date range
        if len(df) > 0:
            first_date = df.iloc[0]['date']
            last_date = df.iloc[-1]['date']
            print(f"\n📅 Date range: {first_date} to {last_date}")


def main():
    """Main function"""
    # Get the base directory
    base_dir = Path(__file__).parent

    # Set paths
    transaction_history_folder = base_dir / 'transaction_history'
    output_csv = base_dir / 'csv_outputs' / 'transaction_history_all.csv'

    print("=" * 70)
    print("TRANSACTION HISTORY PROCESSOR")
    print("=" * 70)
    print(f"\nInput folder: {transaction_history_folder}")
    print(f"Output file: {output_csv}")

    # Create parser
    parser = TransactionHistoryParser()

    # Process all PDFs
    transactions = parser.process_all_pdfs(transaction_history_folder)

    # Save to CSV
    if transactions:
        parser.save_to_csv(transactions, output_csv)
        print("\n✅ Processing complete!")
    else:
        print("\n❌ No transactions found")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
