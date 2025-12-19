import os
import json
import io
import typing_extensions
from imap_tools import MailBox, AND
import google.generativeai as genai
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from pdf2image import convert_from_bytes
from PIL import Image
import logging




# --- CONFIGURATION ---
IMAP_SERVER = 'imap.gmail.com'
EMAIL_USER = os.environ.get("EMAIL_USER")
EMAIL_PASS = os.environ.get("EMAIL_PASS")
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
POPPLER_PATH = None 

# Setup Gemini
genai.configure(api_key=GOOGLE_API_KEY)

# Setup Sheets
scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
gc = gspread.authorize(creds)
MASTER_SHEET_ID = "your_master_sheet_id_here" 
sh = gc.open_by_key(MASTER_SHEET_ID)

class ExpenseItem(typing_extensions.TypedDict):
    Vendor: str
    Date: str
    Total_Amount: str
    Category: str
    Summary: str

def get_user_config():
    """Reads the 'Users' tab to build a directory of allowed clients."""
    try:
        users_worksheet = sh.worksheet("Users")
        records = users_worksheet.get_all_records()
        user_map = {}
        print("--- LOADING USER CONFIG ---")
        for i, r in enumerate(records):
            email = str(r.get('Email', '')).lower().strip()
            status = str(r.get('Status', '')).lower().strip()
            sheet_name = str(r.get('Sheet_Name', '')).strip()
            
            if status == 'active' and email:
                user_map[email] = sheet_name
                print(f"   User Loaded: {email} -> {sheet_name}")
        print("---------------------------")
        return user_map
    except Exception as e:
        print(f"❌ Error loading Users tab: {e}")
        return {}

def get_existing_ids(sheet_name):
    """Fetches the list of Message UIDs from Column G to prevent duplicates."""
    try:
        ws = sh.worksheet(sheet_name)
        # Assuming UIDs are in Column 7 (G)
        # We fetch all values in column G to verify
        try:
            ids = ws.col_values(7) # Column 7 is 'Message_ID'
            return set(ids)
        except:
            return set()
    except gspread.WorksheetNotFound:
        return set()

def analyze_image_with_gemini(image_data):
    try:
        # Find working model
        model_name = 'models/gemini-1.5-flash'
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods and 'flash' in m.name:
                model_name = m.name
                break
        
        model = genai.GenerativeModel(model_name)
        prompt = """
        You are an expert accountant. Analyze this receipt/invoice image.
        Extract the Vendor, Date, Total Amount, Category, and Summary.
        Return the result as valid JSON.
        """
        img = Image.open(io.BytesIO(image_data))
        response = model.generate_content(
            [prompt, img],
            generation_config={
                "response_mime_type": "application/json",
                "response_schema": ExpenseItem
            }
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"Gemini Error: {e}")
        return {}

def process_emails():
    user_map = get_user_config()
    if not user_map: return

    print(f"🚀 STARTING ROBUST MODE. Checking {len(user_map)} clients...")
    
    with MailBox(IMAP_SERVER).login(EMAIL_USER, EMAIL_PASS) as mailbox:
        
        for client_email, sheet_name in user_map.items():
            print(f"\n🔎 Checking Client: {client_email}")
            
            # 1. Load processed IDs from their sheet to prevent duplicates
            processed_ids = get_existing_ids(sheet_name)
            print(f"   Found {len(processed_ids)} previously processed receipts.")

            # 2. Search for ALL emails (Read OR Unread) from this person
            #    We use limit=10 to verify the last 10 interactions.
            criteria = AND(from_=client_email)
            messages = mailbox.fetch(criteria, mark_seen=False, reverse=True, limit=10)
            
            found_count = 0
            for msg in messages:
                # --- DUPLICATE CHECK ---
                # We use the email's UID as a unique fingerprint
                if str(msg.uid) in processed_ids:
                    print(f"   ⏩ Skipping Duplicate (UID: {msg.uid})")
                    continue
                
                found_count += 1
                print(f"   ✅ Processing NEW email (UID: {msg.uid}): {msg.subject}")

                if not msg.attachments:
                    print("      No attachment.")
                    continue

                for att in msg.attachments:
                    print(f"      File: {att.filename}")
                    images_to_process = []

                    if att.content_type.startswith('image/'):
                        images_to_process.append(att.payload)
                    elif att.filename.endswith('.pdf'):
                        try:
                            pil_images = convert_from_bytes(att.payload, poppler_path=POPPLER_PATH)
                            img_byte_arr = io.BytesIO()
                            pil_images[0].save(img_byte_arr, format='JPEG')
                            images_to_process.append(img_byte_arr.getvalue())
                        except Exception as e:
                            print(f"      PDF Error: {e}")

                    for img_bytes in images_to_process:
                        data = analyze_image_with_gemini(img_bytes)
                        
                        if data:
                            # --- SAVE TO SHEET ---
                            try:
                                target_ws = sh.worksheet(sheet_name)
                            except gspread.WorksheetNotFound:
                                print(f"      ✨ Creating Tab: {sheet_name}")
                                target_ws = sh.add_worksheet(title=sheet_name, rows=1000, cols=10)
                                # Add Header with Message_ID column at the end
                                target_ws.append_row(["Date", "Vendor", "Category", "Total", "Summary", "Sender", "Message_ID"])

                            row = [
                                data.get('Date'),
                                data.get('Vendor'),
                                data.get('Category'),
                                data.get('Total_Amount'),
                                data.get('Summary'),
                                msg.from_,
                                str(msg.uid) # <--- SAVING THE ID TO PREVENT FUTURE DUPLICATES
                            ]
                            target_ws.append_row(row)
                            print(f"      🎉 Saved to {sheet_name}!")

            if found_count == 0:
                print("   No new receipts found.")

    print("\n🏁 Run Complete.")

if __name__ == "__main__":
    process_emails()


logging.basicConfig(filename='app.log', level=logging.INFO)
logging.info(f"User Loaded: {email}")

# --- END OF FILE ---