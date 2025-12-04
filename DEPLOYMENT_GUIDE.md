# 🚀 Deploy Django University App to Render

## 📋 Prerequisites

1. **GitHub Account** - Your code must be on GitHub
2. **Render Account** - Sign up at https://render.com
3. **MongoDB Atlas Account** - Sign up at https://www.mongodb.com/cloud/atlas

---

## 🗄️ Step 1: Setup MongoDB Atlas

1. Go to https://www.mongodb.com/cloud/atlas
2. Create a **FREE** cluster
3. Create a database user:
   - Click "Database Access" → "Add New Database User"
   - Username: `university_admin`
   - Password: (generate a strong password)
   - Save the password!
4. Whitelist all IPs:
   - Click "Network Access" → "Add IP Address"
   - Click "Allow Access from Anywhere" → `0.0.0.0/0`
   - Confirm
5. Get your connection string:
   - Click "Database" → "Connect" → "Connect your application"
   - Copy the connection string (looks like):
   ```
   mongodb+srv://university_admin:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```
   - Replace `<password>` with your actual password
   - Add database name: `mongodb+srv://university_admin:yourpassword@cluster0.xxxxx.mongodb.net/University_Data?retryWrites=true&w=majority`

---

## 📦 Step 2: Push Code to GitHub

```bash
cd "/home/ramji/Desktop/tru-agent1/UniversityApp copy"

# Initialize git (if not already)
git init

# Add all files
git add .

# Commit
git commit -m "Ready for Render deployment"

# Create a new repository on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
git branch -M main
git push -u origin main
```

---

## 🌐 Step 3: Deploy on Render

### 3.1 Create Web Service

1. Go to https://dashboard.render.com
2. Click **"New +"** → **"Web Service"**
3. Connect your GitHub repository
4. Configure:
   - **Name**: `university-app` (or your choice)
   - **Region**: Choose closest to you
   - **Branch**: `main`
   - **Root Directory**: (leave empty)
   - **Runtime**: `Python 3`
   - **Build Command**: `./build.sh`
   - **Start Command**: `gunicorn university.wsgi:application`
   - **Instance Type**: `Free`

### 3.2 Add Environment Variables

Click **"Advanced"** → **"Add Environment Variable"**

Add these variables:

| Key | Value |
|-----|-------|
| `SECRET_KEY` | Generate new: `django-insecure-YOUR-RANDOM-STRING-HERE` |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | `your-app-name.onrender.com` |
| `MONGODB_URI` | Your MongoDB Atlas connection string |
| `GOOGLE_API_KEY` | Your Gemini API key |
| `PYTHON_VERSION` | `3.10.0` |

### 3.3 Deploy

1. Click **"Create Web Service"**
2. Wait 5-10 minutes for deployment
3. Your app will be live at: `https://your-app-name.onrender.com`

---

## ✅ Step 4: Verify Deployment

Test your endpoints:

```bash
# Test chatbot
curl -X POST https://your-app-name.onrender.com/chatbot/ask/ \
  -H "Content-Type: application/json" \
  -d '{"message": "Tell me about Harvard"}'

# Test Gemini fetch
curl -X POST https://your-app-name.onrender.com/test-fetch-gemini/ \
  -d "university_name=Stanford University"
```

---

## 🔧 Troubleshooting

### Check Logs
- Go to Render Dashboard → Your Service → "Logs"

### Common Issues

1. **Build fails**: Check `requirements.txt` has all dependencies
2. **MongoDB connection fails**: Verify MongoDB URI and whitelist IPs
3. **Static files not loading**: Run `python manage.py collectstatic`
4. **500 errors**: Check logs for detailed error messages

---

## 📱 Access Your App

- **Main URL**: `https://your-app-name.onrender.com`
- **Admin**: `https://your-app-name.onrender.com/admin-dashboard/`
- **API Endpoints**: All your existing endpoints work!

---

## 🎉 You're Live!

Your Django University App is now deployed and accessible worldwide! 🌍
