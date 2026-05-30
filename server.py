import os
import time
import threading
import pandas as pd
from io import BytesIO
from flask import Flask, request, jsonify, render_template, Response, send_file
from scrapers.google_maps import scrape_google_maps
from scrapers.yellowpages_eg import scrape_yellowpages_eg
from scrapers.yellowpages_gulf import scrape_yellowpages_gulf
from scrapers.zomato import scrape_zomato
from scrapers.maroof import scrape_maroof

# Initialize Flask app
# We configure templates and static directories explicitly
app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

# Global state
is_running = False
global_results = []
global_logs = []
scraper_thread = None

def add_log(message):
    """Adds a log message to the global list with a timestamp."""
    timestamp = time.strftime("%H:%M:%S")
    formatted_msg = f"[{timestamp}] {message}"
    global_logs.append(formatted_msg)
    print(formatted_msg)

def scraper_runner(source, query, country, limit, headless):
    """The target function for the background scraper thread."""
    global is_running, global_results, global_logs
    is_running = True
    global_results = []
    global_logs = []

    def progress_callback(msg):
        add_log(msg)

    add_log(f"Starting scraper thread... Target: {source.upper()} | Query: '{query}' | Limit: {limit}")
    
    try:
        if source == "google_maps":
            global_results = scrape_google_maps(query, limit, progress_callback)
        elif source == "yellowpages_eg":
            global_results = scrape_yellowpages_eg(query, limit, progress_callback)
        elif source == "yellowpages_gulf":
            global_results = scrape_yellowpages_gulf(query, country, limit, progress_callback)
        elif source == "zomato":
            global_results = scrape_zomato(query, country, limit, headless, progress_callback)
        elif source == "maroof":
            global_results = scrape_maroof(query, limit, headless, progress_callback)
        else:
            add_log(f"Error: Unknown scraping source '{source}'")
        
        add_log(f"Scraper thread finished! Retrieved {len(global_results)} listings.")
    except Exception as e:
        add_log(f"Fatal error in scraper runner: {e}")
    finally:
        is_running = False

@app.route("/")
def index():
    """Serves the main dashboard page."""
    return render_template("index.html")

@app.route("/api/start", methods=["POST"])
def start_scraper():
    """API endpoint to start a scraper in the background."""
    global is_running, scraper_thread
    
    if is_running:
        return jsonify({"success": False, "error": "A scraper is already running."}), 400
        
    data = request.json or {}
    source = data.get("source")
    query = data.get("query")
    country = data.get("country", "Saudi Arabia")
    limit = int(data.get("limit", 10))
    headless = data.get("headless", True)
    
    if not source or not query:
        return jsonify({"success": False, "error": "Missing required fields: 'source' and 'query'"}), 400

    # Start the scraper in a separate background thread
    scraper_thread = threading.Thread(
        target=scraper_runner,
        args=(source, query, country, limit, headless),
        daemon=True
    )
    scraper_thread.start()
    
    return jsonify({"success": True, "message": "Scraper started successfully."})

@app.route("/api/status", methods=["GET"])
def get_status():
    """API endpoint to get the current execution status."""
    global is_running
    return jsonify({
        "is_running": is_running,
        "results_count": len(global_results)
    })

@app.route("/api/results", methods=["GET"])
def get_results():
    """API endpoint to get currently scraped listings."""
    global global_results
    return jsonify(global_results)

@app.route("/api/logs", methods=["GET"])
def stream_logs():
    """Server-Sent Events endpoint to stream scraper logs to the frontend terminal."""
    def event_stream():
        # Keep track of which logs have been sent to this specific client
        sent_count = 0
        while True:
            if sent_count < len(global_logs):
                # Send next log message
                log_data = global_logs[sent_count]
                yield f"data: {log_data}\n\n"
                sent_count += 1
            else:
                # If scraping has finished and all logs are sent, slow down polling
                if not is_running and sent_count >= len(global_logs):
                    time.sleep(1.0)
                else:
                    time.sleep(0.1)
    
    return Response(event_stream(), mimetype="text/event-stream")

@app.route("/api/export", methods=["GET"])
def export_data():
    """API endpoint to export scraped data as Excel or CSV."""
    global global_results
    
    if not global_results:
        return jsonify({"error": "No data available to export."}), 400
        
    format_type = request.args.get("format", "excel").lower()
    
    # Standardize field names for the spreadsheet header
    df = pd.DataFrame(global_results)
    df.rename(columns={
        "name": "Business Name",
        "phone": "Phone / Contact",
        "address": "Address / Location",
        "website": "Official Website",
        "rating": "Rating",
        "reviews_count": "Reviews / Verification Status",
        "category": "Category / Cuisines",
        "url": "Profile URL",
        "source": "Source Platform"
    }, inplace=True)
    
    if format_type == "csv":
        # Export as CSV
        csv_data = df.to_csv(index=False, encoding="utf-8-sig")
        buffer = BytesIO()
        buffer.write(csv_data.encode("utf-8-sig"))
        buffer.seek(0)
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"scraped_leads_{time.strftime('%Y%m%d_%H%M%S')}.csv",
            mimetype="text/csv"
        )
    else:
        # Export as beautiful formatted Excel
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Leads", index=False)
            
            # Format workbook structure
            workbook = writer.book
            worksheet = writer.sheets["Leads"]
            
            # Auto-adjust column widths for premium feel
            for col in worksheet.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = col[0].column_letter
                worksheet.column_dimensions[col_letter].width = max(max_len + 3, 12)
                
        buffer.seek(0)
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"scraped_leads_{time.strftime('%Y%m%d_%H%M%S')}.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

if __name__ == "__main__":
    # Ensure static and templates folders exist
    os.makedirs("templates", exist_ok=True)
    os.makedirs("static/css", exist_ok=True)
    os.makedirs("static/js", exist_ok=True)
    
    print("Starting Flask Web Scraper App Server on http://127.0.0.1:5000 ...")
    app.run(host="127.0.0.1", port=5000, debug=True)
