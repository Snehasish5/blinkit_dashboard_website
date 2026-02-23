from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import csv
import os
from collections import Counter, defaultdict
from typing import Optional

app = FastAPI(title="BlinkIT Grocery Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_PATH = os.path.join(os.path.dirname(__file__), "data.csv")

def load_data(
    fat_content: Optional[str] = None,
    item_type: Optional[str] = None,
    location: Optional[str] = None,
    outlet_size: Optional[str] = None,
    outlet_type: Optional[str] = None,
):
    rows = []
    with open(DATA_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if fat_content and row["Item Fat Content"] != fat_content:
                continue
            if item_type and row["Item Type"] != item_type:
                continue
            if location and row["Outlet Location Type"] != location:
                continue
            if outlet_size and row["Outlet Size"] != outlet_size:
                continue
            if outlet_type and row["Outlet Type"] != outlet_type:
                continue
            rows.append(row)
    return rows

# Health check
@app.get("/health")
@app.head("/health")
def health_check():
    return {"status": "ok"}

# Filter options
@app.get("/api/filters")
def get_filters():
    rows = load_data()
    return {
        "fat_content": sorted(set(r["Item Fat Content"] for r in rows)),
        "item_types": sorted(set(r["Item Type"] for r in rows)),
        "locations": sorted(set(r["Outlet Location Type"] for r in rows)),
        "outlet_sizes": sorted(set(r["Outlet Size"] for r in rows if r["Outlet Size"])),
        "outlet_types": sorted(set(r["Outlet Type"] for r in rows)),
    }

# KPIs
@app.get("/api/kpis")
def get_kpis(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    if not rows:
        return {"total_items": 0, "total_sales": 0, "avg_rating": 0, "avg_item_weight": 0}
    
    total_sales = sum(float(r["Sales"]) for r in rows)
    avg_rating = sum(float(r["Rating"]) for r in rows) / len(rows)
    weights = [float(r["Item Weight"]) for r in rows if r["Item Weight"]]
    avg_weight = sum(weights) / len(weights) if weights else 0
    
    return {
        "total_items": len(rows),
        "total_sales": round(total_sales, 2),
        "avg_rating": round(avg_rating, 2),
        "avg_item_weight": round(avg_weight, 2),
    }

# Sales by outlet type
@app.get("/api/sales-by-outlet-type")
def sales_by_outlet_type(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    sales = defaultdict(float)
    counts = Counter()
    
    for r in rows:
        sales[r["Outlet Type"]] += float(r["Sales"])
        counts[r["Outlet Type"]] += 1
    
    labels = sorted(sales.keys())
    return {
        "labels": labels,
        "sales": [round(sales[l], 2) for l in labels],
        "items": [counts[l] for l in labels],
    }

# Sales by item type
@app.get("/api/sales-by-item-type")
def sales_by_item_type(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    sales = defaultdict(float)
    
    for r in rows:
        sales[r["Item Type"]] += float(r["Sales"])
    
    # Top 10 categories
    sorted_items = sorted(sales.items(), key=lambda x: x[1], reverse=True)[:10]
    labels = [x[0] for x in sorted_items]
    values = [round(x[1], 2) for x in sorted_items]
    
    return {"labels": labels, "sales": values}

# Sales by location tier
@app.get("/api/sales-by-location")
def sales_by_location(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    sales = defaultdict(float)
    counts = Counter()
    
    for r in rows:
        sales[r["Outlet Location Type"]] += float(r["Sales"])
        counts[r["Outlet Location Type"]] += 1
    
    labels = sorted(sales.keys())
    return {
        "labels": labels,
        "sales": [round(sales[l], 2) for l in labels],
        "items": [counts[l] for l in labels],
    }

# Fat content distribution
@app.get("/api/fat-content-split")
def fat_content_split(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    sales = defaultdict(float)
    counts = Counter()
    
    for r in rows:
        sales[r["Item Fat Content"]] += float(r["Sales"])
        counts[r["Item Fat Content"]] += 1
    
    labels = sorted(sales.keys())
    return {
        "labels": labels,
        "sales": [round(sales[l], 2) for l in labels],
        "items": [counts[l] for l in labels],
    }

# Outlet size performance
@app.get("/api/outlet-size-performance")
def outlet_size_performance(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    sales = defaultdict(float)
    ratings = defaultdict(list)
    
    for r in rows:
        if r["Outlet Size"]:
            sales[r["Outlet Size"]] += float(r["Sales"])
            ratings[r["Outlet Size"]].append(float(r["Rating"]))
    
    size_order = ["Small", "Medium", "High"]
    labels = [s for s in size_order if s in sales]
    
    return {
        "labels": labels,
        "sales": [round(sales[l], 2) for l in labels],
        "avg_rating": [round(sum(ratings[l])/len(ratings[l]), 2) if ratings[l] else 0 for l in labels],
    }

# Sales trend by year
@app.get("/api/sales-by-year")
def sales_by_year(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    sales_by_yr = defaultdict(float)
    
    for r in rows:
        year = r["Outlet Establishment Year"]
        sales_by_yr[year] += float(r["Sales"])
    
    labels = sorted(sales_by_yr.keys())
    return {
        "labels": labels,
        "sales": [round(sales_by_yr[l], 2) for l in labels],
    }

# Item visibility vs sales
@app.get("/api/visibility-analysis")
def visibility_analysis(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    
    # Bin visibility into ranges
    visibility_bins = {"0-0.05": [], "0.05-0.10": [], "0.10-0.15": [], "0.15-0.20": [], "0.20+": []}
    
    for r in rows:
        vis = float(r["Item Visibility"])
        sales = float(r["Sales"])
        
        if vis < 0.05:
            visibility_bins["0-0.05"].append(sales)
        elif vis < 0.10:
            visibility_bins["0.05-0.10"].append(sales)
        elif vis < 0.15:
            visibility_bins["0.10-0.15"].append(sales)
        elif vis < 0.20:
            visibility_bins["0.15-0.20"].append(sales)
        else:
            visibility_bins["0.20+"].append(sales)
    
    labels = list(visibility_bins.keys())
    avg_sales = [round(sum(v)/len(v), 2) if v else 0 for v in visibility_bins.values()]
    
    return {"labels": labels, "avg_sales": avg_sales}

# Rating distribution
@app.get("/api/rating-distribution")
def rating_distribution(
    fat_content: Optional[str] = Query(None),
    item_type: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    outlet_size: Optional[str] = Query(None),
    outlet_type: Optional[str] = Query(None),
):
    rows = load_data(fat_content, item_type, location, outlet_size, outlet_type)
    rating_counts = Counter()
    
    for r in rows:
        rating = int(float(r["Rating"]))
        rating_counts[rating] += 1
    
    labels = sorted(rating_counts.keys())
    return {
        "labels": [f"{l} Star" for l in labels],
        "counts": [rating_counts[l] for l in labels],
    }

# Serve frontend
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
@app.head("/")
def serve_frontend():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)