# moneygowhere
I wrote this with Claude AI because I need to quickly find out where my money is going

## Two-Step Workflow

### Step 1: Extract Transactions from PDFs

```bash
python extract_transactions.py
```

**What it does:**
- Parses your Credit Card, Debit Card, and Bank Account statements
- Extracts: Date, Merchant, Amount, Source
- Outputs: `transactions_raw.csv` with empty category columns

**Output:** Raw transactions ready for YOU to categorize

### Step 2: Apply Merchant Mappings (Optional Helper)

```bash
python categorize_merchants.py
```

**What it does:**
- Reads `merchant_mappings.csv` (a simple lookup table YOU maintain)
- Auto-fills categories for merchants you've already classified
- Shows you which merchants still need manual review

## The Merchant Mapping System

### How It Works

1. **You maintain a CSV file** (`merchant_mappings.csv`) that looks like:

```csv
merchant_pattern,category,subcategory,notes
DON DON DONKI,Survival (Needs),Groceries,Japanese supermarket
GRAB,Survival (Needs),Transport,Ride-hailing
STARBUCKS,Culture (Wants),Dining Out,Coffee
CHALLENGER,Culture (Wants),Shopping,Electronics
```

2. **The script matches merchant names** against your patterns
3. **You decide the categories** - the script just applies your rules

### First Time Setup

1. Run `extract_transactions.py` to get your raw transactions
2. Run `categorize_merchants.py` - it creates a template mapping file
3. Open `merchant_mappings.csv` in Excel/Google Sheets
4. Add your frequently-used merchants with their categories
5. Re-run `categorize_merchants.py` to apply your mappings

### Monthly Workflow (5 minutes)

```bash
# 1. Download PDFs from digibank
# 2. Run extraction
python extract_transactions.py

# 3. Apply your existing merchant mappings
python categorize_merchants.py

# 4. Review uncategorized merchants
# Open transactions_categorized.csv
# Manually categorize the ~20-30 new/unknown merchants

# 5. Update your merchant mappings CSV
# Add the new merchants you categorized
# Next month, they'll auto-categorize!
```

## Your January 2025 Data

**Total Transactions:** 100  
**Total Amount:** $10,725.97

**Breakdown:**
- Internal transfers: $8,023.50 (you can exclude these)
- Actual expenses: $2,702.47

**Top Expenses:**
- TOKU F&B: $280.50
- Challenger: $249.00
- Jibiru: $179.85
- AIA/Kimchi: $151.07

**First Run Results:**
- Auto-categorized: 26/100 (using template mappings)
- Need manual review: 74 transactions
- Unique merchants: 51

**After you build your mapping CSV:**
- Month 2: Auto-categorize ~60-70%
- Month 3: Auto-categorize ~80-90%
- Month 4+: Auto-categorize ~95%

## Files Generated

1. **transactions_raw.csv** - Pure extraction, no categories
   - Columns: date, merchant, amount, source, category (empty), subcategory (empty), notes (empty)
   - **This is your master file for manual categorization**

2. **merchant_mappings.csv** - Your reusable lookup table
   - Columns: merchant_pattern, category, subcategory, notes
   - **YOU maintain this - it learns your spending patterns**

3. **transactions_categorized.csv** - Auto-filled where possible
   - Same as raw, but category/subcategory filled from your mappings
   - **Review and complete the blanks**

## Merchant Mapping Tips

### Good Patterns
```csv
merchant_pattern,category,subcategory,notes
DON DON DONKI,Survival (Needs),Groceries,Catches all Don Don Donki stores
BUS/MRT,Survival (Needs),Transport,All public transport
GRAB,Survival (Needs),Transport,All Grab rides
7-ELEVEN,Optional (Extras),Convenience,All 7-Eleven locations
```

### Pattern Matching
- Matching is case-insensitive
- Partial matches work: "DONKI" matches "DON DON DONKI - JEM"
- Be specific for ambiguous names: Use "STARBUCKS" not just "STAR"

### Categories
Use whatever categories make sense for YOUR Kakeibo:
- Survival (Needs)
- Culture (Wants)  
- Optional (Extras)
- Unexpected

Or create your own!

## Example Monthly Workflow

**First month (January):**
1. Extract → 100 transactions
2. Categorize → Template matches 26, you manually do 74
3. Update mappings → Add your 30 most common merchants
4. Time: ~30 minutes

**Second month (February):**
1. Extract → 95 transactions
2. Categorize → Auto-matches 65, you manually do 30
3. Update mappings → Add 10 new merchants
4. Time: ~15 minutes

**Third month onwards:**
1. Extract → ~90 transactions
2. Categorize → Auto-matches ~80, you manually do ~10
3. Update mappings → Add 2-3 new merchants
4. Time: ~5 minutes

## Advanced: Editing the Mapping CSV

### In Excel/Google Sheets:
1. Open `merchant_mappings.csv`
2. Add rows for your merchants
3. Save as CSV
4. Re-run `categorize_merchants.py`

### Common Merchants to Add:

**Groceries:**
- SHENG SIONG SUPERMKT
- COLD STORAGE
- FAIRPRICE FINEST

**Dining:**
- TOKU F&B PTE LTD
- IZAKAYA
- GYUKATSU
- Your favorite restaurants

**Transport:**
- BUS/MRT
- GRAB
- GOJEK

**Entertainment:**
- STEAMGAMES.COM
- TIMEZONE
- GYM/FITNESS
- WATERBOMB

**Shopping:**
- UNIQLO
- CHALLENGER
- DAISO JAPAN

## Why This Approach?

✅ **You control categorization** - Script doesn't guess
✅ **Learns your patterns** - Mapping CSV grows over time
✅ **Transparent** - You can see and edit all rules
✅ **Efficient** - Auto-categorizes known merchants
✅ **Flexible** - Use any categories you want

❌ No AI guessing what's "wants" vs "needs"
❌ No hardcoded assumptions
❌ No black box

## Troubleshooting

**"Too many uncategorized merchants!"**
→ Build your mappings gradually. Start with top 10-20 merchants by amount.

**"Merchant names are messy"**
→ Use partial patterns. "DONKI" catches all Don Don Donki variants.

**"I want to exclude internal transfers"**
→ Filter the CSV: Remove rows where merchant = "Advice Funds Transfer"

**"Can I have multiple mappings for one merchant?"**
→ Yes! First match wins. Order matters in the CSV.

---

**Remember:** The goal is NOT to automate everything, but to **reduce repetitive work** while keeping YOU in control of categorization decisions.

