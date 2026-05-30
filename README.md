# 🚀 Web Scraping Dashboard

A complete web scraping dashboard built with Flask, featuring a modern web interface to manage and run multiple scrapers.

---

# 🌐 Run the Main Dashboard Server

Start the main Flask web server that connects all scrapers to the browser-based dashboard:

```bash
python server.py
```

Once the server is running, open your browser and navigate to:

```text
http://127.0.0.1:5000
```

### 🛑 Stop the Server

To stop the Flask server, press:

```text
CTRL + C
```

inside the terminal window.

---

# 💻 Run Scrapers Individually

Each scraper can also run independently from the terminal without using the web interface.

## 📍 Google Maps Scraper

```bash
python scrapers/google_maps.py
```

## 📒 Yellow Pages Egypt Scraper

```bash
python scrapers/yellowpages_eg.py
```

## 🌍 Gulf Yellow Pages Scraper

```bash
python scrapers/yellowpages_gulf.py
```

## 🍽️ Zomato Restaurants Scraper

```bash
python scrapers/zomato.py
```

## 🛍️ Maroof Saudi Stores Scraper

```bash
python scrapers/maroof.py
```

Each scraper includes a built-in test mode and will print JSON results directly in the terminal.

---

# 📦 Install Dependencies

Install all required Python packages using:

```bash
pip install -r requirements.txt
```

---

# 🔍 View Installed Packages

To see all currently installed packages and their versions:

```bash
pip list
```

---

# 🛠️ Tech Stack

* Python
* Flask
* BeautifulSoup
* Requests
* Selenium / Playwright (if used)
* JSON APIs

---

# ✨ Features

* Modern Flask Dashboard UI
* Multiple Scrapers in One Project
* JSON Output Support
* Easy Testing & Debugging
* Modular Scraper Architecture
* Beginner-Friendly Setup

---
