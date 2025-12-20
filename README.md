# Automated Invoice Processing & Financial ETL Pipeline

A  Python automation pipeline that eliminates manual data entry for expense tracking. This tool integrates **Gmail (IMAP)**, **Google Gemini AI**, and **Google Sheets** to automatically extract, structure, and save financial data from invoice attachments.


---

##  Architecture Overview

The system follows a standard **ETL (Extract, Transform, Load)** workflow:

1.  **Gmail Inbox:** The script connects via IMAP to monitor specific sender emails.
2.  **Attachment Extraction:** It pulls attachments (Images or PDFs) from the emails.
3.  **Conversion:**
    * If the file is a **PDF**, it uses `pdf2image` to convert it into a readable image format.
    * If it is an **Image**, it processes it directly.
4.  **AI Analysis (Gemini Vision):** The image is sent to **Google Gemini 1.5 Flash**, which extracts fields like Vendor, Date, Category, and Total.
5.  **Data Loading:** The structured data is saved into a specific tab in **Google Sheets** based on the user configuration.

---
**Flow:**
* **Extract:** Fetches emails from specific users via IMAP.
* **Transform:** Converts PDFs to images and uses **Google Gemini 1.5 Flash** to extract structured fields (Vendor, Date, Category, Total).
* **Load:** Saves the clean data into user-specific tabs in Google Sheets.

---

## 📂 Project Structure

```bash
.
├── main.py                # Core application logic & ETL pipeline
├── credentials.json       # Google Service Account Key (Not in repo)
├── app.log                # Runtime logs
├── requirements.txt       # Python dependencies
└── README.md              # Project documentation
```

---

## ⚙️ Installation

### 1. Python Dependencies
Install the required libraries:
```bash
pip install imap-tools google-generativeai gspread oauth2client pdf2image pillow typing-extensions
```

### 2. External Dependencies (Poppler)
This project uses `pdf2image`, which requires **Poppler** to convert PDF files.

* **Linux (Debian/Ubuntu):**
    ```bash
    sudo apt install poppler-utils
    ```
* **Windows:**
    1.  Download the latest release from [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases/).
    2.  Extract the zip file.
    3.  Update the `POPPLER_PATH` variable in `main.py` to point to the `bin` folder (e.g., `C:\Program Files\poppler\bin`).
* **Mac:**
    ```bash
    brew install poppler
    ```

---

##  Configuration

### 1. Environment Variables
Create a `.env` file or set the following variables in your system.

| Variable | Description |
| :--- | :--- |
| `EMAIL_USER` | Your Gmail address |
| `EMAIL_PASS` | Your Gmail **App Password** (Not your login password) |
| `GOOGLE_API_KEY` | Your Google Gemini API Key |

> ** Security Note:** Never commit your actual passwords or API keys to GitHub. Use `.gitignore` to exclude your `.env` file.

### 2. Google Sheets Setup

**Step A: Master Spreadsheet**
1.  Create a new Google Sheet.
2.  Copy the **Spreadsheet ID** from the URL:
    `https://docs.google.com/spreadsheets/d/COPY_THIS_ID/edit`
3.  Paste this ID into `main.py` as `MASTER_SHEET_ID`.

**Step B: The "Users" Tab (Required)**
Create a worksheet tab named **`Users`** with the following exact headers in Row 1:

| Email | Status | Sheet_Name |
| :--- | :--- | :--- |
| `client@example.com` | `active` | `Client_Expenses` |
| `boss@company.com` | `inactive` | `Boss_Expenses` |

* **Email:** The sender's email address to monitor.
* **Status:** Must be `active` to process emails.
* **Sheet_Name:** The name of the tab where their expenses will be saved.

### 3. Google Cloud Service Account
1.  Go to the [Google Cloud Console](https://console.cloud.google.com/).
2.  Create a new project and enable **Google Sheets API** and **Google Drive API**.
3.  Create a **Service Account** and download the JSON key.
4.  Rename the file to `credentials.json` and place it in the project root.
5.  **Crucial:** Open your Master Google Sheet, click **Share**, and invite the `client_email` address found inside your `credentials.json` as an **Editor**.

---

## Usage

Run the script manually:
```bash
python main.py
```

*The script will scan the inbox, identify new receipts, process them via Gemini, and update the spreadsheet logs.*

---

