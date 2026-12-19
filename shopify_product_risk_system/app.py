from flask import Flask, render_template, request, redirect, url_for, flash
import pandas as pd
import numpy as np
from pathlib import Path
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = BASE_DIR / "uploads"
DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)

DATA_FILE = DATA_DIR / "products.csv"
REQUIRED = [
    "Product_Name", "Category", "Units_Sold", "Returns", "Complaints",
    "Negative_Reviews", "Total_Reviews", "Avg_Rating", "Price_INR",
    "Product_Description"
]

# Risk score is a transparent heuristic index (0-100), not a probability.
def analyze_products(df):
    df = df.copy()
    for col in ["Units_Sold", "Returns", "Complaints", "Negative_Reviews",
                "Total_Reviews", "Avg_Rating", "Price_INR"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["Return_Rate"] = np.where(df["Units_Sold"] > 0,
                                 df["Returns"] / df["Units_Sold"] * 100, 0)
    df["Complaint_Rate"] = np.where(df["Units_Sold"] > 0,
                                    df["Complaints"] / df["Units_Sold"] * 100, 0)
    df["Negative_Review_Rate"] = np.where(df["Total_Reviews"] > 0,
                                          df["Negative_Reviews"] / df["Total_Reviews"] * 100, 0)

    # Each component is capped to prevent a single extreme value dominating.
    return_component = np.clip(df["Return_Rate"] / 30 * 100, 0, 100)
    complaint_component = np.clip(df["Complaint_Rate"] / 20 * 100, 0, 100)
    review_component = np.clip(df["Negative_Review_Rate"], 0, 100)
    rating_component = np.clip((5 - df["Avg_Rating"]) / 4 * 100, 0, 100)

    df["Risk_Score"] = (
        0.40 * return_component +
        0.25 * complaint_component +
        0.20 * review_component +
        0.15 * rating_component
    ).round(1)

    def label(score):
        if score >= 65:
            return "High"
        if score >= 35:
            return "Medium"
        return "Low"

    df["Risk_Level"] = df["Risk_Score"].apply(label)
    df["Main_Concern"] = df.apply(find_concern, axis=1)
    df["Recommendation"] = df.apply(recommend, axis=1)
    return df


def find_concern(row):
    rates = {
        "Returns": row["Return_Rate"],
        "Complaints": row["Complaint_Rate"],
        "Negative reviews": row["Negative_Review_Rate"],
        "Low rating": max(0, 5 - row["Avg_Rating"]) * 20
    }
    return max(rates, key=rates.get)


def recommend(row):
    suggestions = []
    if row["Return_Rate"] >= 15:
        suggestions.append("Review product quality, sizing and return reasons")
    if row["Complaint_Rate"] >= 10:
        suggestions.append("Group complaints and fix the most repeated issue")
    if row["Negative_Review_Rate"] >= 30:
        suggestions.append("Read negative reviews and improve product information")
    if row["Avg_Rating"] > 0 and row["Avg_Rating"] < 3.5:
        suggestions.append("Investigate customer experience and supplier quality")
    if not suggestions:
        suggestions.append("Continue monitoring; no major warning from current indicators")
    return "; ".join(suggestions)


def load_data():
    if not DATA_FILE.exists():
        return pd.DataFrame(columns=REQUIRED)
    try:
        df = pd.read_csv(DATA_FILE)
        if not all(c in df.columns for c in REQUIRED):
            return pd.DataFrame(columns=REQUIRED)
        return df
    except Exception:
        return pd.DataFrame(columns=REQUIRED)


@app.route("/")
def dashboard():
    raw = load_data()
    if raw.empty:
        return render_template("index.html", empty=True, total=0, high=0, avg=0,
                               products=[], high_products=[], categories=[])
    analyzed = analyze_products(raw)
    high = int((analyzed["Risk_Level"] == "High").sum())
    avg = round(float(analyzed["Risk_Score"].mean()), 1)
    products = analyzed.sort_values("Risk_Score", ascending=False).to_dict("records")
    categories = (analyzed.groupby("Category")["Risk_Score"].mean()
                  .round(1).sort_values(ascending=False).to_dict())
    return render_template("index.html", empty=False, total=len(analyzed), high=high,
                           avg=avg, products=products, high_products=products[:5],
                           categories=categories)


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Choose a CSV file first.", "error")
        return redirect(url_for("dashboard"))
    if not file.filename.lower().endswith(".csv"):
        flash("Only CSV files are accepted.", "error")
        return redirect(url_for("dashboard"))
    try:
        df = pd.read_csv(file)
        missing = [c for c in REQUIRED if c not in df.columns]
        if missing:
            flash("CSV is missing required columns: " + ", ".join(missing), "error")
            return redirect(url_for("dashboard"))
        # Save only the expected columns; preserve user-supplied observations.
        df[REQUIRED].to_csv(DATA_FILE, index=False)
        flash(f"Imported {len(df)} product records successfully.", "success")
    except Exception as exc:
        flash(f"Could not read CSV: {exc}", "error")
    return redirect(url_for("dashboard"))


@app.route("/product/<int:index>")
def product_detail(index):
    raw = load_data()
    if raw.empty or index < 0 or index >= len(raw):
        flash("Product record not found.", "error")
        return redirect(url_for("dashboard"))
    analyzed = analyze_products(raw).reset_index(drop=True)
    product = analyzed.iloc[index].to_dict()
    return render_template("product.html", p=product)


@app.route("/download-template")
def download_template():
    from flask import send_file
    template = DATA_DIR / "product_data_collection_template.csv"
    if not template.exists():
        pd.DataFrame(columns=REQUIRED).to_csv(template, index=False)
    return send_file(template, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)
