#!/usr/bin/env python3
"""
POSB/DBS Statement Parser - Extract Only
Extracts transactions from PDF statements without categorization
"""

import pdfplumber
import pandas as pd
import re
import sys
from datetime import datetime
from pathlib import Path


class StatementParser:
    def __init__(self):
        self.transactions = []
        
    def parse_credit_card(self, pdf_path):
        """Parse DBS Credit Card statement"""
        transactions = []
        pdf_filename = Path(pdf_path).name

        # Month name to number mapping
        month_map = {
            'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
            'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
        }

        # Get statement month number
        statement_month_num = month_map.get(self.statement_month.upper()[:3], 1) if hasattr(self, 'statement_month') else 1
        statement_year = self.statement_year if hasattr(self, 'statement_year') else datetime.now().year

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

                        # Determine year based on transaction month vs statement month
                        transaction_month = date_str.split()[1]
                        transaction_month_num = month_map.get(transaction_month, 1)

                        # If transaction month is later than statement month, it's from previous year
                        # Example: Jan 2025 statement might have Dec 2024 transactions
                        if transaction_month_num > statement_month_num:
                            year = statement_year - 1
                        else:
                            year = statement_year

                        # If it has 'CR' suffix, it's a credit (money IN), make it negative
                        amount_value = float(amount)
                        if is_credit:
                            amount_value = -amount_value

                        transactions.append({
                            'date': f"{date_str} {year}",
                            'merchant': merchant.strip(),
                            'amount': amount_value,
                            'source': 'credit_card',
                            'type': 'credit' if is_credit else 'debit',
                            'source_file': pdf_filename
                        })
        return transactions
    
    def parse_debit_card(self, pdf_path):
        """Parse POSB Debit Card statement"""
        transactions = []
        pdf_filename = Path(pdf_path).name

        # Month name to number mapping
        month_map = {
            'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
            'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12,
            'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
            'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
        }

        # Get statement month number
        statement_month_num = month_map.get(self.statement_month.upper()[:3], 1) if hasattr(self, 'statement_month') else 1
        statement_year = self.statement_year if hasattr(self, 'statement_year') else datetime.now().year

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

                        # Determine year based on transaction month vs statement month
                        transaction_month = date_str.split()[1]
                        transaction_month_num = month_map.get(transaction_month, month_map.get(transaction_month.upper()[:3], 1))

                        # If transaction month is later than statement month, it's from previous year
                        if transaction_month_num > statement_month_num:
                            year = statement_year - 1
                        else:
                            year = statement_year

                        transactions.append({
                            'date': f"{date_str} {year}",
                            'merchant': merchant.strip(),
                            'amount': float(amount),
                            'source': 'debit_card',
                            'type': 'debit',  # All debit card transactions are debits
                            'source_file': pdf_filename
                        })
        return transactions
    
    def parse_deposit_account(self, pdf_path):
        """Parse DBS Multiplier/Savings Account statement"""
        transactions = []
        pdf_filename = Path(pdf_path).name
        previous_balance = None

        # Month name to number mapping
        month_map = {
            'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
            'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12,
            'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
            'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
        }

        # Get statement month number
        statement_month_num = month_map.get(self.statement_month.upper()[:3], 1) if hasattr(self, 'statement_month') else 1
        statement_year = self.statement_year if hasattr(self, 'statement_year') else datetime.now().year

        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                lines = text.split('\n')

                i = 0
                while i < len(lines):
                    line = lines[i]
                    # Skip header and total lines
                    if any(x in line for x in ['Total', 'WITHDRAWAL', 'DEPOSIT', 'BALANCE', 'CURRENCY']):
                        i += 1
                        continue

                    # Capture balance brought forward
                    if 'Balance Brought Forward' in line:
                        balance_match = re.search(r'(\d{1,3}(?:,\d{3})*\.\d{2})$', line)
                        if balance_match:
                            previous_balance = float(balance_match.group(1).replace(',', ''))
                        i += 1
                        continue

                    # Skip balance carried forward
                    if 'Balance Carried Forward' in line:
                        i += 1
                        continue

                    # Pattern: DATE DESCRIPTION [WITHDRAWAL] [DEPOSIT] BALANCE
                    # Match lines with date
                    match = re.match(r'(\d{2}\s+\w{3})\s+(.+)', line)
                    if match:
                        date_str, rest = match.groups()

                        # Extract all amounts from the line
                        amounts = re.findall(r'(\d{1,3}(?:,\d{3})*\.\d{2})', rest)

                        # Handle case where transaction has only 1 amount (transaction amount)
                        # and balance appears later on "Value Date" line
                        if len(amounts) == 1:
                            # Extract description (everything before the amount)
                            first_amount_pos = rest.find(amounts[0])
                            description = rest[:first_amount_pos].strip()

                            if not description:
                                i += 1
                                continue

                            # Collect multi-line description and look for balance on Value Date line
                            description_lines = [description]
                            j = i + 1
                            balance_found = None

                            while j < len(lines):
                                next_line = lines[j].strip()

                                # Check if this is a Value Date line with the balance
                                if 'Value Date' in next_line:
                                    # Look for the balance amount after Value Date line
                                    # The balance might be on the same line or the next transaction line
                                    value_date_amounts = re.findall(r'(\d{1,3}(?:,\d{3})*\.\d{2})', next_line)
                                    if not value_date_amounts:
                                        # Balance might be on the next line (next transaction)
                                        if j + 1 < len(lines):
                                            next_txn_line = lines[j + 1].strip()
                                            next_txn_match = re.match(r'\d{2}\s+\w{3}\s+.+', next_txn_line)
                                            if next_txn_match:
                                                next_txn_amounts = re.findall(r'(\d{1,3}(?:,\d{3})*\.\d{2})', next_txn_line)
                                                if next_txn_amounts:
                                                    balance_found = next_txn_amounts[-1]  # Last amount is the balance
                                    break

                                # Stop if we hit next transaction or header
                                if re.match(r'^\d{2}\s+\w{3}\s+', next_line) or any(x in next_line for x in ['Total', 'WITHDRAWAL', 'DEPOSIT', 'BALANCE', 'CURRENCY', 'Balance Brought', 'Balance Carried']):
                                    break

                                # Add to description lines (but not if it contains amounts or Value Date)
                                line_amounts = re.findall(r'\d{1,3}(?:,\d{3})*\.\d{2}', next_line)
                                if not line_amounts and 'Value Date' not in next_line:
                                    description_lines.append(next_line)

                                j += 1

                            # If we didn't find balance on Value Date line, skip this transaction
                            if balance_found is None:
                                i += 1
                                continue

                            # Add the balance to amounts list
                            amounts.append(balance_found)

                            # Join description lines
                            full_description = ' '.join(description_lines)

                        elif len(amounts) < 2:
                            # No amounts found or only balance - skip
                            i += 1
                            continue

                        else:
                            # Normal case: transaction has both transaction amount and balance on same line
                            # Extract description (everything before the first amount)
                            first_amount_pos = rest.find(amounts[0])
                            description = rest[:first_amount_pos].strip()

                            if not description:
                                i += 1
                                continue

                            # Collect multi-line description
                            description_lines = [description]
                            j = i + 1
                            while j < len(lines):
                                next_line = lines[j].strip()
                                # Stop if we hit an empty line, next transaction (starts with date), or header
                                if not next_line or re.match(r'^\d{2}\s+\w{3}\s+', next_line) or any(x in next_line for x in ['Total', 'WITHDRAWAL', 'DEPOSIT', 'BALANCE', 'CURRENCY', 'Balance Brought', 'Balance Carried']):
                                    break
                                # Stop if line contains amounts (likely part of transaction table)
                                line_amounts = re.findall(r'\d{1,3}(?:,\d{3})*\.\d{2}', next_line)
                                if line_amounts:
                                    break
                                description_lines.append(next_line)
                                j += 1

                            # Join all description lines
                            full_description = ' '.join(description_lines)

                        # Determine year based on transaction month vs statement month
                        transaction_month = date_str.split()[1]
                        transaction_month_num = month_map.get(transaction_month, month_map.get(transaction_month.upper()[:3], 1))

                        # If transaction month is later than statement month, it's from previous year
                        if transaction_month_num > statement_month_num:
                            year = statement_year - 1
                        else:
                            year = statement_year

                        # The last amount is always the balance
                        current_balance = float(amounts[-1].replace(',', ''))

                        # The transaction amount is typically the first amount
                        transaction_amount = float(amounts[0].replace(',', ''))

                        # Determine type by balance change
                        if previous_balance is not None:
                            balance_change = current_balance - previous_balance

                            # If balance increased, money came in (credit/income)
                            # If balance decreased, money went out (debit/expense)
                            if balance_change > 0:
                                transaction_type = 'credit'
                            else:
                                transaction_type = 'debit'
                        else:
                            # Fallback if we don't have previous balance
                            transaction_type = 'debit'

                        # Update previous balance for next iteration
                        previous_balance = current_balance

                        # Extract merchant/source from full multi-line description
                        merchant = full_description.strip()

                        # Clean up merchant names for better readability
                        # The description spans multiple lines in the PDF
                        # We parse it to extract meaningful information

                        if 'Advice Funds Transfer' in full_description:
                            # Extract account number to identify the transfer destination/source
                            # Format: "Advice Funds Transfer 245-92316-3 : I-BANK"
                            account_match = re.search(r'(\d{3}-\d{5,6}-\d)', full_description)
                            if account_match:
                                account_info = account_match.group(1)
                                merchant = account_info
                            else:
                                merchant = "Bank Transfer"

                        elif 'Advice FAST Payment / Receipt' in full_description or 'PayNow' in full_description:
                            # Extract the recipient/sender name from multi-line description
                            # The format in PDF is:
                            # Advice FAST Payment / Receipt
                            # PayNow Transfer 5140528
                            # To: BESPOKE HABITAT A&R PTE. LTD.
                            # 10 Queens 2906 CR4
                            # Other
                            # When extracted, this becomes separate lines we've collected

                            if 'To:' in full_description:
                                # Find the line that starts with "To:" and extract the name
                                for desc_line in description_lines:
                                    if 'To:' in desc_line:
                                        # Extract everything after "To:"
                                        to_part = desc_line.split('To:', 1)[1].strip()
                                        if to_part:
                                            merchant = to_part
                                            break
                                else:
                                    merchant = "PayNow Payment"
                            elif 'From:' in full_description:
                                for desc_line in description_lines:
                                    if 'From:' in desc_line:
                                        from_part = desc_line.split('From:', 1)[1].strip()
                                        if from_part:
                                            merchant = from_part
                                            break
                                else:
                                    merchant = "PayNow Receipt"
                            else:
                                if transaction_type == 'credit':
                                    merchant = "PayNow Receipt"
                                else:
                                    merchant = "PayNow Payment"

                        elif 'GIRO Salary' in full_description:
                            # Extract employer name from the lines following "GIRO Salary"
                            # Format:
                            # GIRO Salary
                            # HELIX LEISURE PTE. LTD.
                            # 02050IJL076
                            for idx, desc_line in enumerate(description_lines):
                                if 'GIRO Salary' in desc_line:
                                    # Check if there's a next line with the employer name
                                    if idx + 1 < len(description_lines):
                                        employer_line = description_lines[idx + 1].strip()
                                        # Employer line should not start with digits and should have letters
                                        if employer_line and not re.match(r'^\d', employer_line):
                                            merchant = employer_line
                                            break
                            else:
                                merchant = "Salary"

                        elif 'Interest Earned' in full_description:
                            merchant = "Interest Earned"

                        elif 'Advice Bill Payment' in full_description:
                            merchant = "Bill Payment"

                        transactions.append({
                            'date': f"{date_str} {year}",
                            'merchant': merchant,
                            'amount': transaction_amount,
                            'source': 'bank_account',
                            'type': transaction_type,
                            'source_file': pdf_filename
                        })

                    # Move to next line
                    i += 1

        return transactions
    
    def parse_all_statements(self, credit_pdf=None, debit_pdf=None, deposit_pdf=None):
        """Parse all provided statement PDFs"""
        all_transactions = []

        if credit_pdf and Path(credit_pdf).exists():
            print(f"✓ Parsing credit card: {Path(credit_pdf).name}")
            transactions = self.parse_credit_card(credit_pdf)
            print(f"  Found {len(transactions)} transactions")
            all_transactions.extend(transactions)
        elif credit_pdf:
            print(f"⚠ Credit card file not found: {Path(credit_pdf).name}")

        if debit_pdf and Path(debit_pdf).exists():
            print(f"✓ Parsing debit card: {Path(debit_pdf).name}")
            transactions = self.parse_debit_card(debit_pdf)
            print(f"  Found {len(transactions)} transactions")
            all_transactions.extend(transactions)
        elif debit_pdf:
            print(f"⚠ Debit card file not found: {Path(debit_pdf).name}")

        if deposit_pdf and Path(deposit_pdf).exists():
            print(f"✓ Parsing bank account: {Path(deposit_pdf).name}")
            transactions = self.parse_deposit_account(deposit_pdf)
            print(f"  Found {len(transactions)} transactions")
            all_transactions.extend(transactions)
        elif deposit_pdf:
            print(f"⚠ Deposit account file not found: {Path(deposit_pdf).name}")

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

        # Reorder columns - include source_file for debugging
        df = df[['date', 'merchant', 'amount', 'source', 'type', 'source_file', 'category', 'subcategory', 'notes']]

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


