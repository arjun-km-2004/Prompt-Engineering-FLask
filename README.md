# Flask Stock Market Insights API

A beginner-friendly Flask REST API that surfaces company information, live market data, historical quotes, and analytical insights powered by the Yahoo Finance API via [`yfinance`](https://github.com/ranaroussi/yfinance).

## Features

- Clean Flask project with four ready-to-use JSON endpoints
- Fetches data directly from Yahoo Finance via `yfinance`
- Provides beginner-friendly analytical metrics (average close, volatility, trend)
- Structured for easy deployment on any server or for GitHub upload

## Project Structure

```
├── app.py               # Flask application with all endpoints
├── requirements.txt     # Python dependencies
├── run_app.ps1          # Helper script to install deps + launch Flask server
├── README.md            # Project documentation (this file)
└── .vscode/
    └── launch.json      # VS Code config to run PowerShell scripts quickly
```

## Prerequisites

- Python 3.10+
- pip (Python package manager)

## Setup Instructions

1. **Clone / download** this repository.
2. (Optional) **Create a virtual environment**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # On Windows
   # source .venv/bin/activate  # On macOS/Linux
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the Flask app**:
   ```bash
   python app.py
   ```
5. The API will be available at `http://127.0.0.1:5000`.

Visiting the root (`/`) now returns a JSON "dashboard" summarizing every endpoint, HTTP method, example URL, and sample payload. Use it as a quick reference when exploring the API.

### Optional: One-command PowerShell runner

If you are on Windows and want to automate steps 3–4, use the provided script:

```powershell
.\run_app.ps1
```

You can also point to a specific Python interpreter or requirements file:

```powershell
.\run_app.ps1 -PythonPath "C:\\Path\\to\\python.exe" -RequirementsFile "requirements.txt"
```

The script runs `pip install -r requirements.txt` and then `python app.py`, echoing progress in the terminal. Visual Studio Code users can launch PowerShell scripts directly using the `.vscode/launch.json` configuration (Command Palette → "Run and Debug" → "PowerShell: Launch Current File").

## API Endpoints

### 1. Company Information
- **Route**: `GET /company-info?symbol=AAPL`
- **Response**: Company name, business summary, industry, sector, key officers.

### 2. Market Data
- **Route**: `GET /market-data?symbol=MSFT`
- **Response**: Market state, current price, price & percentage change, key metrics.

### 3. Historical Market Data
- **Route**: `POST /historical-data`
- **Body**:
  ```json
  {
    "symbol": "GOOGL",
    "start_date": "2024-01-01",
    "end_date": "2024-02-01"
  }
  ```
- **Response**: Array of daily OHLCV records for the given range.

### 4. Analytical Insights
- **Route**: `POST /analysis`
- **Body**: Same as historical endpoint payload.
- **Response**: Average close price, volatility (std dev of daily returns), trend label, and a human-readable insight.

## Error Handling
- Missing query parameters or payloads return `400` with helpful error messages.
- Empty datasets return `404` with guidance to adjust the request.
- All responses are JSON-formatted for easy integration.

## Notes
- Yahoo Finance throttling applies. Avoid excessive requests in a short time span.
- For production usage, configure environment variables and disable `debug=True` in `app.py`.

Happy coding! 🚀
