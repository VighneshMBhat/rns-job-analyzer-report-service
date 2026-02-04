# Report Delivery Microservice

This service is responsible for delivering generated Skill Gap Analysis reports to users via email.

## Features
- Fetches completed reports from Supabase.
- Retreives user email preferences.
- Generates secure signed URLs for report downloads.
- Sends emails using Gmail SMTP.
- Updates report status to `sent`.

## Architecture
- **Framework:** FastAPI (Python)
- **Deployment:** AWS Lambda (Handler provided for both API Gateway and EventBridge Cron).
- **Database:** Supabase (Direct connection via `supabase-py`).

## Setup

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Environment Variables:**
   Create a `.env` file (or configure Lambda Environment variables):
   ```env
   SUPABASE_URL=https://your-project.supabase.co
   SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
   SMTP_EMAIL=your-gmail@gmail.com
   SMTP_PASSWORD=your-app-password
   ```

3. **Running Locally:**
   ```bash
   uvicorn main:app --reload
   ```
   Trigger manually via: `POST /trigger-delivery`

## Deployment to AWS Lambda

1. **Package the application:**
   - Install dependencies to a local folder: `pip install -r requirements.txt -t .`
   - Zip the contents of the directory.
   
2. **Create Lambda Function:**
   - Runtime: Python 3.9+
   - Upload the Zip file.
   - **Handler:**
     - For API Gateway/Function URL: `main.handler`
     - For EventBridge (Cron): `main.lambda_cron_handler`

3. **Schedule Cron:**
   - Go to Amazon EventBridge -> Rules.
   - Create a Rule (e.g., `rate(1 hour)`).
   - Target: Select your Lambda function.
