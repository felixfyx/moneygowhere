#!/usr/bin/env python3
"""
Kakeibo-inspired Financial Analysis
Shows where your money is coming from and where it's going
"""

import pandas as pd
import sys
from pathlib import Path
from datetime import datetime
import io


class FinancialAnalyzer:
    def __init__(self, transactions_csv):
        """Initialize with categorized transactions CSV"""
        self.transactions_csv = transactions_csv
        self.df = None
        self.output_buffer = io.StringIO()
        self.load_transactions()

    def print_both(self, *args, **kwargs):
        """Print to both console and buffer"""
        # Print to console
        print(*args, **kwargs)
        # Print to buffer
        print(*args, **kwargs, file=self.output_buffer)

    def load_transactions(self):
        """Load categorized transactions"""
        if Path(self.transactions_csv).exists():
            self.df = pd.read_csv(self.transactions_csv)
            self.print_both(f"📊 Loaded {len(self.df)} transactions from {Path(self.transactions_csv).name}\n")
        else:
            self.print_both(f"⚠ File not found: {self.transactions_csv}")
            sys.exit(1)

    def analyze_income(self):
        """Analyze where money is coming from"""
        # Exclude internal transfers between own accounts
        income = self.df[(self.df['type'] == 'credit') & (self.df['category'] != 'Transfer')]

        if len(income) == 0:
            self.print_both("No income transactions found.\n")
            return

        self.print_both("=" * 60)
        self.print_both("💰 INCOME - Where Your Money Comes From")
        self.print_both("=" * 60)

        total_income = income['amount'].sum()
        self.print_both(f"\nTotal Income: ${total_income:,.2f}\n")

        # Group by category
        by_category = income.groupby('category')['amount'].sum().sort_values(ascending=False)

        self.print_both("By Category:")
        self.print_both("-" * 60)
        for category, amount in by_category.items():
            percentage = (amount / total_income) * 100
            self.print_both(f"  {category:<30} ${amount:>10,.2f}  ({percentage:>5.1f}%)")

        # Detailed breakdown by subcategory
        self.print_both("\nDetailed Breakdown:")
        self.print_both("-" * 60)
        by_subcategory = income.groupby(['category', 'subcategory'])['amount'].sum().sort_values(ascending=False)

        for (category, subcategory), amount in by_subcategory.items():
            percentage = (amount / total_income) * 100
            if subcategory:
                self.print_both(f"  {category} > {subcategory:<20} ${amount:>10,.2f}  ({percentage:>5.1f}%)")
            else:
                self.print_both(f"  {category:<30} ${amount:>10,.2f}  ({percentage:>5.1f}%)")

        # Top income sources
        self.print_both("\nTop Income Sources:")
        self.print_both("-" * 60)
        top_income = income.groupby('merchant')['amount'].sum().sort_values(ascending=False).head(5)
        for merchant, amount in top_income.items():
            percentage = (amount / total_income) * 100
            self.print_both(f"  {merchant:<40} ${amount:>10,.2f}  ({percentage:>5.1f}%)")

        self.print_both()

    def analyze_expenses_kakeibo(self):
        """Analyze expenses using Kakeibo methodology"""
        # Exclude internal transfers between own accounts
        expenses = self.df[(self.df['type'] == 'debit') & (self.df['category'] != 'Transfer')]
        income = self.df[(self.df['type'] == 'credit') & (self.df['category'] != 'Transfer')]

        if len(expenses) == 0:
            self.print_both("No expense transactions found.\n")
            return

        self.print_both("=" * 60)
        self.print_both("💸 EXPENSES - Where Your Money Goes (Kakeibo Method)")
        self.print_both("=" * 60)

        total_expenses = expenses['amount'].sum()
        total_income = income['amount'].sum()

        self.print_both(f"\nTotal Expenses: ${total_expenses:,.2f}\n")

        # Kakeibo main categories with percentage of income
        self.print_both("Kakeibo Categories (% of expenses | % of income):")
        self.print_both("-" * 60)

        # Survival (Needs) - 必要経費 (Hitsuyō keihi)
        survival = expenses[expenses['category'] == 'Survival (Needs)']
        survival_total = survival['amount'].sum()
        survival_pct_exp = (survival_total / total_expenses) * 100 if total_expenses > 0 else 0
        survival_pct_inc = (survival_total / total_income) * 100 if total_income > 0 else 0
        self.print_both(f"  Survival (Needs) 必要経費")
        self.print_both(f"    Essential living expenses")
        self.print_both(f"    ${survival_total:>10,.2f}  ({survival_pct_exp:>5.1f}% | {survival_pct_inc:>5.1f}% of income)\n")

        # Culture (Wants) - 娯楽費 (Goraku-hi)
        culture = expenses[expenses['category'] == 'Culture (Wants)']
        culture_total = culture['amount'].sum()
        culture_pct_exp = (culture_total / total_expenses) * 100 if total_expenses > 0 else 0
        culture_pct_inc = (culture_total / total_income) * 100 if total_income > 0 else 0
        self.print_both(f"  Culture (Wants) 娯楽費")
        self.print_both(f"    Optional spending for enjoyment")
        self.print_both(f"    ${culture_total:>10,.2f}  ({culture_pct_exp:>5.1f}% | {culture_pct_inc:>5.1f}% of income)\n")

        # Other categories
        other = expenses[~expenses['category'].isin(['Survival (Needs)', 'Culture (Wants)'])]
        if len(other) > 0:
            other_total = other['amount'].sum()
            other_pct_exp = (other_total / total_expenses) * 100
            other_pct_inc = (other_total / total_income) * 100 if total_income > 0 else 0
            self.print_both(f"  Other Expenses")
            self.print_both(f"    ${other_total:>10,.2f}  ({other_pct_exp:>5.1f}% | {other_pct_inc:>5.1f}% of income)\n")

        # Show savings
        net_savings = total_income - total_expenses
        savings_pct = (net_savings / total_income) * 100 if total_income > 0 else 0
        if net_savings >= 0:
            self.print_both(f"  💰 Savings")
            self.print_both(f"    Amount saved this month")
            self.print_both(f"    ${net_savings:>10,.2f}  ({savings_pct:>5.1f}% of income)\n")
        else:
            self.print_both(f"  ⚠️  Deficit")
            self.print_both(f"    Overspending this month")
            self.print_both(f"    ${abs(net_savings):>10,.2f}  ({abs(savings_pct):>5.1f}% over income)\n")

        # Breakdown by subcategory
        self.print_both("\nDetailed Breakdown by Subcategory:")
        self.print_both("-" * 60)
        by_subcategory = expenses.groupby(['category', 'subcategory'])['amount'].agg(['sum', 'count']).sort_values('sum', ascending=False)

        current_category = None
        for (category, subcategory), row in by_subcategory.iterrows():
            amount = row['sum']
            count = row['count']
            percentage = (amount / total_expenses) * 100

            if category != current_category:
                self.print_both(f"\n  {category}:")
                current_category = category

            if subcategory:
                self.print_both(f"    • {subcategory:<25} ${amount:>10,.2f}  ({percentage:>5.1f}%)  [{count:>3} txns]")
            else:
                self.print_both(f"    • Uncategorized{' '*14} ${amount:>10,.2f}  ({percentage:>5.1f}%)  [{count:>3} txns]")

        self.print_both()

    def analyze_top_merchants(self, top_n=10):
        """Show top merchants where money goes"""
        # Exclude internal transfers between own accounts
        expenses = self.df[(self.df['type'] == 'debit') &
                          (self.df['category'] != 'Transfer') &
                          (self.df.get('type', '') != 'transfer')]

        if len(expenses) == 0:
            return

        self.print_both("=" * 60)
        self.print_both(f"🏪 TOP {top_n} MERCHANTS - Where You Spend Most")
        self.print_both("=" * 60)
        self.print_both()

        top_merchants = expenses.groupby('merchant').agg({
            'amount': ['sum', 'count']
        }).sort_values(('amount', 'sum'), ascending=False).head(top_n)

        total_expenses = expenses['amount'].sum()

        for idx, (merchant, row) in enumerate(top_merchants.iterrows(), 1):
            amount = row[('amount', 'sum')]
            count = row[('amount', 'count')]
            percentage = (amount / total_expenses) * 100

            # Get category for this merchant
            merchant_data = expenses[expenses['merchant'] == merchant].iloc[0]
            category = merchant_data['category']
            subcategory = merchant_data['subcategory']

            cat_display = f"{category}/{subcategory}" if subcategory else category

            self.print_both(f"{idx:>2}. {merchant:<40} ${amount:>10,.2f}  ({percentage:>5.1f}%)")
            self.print_both(f"    {cat_display:<40} [{count} transactions]")
            self.print_both()

    def calculate_savings_rate(self):
        """Calculate savings/spending rate"""
        # Exclude internal transfers between own accounts
        income = self.df[(self.df['type'] == 'credit') & (self.df['category'] != 'Transfer')]
        expenses = self.df[(self.df['type'] == 'debit') & (self.df['category'] != 'Transfer')]

        total_income = income['amount'].sum()
        total_expenses = expenses['amount'].sum()

        net = total_income - total_expenses

        self.print_both("=" * 60)
        self.print_both("💹 FINANCIAL SUMMARY")
        self.print_both("=" * 60)
        self.print_both()
        self.print_both(f"  Total Income:    ${total_income:>12,.2f}")
        self.print_both(f"  Total Expenses:  ${total_expenses:>12,.2f}")
        self.print_both(f"  {'─' * 40}")

        if net >= 0:
            self.print_both(f"  Net Savings:     ${net:>12,.2f} ✓")
            if total_income > 0:
                savings_rate = (net / total_income) * 100
                self.print_both(f"  Savings Rate:    {savings_rate:>12.1f}%")
        else:
            self.print_both(f"  Net Deficit:     ${abs(net):>12,.2f} ⚠")
            self.print_both(f"  You spent ${abs(net):.2f} more than you earned")

        self.print_both()

    def show_kakeibo_reflection(self):
        """Show Kakeibo reflection questions"""
        self.print_both("=" * 60)
        self.print_both("🤔 KAKEIBO REFLECTION QUESTIONS")
        self.print_both("=" * 60)
        self.print_both()
        self.print_both("Reflect on these questions to improve your financial health:")
        self.print_both()
        self.print_both("1. How much money do you have?")
        self.print_both("   (Review your total income)")
        self.print_both()
        self.print_both("2. How much money would you like to save?")
        self.print_both("   (Set a savings goal)")
        self.print_both()
        self.print_both("3. How much money are you spending?")
        self.print_both("   (Review your total expenses)")
        self.print_both()
        self.print_both("4. How can you improve?")
        self.print_both("   - Which 'Culture (Wants)' expenses brought you joy?")
        self.print_both("   - Which expenses were necessary vs. impulsive?")
        self.print_both("   - Can you reduce spending in any category?")
        self.print_both()

    def save_report(self, output_path):
        """Save report to text file"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(self.output_buffer.getvalue())

        print(f"\n💾 Report saved to: {output_path}")

    def generate_full_report(self):
        """Generate complete financial report"""
        self.calculate_savings_rate()
        self.analyze_income()
        self.analyze_expenses_kakeibo()
        self.analyze_top_merchants()
        self.show_kakeibo_reflection()


def main(month=None, year=2025):
    """Generate financial analysis report"""

    # Get the base directory
    base_dir = Path(__file__).parent

    # Determine input and output files
    if month:
        transactions_csv = base_dir / 'csv_outputs' / f'transactions_{month}{year}_categorized.csv'
        output_file = base_dir / 'Results' / f'Result_{month}{year}.txt'
    else:
        transactions_csv = base_dir / 'csv_outputs' / 'transactions_categorized.csv'
        output_file = base_dir / 'Results' / 'Result.txt'

    # Create analyzer and generate report
    analyzer = FinancialAnalyzer(transactions_csv)
    analyzer.generate_full_report()

    # Save report to file
    analyzer.save_report(output_file)


if __name__ == '__main__':
    # Check if command-line arguments are provided
    if len(sys.argv) >= 2:
        month = sys.argv[1]
        year = int(sys.argv[2]) if len(sys.argv) >= 3 else 2025
        main(month, year)
    else:
        # Run without month/year specification
        main()
