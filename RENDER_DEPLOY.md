# 🚀 QUICK DEPLOYMENT STEPS FOR RENDER

## ⚡ Fast Track (5 Steps)

### 1️⃣ Setup MongoDB Atlas (5 min)
- Go to https://cloud.mongodb.com
- Create FREE cluster
- Create user & get connection string
- Whitelist all IPs (0.0.0.0/0)

### 2️⃣ Push to GitHub (2 min)
```bash
git init
git add .
git commit -m "Deploy to Render"
git remote add origin YOUR_GITHUB_REPO_URL
git push -u origin main
```

### 3️⃣ Create Render Web Service (3 min)
- Go to https://render.com
- New+ → Web Service
- Connect GitHub repo
- **Build Command**: `./build.sh`
- **Start Command**: `gunicorn university.wsgi:application`

### 4️⃣ Add Environment Variables
```
SECRET_KEY = django-insecure-GENERATE-NEW-KEY
DEBUG = False
ALLOWED_HOSTS = your-app.onrender.com
MONGODB_URI = mongodb+srv://user:pass@cluster.mongodb.net/University_Data
GOOGLE_API_KEY = your-gemini-key
```

### 5️⃣ Deploy! 🎉
- Click "Create Web Service"
- Wait 5-10 minutes
- Done! Your app is live!

---

## 📝 Files Created for Deployment

✅ `requirements.txt` - Python dependencies
✅ `build.sh` - Build script for Render
✅ `settings.py` - Updated with production config
✅ `.gitignore` - Git ignore file
✅ `.env.example` - Environment variables template
✅ `DEPLOYMENT_GUIDE.md` - Detailed guide

---

## 🧪 Test Your Deployed App

```bash
# Replace YOUR-APP with your Render app name

# Test Chatbot
curl -X POST https://YOUR-APP.onrender.com/chatbot/ask/ \
  -H "Content-Type: application/json" \
  -d '{"message": "top universities"}'

# Test Gemini Fetch
curl -X POST https://YOUR-APP.onrender.com/test-fetch-gemini/ \
  -d "university_name=Harvard University"
```

---

## 🆘 Need Help?

1. Check Render logs: Dashboard → Your Service → Logs
2. Verify MongoDB connection string
3. Check environment variables are set correctly
4. Read full guide: `DEPLOYMENT_GUIDE.md`

---

**Your app will be live at**: `https://your-app-name.onrender.com` 🌐
