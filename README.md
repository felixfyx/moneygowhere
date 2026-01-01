# MoneyGoWhere - Personal Finance Tracker (Kakeibo Method)

A Python-based expense tracking system for POSB/DBS bank statements using the Japanese Kakeibo budgeting methodology.

## 🎯 Purpose

This system helps you:
- Track where your money comes from and where it goes
- Practice Kakeibo (家計簿) - the Japanese art of mindful spending
- Categorize expenses into **Survival (Needs)** vs **Culture (Wants)**
- Gain insights into your spending patterns

## 📋 Prerequisites

- Python 3.11+
- POSB/DBS bank statements in PDF format

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip3 install pdfplumber pandas
```

### 2. Organize Your Statements

Place your PDF statements in the `Statements/` folder with these naming conventions:
- `Credit Cards Consolidated Statement_<Month><Year>.pdf`
- `Debit Card Statement_<Month><Year>.pdf`
- `Deposit Account Statement_<Month><Year>.pdf`

Example:
```
Statements/
  ├── Credit Cards Consolidated Statement_Jan2025.pdf
  ├── Debit Card Statement_Jan2025.pdf
  └── Deposit Account Statement_Jan2025.pdf
```

**Optional**: For complete transaction coverage, you can also add web-exported transaction history PDFs to the `transaction_history/` folder. These will be automatically integrated with your monthly statements.

### 3. Process Statements (One Command!)

```bash
python3 process_statements.py Jan 2025
```

This runs all steps automatically:
1. **Extract** transactions from PDF statements
2. **Integrate** with transaction history (if available)
3. **Categorize** transactions using merchant mappings
4. **Analyze** spending patterns with Kakeibo method

**Note**: If uncategorized merchants are found, the pipeline will **pause** and prompt you to categorize them in `merchant_mappings.csv`. Simply fill in the categories and re-run the command to continue.

## 📂 Project Structure

```
moneygowhere/
├── Statements/                          # Monthly PDF statements go here
├── transaction_history/                 # Optional: Web-exported transaction history PDFs
├── csv_outputs/                         # Generated CSV files
├── Results/                             # Financial analysis reports
├── extract_transactions.py              # Step 1: Extract from PDFs
├── process_transaction_history.py       # Process transaction history PDFs
├── integrate_transaction_history.py     # Step 2: Merge history with statements
├── categorize_merchants.py              # Step 3: Categorize transactions
├── analyze_spending.py                  # Step 4: Analyze spending
├── process_statements.py                # Master script (runs all steps)
├── merchant_mappings.csv                # Merchant categorization rules
└── README.md                            # This file
```

## 🔧 Individual Scripts

If you need to run steps individually:

### Extract Transactions
```bash
python3 extract_transactions.py Jan 2025
```
Parses PDF statements and creates `transactions_Jan2025_raw.csv`

### Process Transaction History (Optional)
```bash
python3 process_transaction_history.py
```
Processes all transaction history PDFs in `transaction_history/` folder and creates `transaction_history_all.csv`. This gives you a complete view of all transactions including:
- Salary credits
- PayNow receipts from friends
- ATM withdrawals
- Transactions that may not appear in monthly statements

**Key Features**:
- Correctly identifies Debit vs Credit columns
- Marks internal transfers (PayLah top-ups) as `transfer` type
- Excludes transfers from income/expense calculations

### Categorize Merchants
```bash
python3 categorize_merchants.py Jan 2025
```
Applies merchant mappings and creates `transactions_Jan2025_categorized.csv`

### Analyze Spending
```bash
python3 analyze_spending.py Jan 2025
```
Generates detailed financial analysis report

## 📊 Understanding the Output

### Financial Summary
- **Total Income**: Money coming in (salary, interest, etc.)
- **Total Expenses**: Money going out
- **Net Savings/Deficit**: Difference between income and expenses
- **Savings Rate**: Percentage of income saved

**Note**: Internal transfers between your own accounts (categorized as "Transfer/Own Account") are automatically excluded from both income and expense calculations, as they represent money movement rather than actual income or spending.

### Kakeibo Categories

**Survival (Needs) 必要経費** - Essential expenses:
- Housing (rent, utilities)
- Groceries
- Transport
- Healthcare
- Bills

**Culture (Wants) 娯楽費** - Optional expenses:
- Dining Out
- Shopping
- Entertainment
- Fitness
- Travel

## 🎨 Customizing Merchant Mappings

Edit `merchant_mappings.csv` to customize categorization:

```csv
merchant_pattern,category,subcategory,notes
DON DON DONKI,Survival (Needs),Groceries,Japanese supermarket
STARBUCKS,Culture (Wants),Dining Out,Coffee shop
```

**Pattern Matching**: The system uses substring matching. For example:
- `DON DON DONKI` matches "DON DON DONKI-CLARKE Q" and "DON DON DONKI - JEM"

**Automatic Merchant Detection**:
When you run `process_statements.py`, the system will:
1. Automatically detect uncategorized merchants
2. Add them to `merchant_mappings.csv` with `TODO: Categorize this merchant` notes
3. **Pause the pipeline** and prompt you to categorize them
4. Resume analysis after you re-run the script with categorized merchants

This ensures all transactions are properly categorized before generating your Kakeibo analysis.

## 🤔 Kakeibo Reflection Questions

After reviewing your analysis, reflect on:

1. **How much money do you have?**
   - Review your total income

2. **How much money would you like to save?**
   - Set a realistic savings goal

3. **How much money are you spending?**
   - Review total expenses and breakdown

4. **How can you improve?**
   - Which "Culture (Wants)" expenses brought joy?
   - Which expenses were impulsive vs. necessary?
   - Can you reduce spending in any category?

## 💡 Tips

1. **Regular Processing**: Process statements monthly to track trends
2. **Review Patterns**: Look for recurring high expenses
3. **Set Goals**: Aim for at least 10-20% savings rate
4. **Mindful Spending**: Before "Culture (Wants)" purchases, ask if they bring genuine value
5. **Internal Transfers**: Transactions between your own accounts are automatically marked as "Transfer/Own Account" and excluded from income/expense calculations

## 🔍 Sample Analysis Output

```
============================================================
💹 FINANCIAL SUMMARY
============================================================

  Total Income:    $    5,198.00
  Total Expenses:  $    4,678.37
  Net Savings:     $      519.63 ✓
  Savings Rate:            10.0%

