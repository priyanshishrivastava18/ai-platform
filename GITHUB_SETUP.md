# GitHub CI/CD Setup Guide

## 📋 What's Included

Your project now has **3 GitHub Actions workflows**:

### 1. **ci.yml** - Full CI/CD Pipeline
- ✅ Backend tests with coverage
- ✅ Frontend tests and build
- ✅ Code linting (Python & JavaScript)
- ✅ Docker build tests
- ✅ Security scanning
- ✅ Auto-deployment on main branch

### 2. **simple-ci.yml** - Quick Validation
- ✅ Fast syntax checks
- ✅ File existence validation
- ✅ Basic smoke tests

### 3. **test-and-build.yml** - Comprehensive Testing
- ✅ Backend validation
- ✅ Frontend build
- ✅ Extension validation
- ✅ HTML recorder check
- ✅ Docker builds
- ✅ Status reporting

---

## 🚀 Setup Steps

### Step 1: Initialize Git Repository

```bash
cd C:\Users\priyanshi\Downloads\ai-platform

# Initialize git
git init

# Add all files
git add .

# First commit
git commit -m "Initial commit: AI Meeting Platform with CI/CD"
```

### Step 2: Create GitHub Repository

1. Go to https://github.com/new
2. Repository name: `ai-platform`
3. Description: "AI-powered meeting transcription platform"
4. **Don't** initialize with README (we already have one)
5. Click "Create repository"

### Step 3: Push to GitHub

```bash
# Add remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/ai-platform.git

# Push to GitHub
git branch -M main
git push -u origin main
```

### Step 4: Verify CI/CD

1. Go to your repository on GitHub
2. Click **"Actions"** tab
3. You should see workflows running! 🎉

---

## 📊 CI/CD Workflow Triggers

### Automatic Triggers:
- **Push to main/develop**: Runs full CI pipeline
- **Pull Request**: Runs tests and validation
- **Push to feature branches**: Runs test-and-build workflow

### Manual Trigger:
- Go to Actions tab → Select workflow → Click "Run workflow"

---

## 🔧 Customization

### Update Repository URL in README

Edit `README.md` and replace `YOUR_USERNAME` with your GitHub username:

```markdown
[![CI/CD Pipeline](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/ci.yml/badge.svg)]
```

### Add Secrets (Optional)

For deployment, add secrets in GitHub:

1. Go to repository **Settings** → **Secrets and variables** → **Actions**
2. Click **"New repository secret"**
3. Add secrets like:
   - `DOCKER_USERNAME`
   - `DOCKER_PASSWORD`
   - `DEPLOY_KEY`

---

## 📈 CI Status Badges

Add these badges to your README to show CI status:

```markdown
[![CI/CD Pipeline](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/ci.yml)

[![Test and Build](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/test-and-build.yml/badge.svg)](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/test-and-build.yml)
```

---

## 🐛 Troubleshooting

### Workflow Fails?

1. Check the **Actions** tab for error details
2. Click on failed job to see logs
3. Common issues:
   - Missing dependencies → Check `requirements.txt`
   - Syntax errors → Run local tests first
   - Docker build fails → Check Dockerfile

### Local Testing Before Push

```bash
# Test Python syntax
python -m py_compile backend/ultra_simple_server.py

# Test backend import
cd backend
python -c "from ultra_simple_server import app; print('OK')"

# Test frontend build
cd frontend
npm install
npm run build
```

---

## 🎯 Next Steps

1. ✅ Push code to GitHub
2. ✅ Verify CI workflows pass
3. ✅ Add CI badges to README
4. ✅ Set up branch protection rules
5. ✅ Configure deployment secrets

---

## 📚 Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Workflow Syntax](https://docs.github.com/en/actions/reference/workflow-syntax-for-github-actions)
- [CI/CD Best Practices](https://docs.github.com/en/actions/guides/about-continuous-integration)

---

**Happy Coding! 🚀**