def main(month=None, year=2025):
    parser = StatementParser()

    # Store statement year for proper year assignment
    parser.statement_year = year
    parser.statement_month = month

    # Get the base directory (where this script is located)
    base_dir = Path(__file__).parent

    # File paths
    credit_pdf = base_dir / 'Statements' / f'Credit Cards Consolidated Statement_{month}{year}.pdf'
    debit_pdf = base_dir / 'Statements' / f'Debit Card Statement_{month}{year}.pdf'
    deposit_pdf = base_dir / 'Statements' / f'Deposit Account Statement_{month}{year}.pdf'

    # Parse all statements
    print("=" * 60)
    print("POSB/DBS Statement Parser")
    print("=" * 60)
    transactions = parser.parse_all_statements(credit_pdf, debit_pdf, deposit_pdf)

    # Export to CSV
    output_dir = base_dir / 'csv_outputs'
    output_dir.mkdir(exist_ok=True)
    output_csv = output_dir / f'transactions_{month}{year}_raw.csv'
    df = parser.to_csv(transactions, output_csv)
    
    # Show summary
    print(f"\nTotal transactions: {len(transactions)}")

    # Separate income and expenses based on transaction type
    income_transactions = df[df['type'] == 'credit']
    expense_transactions = df[df['type'] == 'debit']

    if len(income_transactions) > 0:
        print(f"Total income: ${income_transactions['amount'].sum():.2f}")
    if len(expense_transactions) > 0:
        print(f"Total expenses: ${expense_transactions['amount'].sum():.2f}")

    # Net is income minus expenses
    net = income_transactions['amount'].sum() - expense_transactions['amount'].sum()
    if net > 0:
        print(f"Net savings: ${net:.2f}")
    else:
        print(f"Net spending: ${abs(net):.2f}")

    print(f"\nTop 10 expenses by amount:")
    # Only show debits (expenses) in top merchants
    if len(expense_transactions) > 0:
        top_merchants = expense_transactions.groupby('merchant')['amount'].sum().sort_values(ascending=False).head(10)
        for merchant, amount in top_merchants.items():
            print(f"  ${amount:7.2f} - {merchant}")
    
    print(f"\n📝 Next step: Open {output_csv} and manually categorize each transaction")
    
    return output_csv


if __name__ == '__main__':
    # Check if command-line arguments are provided
    if len(sys.argv) >= 2:
        month = sys.argv[1]
        year = int(sys.argv[2]) if len(sys.argv) >= 3 else 2025
    else:
        print("Usage: python3 extract_transactions.py <month> [year]")
        print("Example: python3 extract_transactions.py Jan 2026")
        sys.exit(1)

    main(month, year)