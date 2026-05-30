document.addEventListener("DOMContentLoaded", () => {
    // DOM Elements
    const scraperForm = document.getElementById("scraper-form");
    const sourceSelect = document.getElementById("source-select");
    const countryGroup = document.getElementById("country-group");
    const countrySelect = document.getElementById("country-select");
    const keywordInput = document.getElementById("keyword-input");
    const limitInput = document.getElementById("limit-input");
    const headlessToggle = document.getElementById("headless-toggle");
    
    const startBtn = document.getElementById("start-btn");
    const statusVal = document.getElementById("status-val");
    const countVal = document.getElementById("count-val");
    
    const terminalBody = document.getElementById("terminal-body");
    const tableBody = document.getElementById("table-body");
    const tableSearch = document.getElementById("table-search");
    
    const exportExcelBtn = document.getElementById("export-excel-btn");
    const exportCsvBtn = document.getElementById("export-csv-btn");

    let eventSource = null;
    let statusInterval = null;
    let allLeads = []; // Cache to store scraped results for client-side filtering

    // 1. Handle UI conditional formatting based on platform selection
    function handleSourceChange() {
        const val = sourceSelect.value;
        if (val === "yellowpages_eg") {
            // Egypt Yellow Pages is Egypt-only
            countryGroup.style.display = "none";
            countrySelect.value = "Egypt";
        } else if (val === "maroof") {
            // Maroof is Saudi Arabia-only
            countryGroup.style.display = "none";
            countrySelect.value = "Saudi Arabia";
        } else {
            // Show country group for Google Maps, GulfYP, Zomato
            countryGroup.style.display = "block";
        }
    }
    sourceSelect.addEventListener("change", handleSourceChange);
    handleSourceChange(); // Initial trigger

    // Helper: Add log line to console terminal
    function appendTerminalLine(text, type = "") {
        // Remove old cursor line
        const cursor = terminalBody.querySelector(".blinking-cursor")?.parentElement;
        if (cursor) {
            cursor.remove();
        }

        const line = document.createElement("div");
        line.className = "console-line";
        if (type) {
            line.classList.add(type);
        }
        line.innerText = text;
        terminalBody.appendChild(line);

        // Re-append blinking cursor line
        const newCursor = document.createElement("div");
        newCursor.className = "console-line";
        newCursor.innerHTML = '<span class="blinking-cursor"></span>';
        terminalBody.appendChild(newCursor);

        // Autoscroll terminal
        terminalBody.scrollTop = terminalBody.scrollHeight;
    }

    // Helper: Clear console terminal
    function clearTerminal() {
        terminalBody.innerHTML = "";
    }

    // 2. Initialize logs SSE stream
    function startLogStream() {
        if (eventSource) {
            eventSource.close();
        }

        clearTerminal();
        appendTerminalLine("[LeadSphere] Connecting to live log server stream...", "system");

        eventSource = new EventSource("/api/logs");
        
        eventSource.onmessage = (event) => {
            let lineText = event.data;
            let type = "";
            
            // Format log lines based on content
            if (lineText.toLowerCase().includes("error") || lineText.toLowerCase().includes("fatal") || lineText.toLowerCase().includes("fail")) {
                type = "error";
            } else if (lineText.toLowerCase().includes("completed") || lineText.toLowerCase().includes("finished") || lineText.toLowerCase().includes("success")) {
                type = "success";
            } else if (lineText.startsWith("[")) {
                type = "system";
            }
            
            appendTerminalLine(lineText, type);
        };

        eventSource.onerror = (err) => {
            console.error("SSE stream error", err);
            appendTerminalLine("[System Error] Server event log stream disconnected.", "error");
            eventSource.close();
        };
    }

    // 3. Populate Results Table
    function renderTable(leads) {
        tableBody.innerHTML = "";
        
        if (leads.length === 0) {
            tableBody.innerHTML = `
                <tr id="empty-row">
                    <td colspan="9">
                        <div class="empty-state">
                            <svg width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                                <path stroke-linecap="round" stroke-linejoin="round" d="M20.25 7.5l-.625 10.632a2.25 2.25 0 01-2.247 2.118H6.622a2.25 2.25 0 01-2.247-2.118L3.75 7.5m8.25 3v6.75m0 0l-3-3m3 3l3-3M3.375 7.5h17.25c.621 0 1.125-.504 1.125-1.125v-1.5c0-.621-.504-1.125-1.125-1.125H3.375c-.621 0-1.125.504-1.125 1.125v1.5c0 .621.504 1.125 1.125 1.125z"></path>
                            </svg>
                            <p>No matching results found.</p>
                        </div>
                    </td>
                </tr>
            `;
            return;
        }

        leads.forEach(lead => {
            const row = document.createElement("tr");
            
            // Format website link
            const websiteCell = lead.website && lead.website.startsWith("http") 
                ? `<a href="${lead.website}" target="_blank" title="${lead.website}">Visit Store ↗</a>` 
                : `<span style="color: var(--text-muted);">None</span>`;
            
            // Format phone number
            const phoneText = lead.phone ? lead.phone : "Not listed";
            
            // Format rating styling
            const ratingVal = lead.rating && lead.rating !== "N/A" 
                ? `<span style="color: #f59e0b; font-weight:600;">★ ${lead.rating}</span>` 
                : `<span style="color: var(--text-muted);">N/A</span>`;

            row.innerHTML = `
                <td style="font-weight: 600; color: #fff;" title="${lead.name}">${lead.name}</td>
                <td title="${phoneText}">${phoneText}</td>
                <td title="${lead.address}">${lead.address}</td>
                <td>${websiteCell}</td>
                <td>${ratingVal}</td>
                <td title="${lead.reviews_count}">${lead.reviews_count}</td>
                <td title="${lead.category}">${lead.category}</td>
                <td><span style="font-size: 0.8rem; background: rgba(56, 189, 248, 0.1); color: #38bdf8; padding: 2px 6px; border-radius: 4px;">${lead.source}</span></td>
                <td><a href="${lead.url}" target="_blank" style="font-size: 0.82rem;">Map/Profile</a></td>
            `;
            tableBody.appendChild(row);
        });
    }

    // 4. Fetch Results and update table
    function fetchResults() {
        fetch("/api/results")
            .then(res => res.json())
            .then(data => {
                allLeads = data;
                renderTable(allLeads);
                countVal.innerText = allLeads.length;
                
                // Toggle Export Button states based on results
                if (allLeads.length > 0) {
                    exportExcelBtn.removeAttribute("disabled");
                    exportCsvBtn.removeAttribute("disabled");
                } else {
                    exportExcelBtn.setAttribute("disabled", "true");
                    exportCsvBtn.setAttribute("disabled", "true");
                }
            })
            .catch(err => {
                console.error("Error fetching scraper results", err);
                appendTerminalLine("[Error] Failed to fetch scraped results from server.", "error");
            });
    }

    // 5. Poll scraper thread status
    function startPollingStatus() {
        if (statusInterval) {
            clearInterval(statusInterval);
        }

        statusInterval = setInterval(() => {
            fetch("/api/status")
                .then(res => res.json())
                .then(data => {
                    countVal.innerText = data.results_count;

                    if (!data.is_running) {
                        // Scraper has completed!
                        clearInterval(statusInterval);
                        statusVal.innerText = "COMPLETED";
                        statusVal.style.color = "var(--accent-emerald)";
                        
                        startBtn.removeAttribute("disabled");
                        startBtn.innerHTML = `
                            <svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                                <path stroke-linecap="round" stroke-linejoin="round" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"></path>
                                <path stroke-linecap="round" stroke-linejoin="round" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                            </svg>
                            Start Scraping
                        `;
                        
                        appendTerminalLine("[LeadSphere] Scraper finished successfully. Updating Leads Grid...", "success");
                        fetchResults();

                        if (eventSource) {
                            eventSource.close();
                        }
                    }
                })
                .catch(err => {
                    console.error("Error polling server status", err);
                });
        }, 1000);
    }

    // 6. Handle form submit (Start Scraper)
    scraperForm.addEventListener("submit", (e) => {
        e.preventDefault();
        
        const payload = {
            source: sourceSelect.value,
            query: keywordInput.value,
            country: countrySelect.value,
            limit: parseInt(limitInput.value),
            headless: headlessToggle.checked
        };

        // UI state lock
        startBtn.setAttribute("disabled", "true");
        startBtn.innerHTML = `
            <svg style="animation: spin 1s linear infinite; margin-right: 8px;" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 1121.21 7.89H18v3z"></path>
            </svg>
            Scraping...
        `;
        
        statusVal.innerText = "SCRAPING";
        statusVal.style.color = "var(--accent-cyan)";
        
        // Disable exports during scrape
        exportExcelBtn.setAttribute("disabled", "true");
        exportCsvBtn.setAttribute("disabled", "true");

        // Clear table and show scraping row
        tableBody.innerHTML = `
            <tr>
                <td colspan="9">
                    <div style="text-align:center; padding:3rem; color:var(--accent-cyan); font-weight:600;">
                        <svg style="animation: spin 2s linear infinite; margin-bottom:12px; color: var(--accent-cyan);" width="36" height="36" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 1121.21 7.89H18v3z"></path>
                        </svg>
                        <p>Scraper active in background thread. Watching terminal logs for progress...</p>
                    </div>
                </td>
            </tr>
        `;

        // Start server request
        fetch("/api/start", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                startLogStream();
                startPollingStatus();
            } else {
                appendTerminalLine(`[Error] Failed to start scraper: ${data.error}`, "error");
                resetUI();
            }
        })
        .catch(err => {
            console.error("Error starting scraper", err);
            appendTerminalLine(`[Error] Server connection failed.`, "error");
            resetUI();
        });
    });

    function resetUI() {
        startBtn.removeAttribute("disabled");
        startBtn.innerText = "Start Scraping";
        statusVal.innerText = "READY";
        statusVal.style.color = "var(--text-muted)";
    }

    // 7. Client-side Real-time Search Filtering on leads table
    tableSearch.addEventListener("input", (e) => {
        const query = e.target.value.toLowerCase().trim();
        if (!query) {
            renderTable(allLeads);
            return;
        }

        // Filter items
        const filtered = allLeads.filter(lead => {
            return (
                lead.name.toLowerCase().includes(query) ||
                (lead.phone && lead.phone.toLowerCase().includes(query)) ||
                lead.address.toLowerCase().includes(query) ||
                (lead.website && lead.website.toLowerCase().includes(query)) ||
                lead.category.toLowerCase().includes(query) ||
                lead.source.toLowerCase().includes(query)
            );
        });
        
        renderTable(filtered);
    });

    // 8. Handle Spreadsheet Exports
    exportExcelBtn.addEventListener("click", () => {
        window.location.href = "/api/export?format=excel";
    });

    exportCsvBtn.addEventListener("click", () => {
        window.location.href = "/api/export?format=csv";
    });
});

// CSS spin animation helper injected
const style = document.createElement('style');
style.innerHTML = `
@keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}
`;
document.head.appendChild(style);
