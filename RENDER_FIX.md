# Render Deployment - Updated Configuration

## ✅ FIXED ISSUES:
1. ✅ Python version set to 3.11 (compatible with Django)
2. ✅ Django upgraded to 4.2.7
3. ✅ Added setuptools for compatibility
4. ✅ Updated build script

---

## 🚀 DEPLOYMENT STEPS:

### 1. Push Updated Code to GitHub
```bash
cd "/home/ramji/Desktop/tru-agent1/UniversityApp copy"
git add .
git commit -m "Fix Python 3.13 compatibility issue"
git push origin main
```

### 2. Update Render Configuration

In your Render dashboard, update these settings:

**Start Command:**
```bash
gunicorn university.wsgi:application --bind 0.0.0.0:$PORT
```

**Environment Variables:**
```
PYTHON_VERSION = 3.11.0
SECRET_KEY = django-insecure-YOUR-NEW-SECRET-KEY
DEBUG = False
ALLOWED_HOSTS = your-app-name.onrender.com
MONGODB_URI = mongodb+srv://user:pass@cluster.mongodb.net/University_Data
GOOGLE_API_KEY = your-gemini-api-key
PORT = 10000
```

### 3. Redeploy

Click "Manual Deploy" → "Clear build cache & deploy"

---

## 📝 Files Updated:

✅ `requirements.txt` - Django 4.2.7 + setuptools
✅ `runtime.txt` - Python 3.11.0
✅ `build.sh` - Skip migrations for MongoDB

---

## 🎯 Correct Start Command:

```bash
gunicorn university.wsgi:application --bind 0.0.0.0:$PORT
```

This binds to Render's dynamic PORT variable!

---

Your app should deploy successfully now! 🎉
