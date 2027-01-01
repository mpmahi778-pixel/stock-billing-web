# StockFlow POS — Full-Stack Stock & Billing Management System

A full-stack inventory tracking and point-of-sale billing web application built with **Python, Flask, SQLite, and HTML/CSS**. Originally developed as a CLI database project and refactored into a responsive multi-route web dashboard with session authentication, real-time stock deduction, low-stock alerts, and restock forecasting.

## Screenshots

### Admin Login
![Login](screenshots/login.png)

### Dashboard & Point-of-Sale Billing
![Dashboard](screenshots/dashboard-top.png)

### Inventory & Restock Forecast
![Inventory](screenshots/inventory-table.png)

### Transaction & Bill History
![Bill History](screenshots/bills.png)

## Key Features
* **Session-Protected Admin Login:** Environment-configurable admin password (`STOCK_ADMIN_PASSWORD`) using Flask sessions.
* **Point-of-Sale Billing Engine:** Validates available inventory, calculates bill totals, deducts stock atomically, and logs date-stamped transactions into SQLite.
* **Predictive Restock Forecasting:** Calculates estimated days until stock depletion (`qty / avg_consumption`) and highlights low-stock items (<= 25 units).
* **Search & Inventory Management:** Filter products by code, name, or brand, add new stock with 10-digit dealer phone validation, and track daily/all-time revenue.

## Tech Stack
* **Backend:** Python, Flask, SQLite3 (Parameterized SQL queries)
* **Frontend:** HTML5, Jinja2 Templates, Custom Responsive CSS

## Run Locally

1. **Clone the repository**
   ```bash
   git clone https://github.com/mpmahi778-pixel/stock-billing-web.git
   cd stock-billing-web
