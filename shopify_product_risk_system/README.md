# Shopify Product Risk Monitor

A Flask + Pandas project that screens e-commerce products for potential return/complaint risk using a transparent, explainable risk index.

## Important data note
The project does **not** include fabricated records presented as real observations. Start with `data_collection_template.csv` and enter data you have actually collected. You can collect data from a Shopify store you own or have permission to access, or from another source where the data is lawfully available. Do not scrape private customer information.

## Features
- CSV upload and column validation
- Return, complaint and negative-review rate calculations
- Explainable 0–100 product risk index
- Low / Medium / High risk grouping
- Main-concern identification
- Suggested investigation actions
- Category-level risk overview
- Product detail pages

## Risk index method
The system computes four normalized components:
- Return-rate component: 40%
- Complaint-rate component: 25%
- Negative-review-rate component: 20%
- Low-rating component: 15%

The weighted sum produces a 0–100 **screening index**. It is not a machine-learning prediction, not a probability, and not proof that a product is defective. Investigate the underlying reasons before taking business action.

## CSV columns
`Product_Name, Category, Units_Sold, Returns, Complaints, Negative_Reviews, Total_Reviews, Avg_Rating, Price_INR, Product_Description`

Rates are calculated as:
- Return rate = Returns / Units_Sold × 100
- Complaint rate = Complaints / Units_Sold × 100
- Negative review rate = Negative_Reviews / Total_Reviews × 100

Use consistent time periods for all counts (for example, the same calendar month). Ensure Returns ≤ Units_Sold, Negative_Reviews ≤ Total_Reviews, and Avg_Rating is on a 0–5 scale.

## Run on Windows
1. Install Python 3.10 or later.
2. Open this folder in VS Code.
3. Open Terminal and create a virtual environment:

   ```bash
   python -m venv .venv
   ```

4. Activate it in Command Prompt:

   ```bat
   .venv\Scripts\activate
   ```

   In PowerShell:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the app:

   ```bash
   python app.py
   ```

7. Open `http://127.0.0.1:5000` in your browser.

## First use
1. Click **Download blank CSV template**.
2. Enter product observations you have collected.
3. Save as CSV.
4. Upload it in the dashboard.

The app stores the most recently uploaded dataset at `data/products.csv`. Keep a backup before replacing it with a new upload.

## Project structure
```text
shopify_product_risk_system/
├── app.py
├── requirements.txt
├── data_collection_template.csv
├── README.md
├── templates/
│   ├── index.html
│   └── product.html
└── static/
    └── style.css
```

## Next development milestones
1. Add date ranges and compare risk changes over time.
2. Add a complaint-text field and transparent keyword/topic grouping.
3. Add a Shopify Admin API connector for a store owner who authorizes access.
4. Validate the risk index against a separately collected future period.
5. Add model-based return-risk estimation only after collecting enough reliable, correctly labeled historical data.

## Limitations
- The initial version uses a rule-based index, not a trained predictive model.
- It analyzes aggregate product-level counts, not individual customer records.
- It does not connect to Shopify automatically yet; API integration requires a Shopify store, app credentials, scopes and owner authorization.
