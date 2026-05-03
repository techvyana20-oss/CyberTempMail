# 📧 Advanced Temp Mail Tool v3.0

A powerful **CLI-based temporary email tool** built with Python.
Create disposable emails, receive messages, and even send emails without using Gmail.

---

## ✨ Features

* 📬 Create unlimited temporary email addresses
* 🔄 Auto session management (multi-account support)
* 📥 Inbox checking (real-time)
* 📖 Read full emails (HTML + Text support)
* 🗑 Delete messages
* 📤 Send emails (via Mailjet / SMTP2GO)
* 🔐 Secure API key storage (no hardcoding)
* 📋 Clipboard auto-copy support
* 🎨 Beautiful CLI UI using `rich`

---

## 🛠 Installation

```bash
git clone https://github.com/your-username/Advanced-TempMail-Tool.git
cd Advanced-TempMail-Tool
pip install -r requirements.txt
```

Or manually:

```bash
pip install requests rich pyperclip
```

---

## ▶️ Usage

```bash
python tempmail.py
```

---

## ⚙️ Setup Email Sending (Optional)

To enable sending emails:

### 🔹 Mailjet (Recommended)

* Signup: https://app.mailjet.com/signup
* Add API Key & Secret in Settings (Option 8)

### 🔹 SMTP2GO

* Signup: https://www.smtp2go.com
* Add username & password in Settings

---

## 📂 Project Structure

```
tempmail.py              # Main application
temp_email_session.json # Stores sessions
temp_mail_config.json   # Stores API keys
```

---

## 🔐 Security

* API keys are stored locally in config file
* No credentials are hardcoded
* Uses secure HTTPS APIs

---

## ⚠️ Disclaimer

This tool is for:

* Educational purposes
* Testing email systems
* Privacy protection

Do NOT use for spam or illegal activities.

---

## 👨‍💻 Author

**Tech Vyana 2.0**

---

## ⭐ Support

If you like this project:

* ⭐ Star the repo
* 🍴 Fork it
* 📢 Share it

---

## 🚀 Future Improvements

* GUI version
* Android app version
* Auto email parser (OTP detection)
* Notifications system

---