============================================================
💸 EXPENSES - Where Your Money Goes (Kakeibo Method)
============================================================

  Survival (Needs) 必要経費        $  1,721.16  ( 36.8%)
  Culture (Wants) 娯楽費          $  2,957.21  ( 63.2%)
```

## 📜 Transaction History Integration

### Why Use Transaction History?

Monthly PDF statements might not include all transactions. For complete financial tracking, you can export transaction history from your online banking and the system will automatically integrate it.

### How to Get Transaction History

1. Log into POSB/DBS Internet Banking
2. Go to "View Transaction History"
3. Select your account and date range
4. Download/Print as PDF
5. Save to `transaction_history/` folder

### What Gets Captured

Transaction history PDFs include transactions that monthly statements might miss:
- ✓ **Salary deposits** (correctly shown as credit)
- ✓ **PayNow receipts** from friends
- ✓ **ATM withdrawals**
- ✓ **Interest earned**
- ✓ **All debit card transactions** (even recent ones)

### How It Works

When you run `python3 process_statements.py <month> <year>`, the pipeline:
1. Extracts transactions from monthly PDF statements
2. **Automatically** extracts matching month's data from transaction history
3. Merges both sources (removing duplicates)
4. Categorizes all transactions
5. Generates complete financial analysis

**Example**: For August 2025
- Monthly statements: 97 transactions
- Transaction history: 109 transactions
- **Merged total**: 206 transactions (complete picture!)

### Special Handling

The system intelligently handles:
- **Internal transfers**: PayLah top-ups marked as `transfer` (excluded from income/expenses)
- **Debit vs Credit**: Correctly identifies which column in the PDF
- **Generic patterns**: Auto-categorizes common transactions like PayNow receipts and ATM withdrawals

## 🐛 Troubleshooting

**Issue**: "No module named 'pdfplumber'"
**Solution**: Run `pip3 install pdfplumber pandas`

**Issue**: "File not found"
**Solution**: Ensure PDFs are in `Statements/` folder with correct naming

**Issue**: "Wrong year for transactions"
**Solution**: The script handles cross-year statements automatically (e.g., Dec 2024 in Jan 2025 statement)

## 📝 License

Personal use project. Feel free to adapt for your own needs.

## 🙏 Acknowledgments

Inspired by the Japanese Kakeibo budgeting method created by Motoko Hani in 1904.
