# Railway Deployment Guide

## 🚀 Deploy SMS Event Planner to Railway

### Prerequisites
1. Railway account (free tier available)
2. Twilio account with phone number
3. OpenAI API key

### Step 1: Create Railway Project

1. Go to [Railway.app](https://railway.app)
2. Sign up/Login with GitHub
3. Click "New Project"
4. Select "Deploy from GitHub repo"
5. Connect your GitHub account and select this repository

### Step 2: Add PostgreSQL Database

1. In your Railway project, click "New"
2. Select "Database" → "PostgreSQL"
3. Railway will automatically create a PostgreSQL database
4. Note the `DATABASE_URL` that's automatically set

### Step 3: Configure Environment Variables

In your Railway project, go to "Variables" tab and add:

#### Required Variables:
```
SECRET_KEY=your-super-secret-key-here
TWILIO_ACCOUNT_SID=your-twilio-account-sid
TWILIO_AUTH_TOKEN=your-twilio-auth-token
TWILIO_PHONE_NUMBER=your-twilio-phone-number
OPENAI_API_KEY=your-openai-api-key
```

#### Optional Variables:
```
ADMIN_PHONE=your-admin-phone-number
ADMIN_PASSWORD=your-admin-password
```

### Step 4: Deploy

1. Railway will automatically deploy when you push to your main branch
2. Or click "Deploy" in the Railway dashboard
3. Wait for deployment to complete (usually 2-3 minutes)

### Step 5: Initialize Database

After deployment, run the database initialization:

1. Go to your Railway project dashboard
2. Click on your app service
3. Go to "Deployments" tab
4. Click on the latest deployment
5. Go to "Logs" tab
6. Run: `python deploy.py`

Or use Railway CLI:
```bash
railway run python deploy.py
```

### Step 6: Configure Twilio Webhook

1. Go to your Twilio Console
2. Navigate to Phone Numbers → Manage → Active Numbers
3. Click on your Twilio phone number
4. In the "Messaging" section, set the webhook URL to:
   ```
   https://your-app-name.railway.app/sms/webhook
   ```
5. Set HTTP method to "POST"
6. Save configuration

### Step 7: Test Your Deployment

1. Send a text message to your Twilio number
2. You should receive a response from the app
3. Check Railway logs to ensure everything is working

### Step 8: Monitor Your App

- **Logs**: View real-time logs in Railway dashboard
- **Metrics**: Monitor CPU, memory, and request metrics
- **Database**: Access PostgreSQL database through Railway dashboard

## 🔧 Troubleshooting

### Common Issues:

1. **Database Connection Error**
   - Ensure `DATABASE_URL` is set correctly
   - Check that PostgreSQL service is running

2. **Twilio Webhook Not Working**
   - Verify webhook URL is correct
   - Check that your app is accessible from the internet
   - Ensure HTTPS is working (Railway provides this automatically)

3. **AI Service Not Working**
   - Verify `OPENAI_API_KEY` is set correctly
   - Check OpenAI API usage limits

4. **SMS Not Sending**
   - Verify all Twilio credentials are correct
   - Check Twilio account balance
   - Ensure phone number is verified

### Useful Commands:

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login to Railway
railway login

# Link to your project
railway link

# View logs
railway logs

# Run commands in production
railway run python deploy.py

# Access database
railway connect postgres
```

## 📱 Using Your Deployed App

Once deployed, your SMS Event Planner will be available 24/7 at:
```
https://your-app-name.railway.app
```

Users can text your Twilio phone number to start planning events!

## 🔄 Updates

To update your deployed app:
1. Push changes to your GitHub repository
2. Railway will automatically redeploy
3. No manual intervention needed

## 💰 Cost

Railway free tier includes:
- 500 hours of usage per month
- 1GB RAM
- 1GB disk space
- PostgreSQL database

This should be sufficient for moderate usage. Upgrade to paid plans for higher limits.
