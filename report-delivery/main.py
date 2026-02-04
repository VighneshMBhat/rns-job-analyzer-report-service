import os
import asyncio
from fastapi import FastAPI, BackgroundTasks
from mangum import Mangum
from supabase import create_client, Client
from mailer import send_email
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# Configuration
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") # Must be Service Role Key for backend

if not SUPABASE_URL or not SUPABASE_KEY:
    print("Warning: Supabase credentials not found in environment variables.")

# Initialize Supabase Client
try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    print(f"Failed to initialize Supabase client: {e}")
    supabase = None

@app.get("/")
def read_root():
    return {"service": "Report Delivery Service", "status": "active"}

@app.post("/trigger-delivery")
def trigger_delivery(background_tasks: BackgroundTasks):
    """
    Endpoint to be triggered by AWS EventBridge (Cron).
    It starts the delivery process in the background.
    """
    background_tasks.add_task(process_pending_reports)
    return {"message": "Report delivery process initiated"}

def process_pending_reports():
    """
    Core logic to fetch and deliver reports.
    """
    print("Starting report delivery process...")
    
    if not supabase:
        print("Supabase client is not initialized.")
        return

    try:
        # 1. Fetch pending reports (completed but not sent)
        response = supabase.table("reports") \
            .select("*") \
            .eq("status", "completed") \
            .eq("email_sent", False) \
            .execute()
        
        reports = response.data
        print(f"Found {len(reports)} pending reports.")

        for report in reports:
            process_single_report(report)

    except Exception as e:
        print(f"Error fetching reports: {e}")

def process_single_report(report):
    try:
        report_id = report['id']
        user_id = report['user_id']
        report_filename = report.get('report_filename', f'report-{report_id}.pdf')
        
        print(f"Processing report {report_id} for user {user_id}...")

        # 2. Fetch User Email
        user_res = supabase.table("profiles") \
            .select("email, notification_email") \
            .eq("id", user_id) \
            .single() \
            .execute()
        
        if not user_res.data:
            print(f"User profile not found for user_id {user_id}")
            return

        user_data = user_res.data
        recipient = user_data.get('notification_email') or user_data.get('email')
        
        if not recipient:
            print(f"No valid email found for user {user_id}. Skipping.")
            return

        # 3. Get Download Link
        # report_url field is expected to be the storage path (e.g. "reports/user_123/file.pdf")
        storage_path = report.get('report_url')
        if not storage_path:
             print(f"No storage path (report_url) for report {report_id}")
             # Optionally mark as failed?
             return
             
        # Create a signed URL valid for 24 hours (86400 seconds)
        # Note: bucket name is 'reports' as verified
        try:
            signed_url_res = supabase.storage.from_("reports").create_signed_url(storage_path, 86400)
            # The python sdk 'create_signed_url' usually returns the URL string directly or a dict depending on version
            # Let's assume it returns a dict-like response or string. 
            # If standard SDK: {'signedURL': '...'} or just url. 
            # We will handle both safely.
            download_link = signed_url_res if isinstance(signed_url_res, str) else signed_url_res.get('signedURL')
            
            if not download_link:
                 print("Failed to generate signed URL.")
                 return

        except Exception as storage_err:
             print(f"Storage error: {storage_err}")
             return

        # 4. Send Email
        print(f"Sending email to {recipient}...")
        send_email(recipient, download_link, report_filename)

        # 5. Update Report Status
        supabase.table("reports").update({
            "email_sent": True,
            "status": "sent",
            "email_sent_at": "now()",
            "email_recipient": recipient
        }).eq("id", report_id).execute()
        
        print(f"Report {report_id} delivered successfully.")

    except Exception as e:
        print(f"Failed to process report {report.get('id')}: {str(e)}")

# AWS Lambda Handler (API Gateway / Function URL)
handler = Mangum(app)

def lambda_cron_handler(event, context):
    """
    Direct Lambda handler for EventBridge triggers (non-HTTP).
    Use this handler in AWS Lambda configuration if triggering via EventBridge Rule.
    """
    print("Received Cron Event:", event)
    process_pending_reports()
    return {"statusCode": 200, "body": "Cron execution finished"}

