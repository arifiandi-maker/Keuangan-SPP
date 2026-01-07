# 📤 Panduan Push ke GitHub

## Prerequisites

### 1. Install Git

**Download Git:**
- Windows: https://git-scm.com/download/win
- Atau via winget: `winget install Git.Git`

**Verify Installation:**
```powershell
git --version
```

### 2. Setup Git Configuration

```bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

## 🚀 Langkah-langkah Push ke GitHub

### Step 1: Initialize Git Repository

```powershell
# Navigate to project directory
cd "C:\ISTN\Pemrograman Berorientasi Objek untuk Sistem AI Agenik\Modul Keuangan (SPP)"

# Initialize git
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: Modul Keuangan SPP - Complete implementation with 72 passing tests"
```

### Step 2: Create GitHub Repository

1. Buka https://github.com
2. Login ke akun GitHub Anda
3. Click tombol **"+"** di pojok kanan atas
4. Pilih **"New repository"**
5. Isi form:
   - **Repository name:** `modul-keuangan-spp` (atau nama lain)
   - **Description:** `Sistem Pembayaran SPP Mahasiswa - Flask App with AI Integration`
   - **Visibility:** Public atau Private
   - **JANGAN** centang "Initialize with README" (karena sudah ada)
6. Click **"Create repository"**

### Step 3: Connect Local Repository ke GitHub

Setelah repository dibuat, GitHub akan menampilkan instruksi. Copy command yang mirip seperti ini:

```bash
# Add remote repository
git remote add origin https://github.com/YOUR_USERNAME/modul-keuangan-spp.git

# Rename branch to main (jika perlu)
git branch -M main

# Push to GitHub
git push -u origin main
```

**Contoh lengkap:**

```powershell
# Ganti YOUR_USERNAME dengan username GitHub Anda
git remote add origin https://github.com/YOUR_USERNAME/modul-keuangan-spp.git
git branch -M main
git push -u origin main
```

### Step 4: Verify Upload

Buka browser dan akses:
```
https://github.com/YOUR_USERNAME/modul-keuangan-spp
```

Anda akan melihat semua file telah ter-upload! ✅

## 📝 Commit Message Convention

Untuk commit selanjutnya, gunakan format yang jelas:

```bash
# Feature baru
git commit -m "feat: add payment reminder scheduler"

# Bug fix
git commit -m "fix: resolve billing calculation error"

# Documentation
git commit -m "docs: update API documentation"

# Testing
git commit -m "test: add integration tests for webhook"

# Refactoring
git commit -m "refactor: optimize database queries"
```

## 🔄 Update Repository (Setelah Changes)

Ketika ada perubahan:

```bash
# Check status
git status

# Add specific files
git add file1.py file2.py

# Or add all changes
git add .

# Commit with message
git commit -m "Your commit message here"

# Push to GitHub
git push
```

## 📊 Repository Statistics

Setelah push, repository Anda akan menampilkan:

- ✅ 72 test files dengan 100% passing
- 📚 Comprehensive documentation
- 🎨 Clean code structure
- 📄 PDF UML Diagrams
- 🚀 Production-ready status

## 🔐 Authentication

### Option 1: Personal Access Token (Recommended)

1. GitHub → Settings → Developer settings → Personal access tokens
2. Generate new token (classic)
3. Pilih scopes: `repo`, `workflow`
4. Copy token
5. Saat push, gunakan token sebagai password

### Option 2: SSH Key

```bash
# Generate SSH key
ssh-keygen -t ed25519 -C "your.email@example.com"

# Copy public key
cat ~/.ssh/id_ed25519.pub

# Add to GitHub: Settings → SSH and GPG keys → New SSH key
```

Kemudian gunakan SSH URL:
```bash
git remote set-url origin git@github.com:YOUR_USERNAME/modul-keuangan-spp.git
```

## 📁 Files yang Akan Di-Push

Total ~50+ files:

**Core Application:**
- `app.py`, `config.py`, `models.py`, `cli.py`
- `requirements.txt`, `.env.example`

**Services (5 files):**
- `services/billing_service.py`
- `services/payment_service.py`
- `services/analytics_service.py`
- `services/email_service.py`
- `services/ai_report_service.py`

**Routes (4 files):**
- `routes/billing_routes.py`
- `routes/payment_routes.py`
- `routes/analytics_routes.py`
- `routes/ai_report_routes.py`

**Tests (7 files):**
- All test files (72 tests total)

**Documentation:**
- `README.md` - Main documentation
- `UML_Diagram_Report_Modul_Keuangan_SPP.pdf` - UML diagrams
- `TEST_EXECUTION_REPORT.md` - Test results
- `NEW_FEATURES_IMPLEMENTATION.md` - Implementation details
- `ANALYTICS_DOCUMENTATION.md` - Analytics guide
- And more...

**Excluded (via .gitignore):**
- `.venv/` - Virtual environment
- `__pycache__/` - Python cache
- `*.db` - Database files
- `.env` - Environment variables (sensitive)

## ⚠️ Important Notes

1. **Never commit `.env` file** - Contains sensitive data
2. **Database files (*.db)** - Already in .gitignore
3. **Virtual environment (.venv)** - Already in .gitignore
4. **API Keys** - Keep in .env, never push to GitHub

## 🎯 Quick Command Reference

```bash
# Initialize
git init
git add .
git commit -m "Initial commit"

# Connect to GitHub
git remote add origin https://github.com/USERNAME/REPO.git
git branch -M main
git push -u origin main

# Daily workflow
git status              # Check changes
git add .               # Stage all changes
git commit -m "msg"     # Commit with message
git push                # Push to GitHub

# View history
git log --oneline       # View commit history
git remote -v           # View remote URLs
```

## 🐛 Troubleshooting

### Error: "remote origin already exists"
```bash
git remote remove origin
git remote add origin https://github.com/USERNAME/REPO.git
```

### Error: "failed to push"
```bash
git pull origin main --rebase
git push origin main
```

### Error: "Permission denied"
- Check authentication (token/SSH)
- Verify repository access rights

## ✅ Success Checklist

- [ ] Git installed and configured
- [ ] GitHub account created
- [ ] Repository created on GitHub
- [ ] Local repository initialized (`git init`)
- [ ] Files added (`git add .`)
- [ ] Initial commit created
- [ ] Remote origin added
- [ ] Successfully pushed to GitHub
- [ ] Verified on GitHub website

## 📞 Need Help?

Jika ada error, check:
1. Git version: `git --version`
2. Remote URL: `git remote -v`
3. Branch: `git branch`
4. Status: `git status`

---

**Ready to push?** Follow the steps above! 🚀

If you encounter any issues, copy the error message and we can troubleshoot together.
