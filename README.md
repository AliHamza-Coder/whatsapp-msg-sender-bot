# 🚀 WhatsApp Message Sender Bot

A professional, Python-based WhatsApp automation tool built with **Playwright**. This bot streamlines messaging with direct sending, bulk repeat options, and advanced broadcast management—all while prioritizing account safety.

---

## ✨ Features

- **🎯 Direct Messaging**: Instantly message any contact or **unsaved phone number** (using `+countrycode`).
- **👤 Headless Mode**: Run the automation in the background to keep your workspace clear.
- **🔄 Message Repeater (Bulk)**: Send the same message multiple times to a single target with custom intervals.
- **🏷️ Tag & Broadcast**: Organize contacts into tags (e.g., "Work", "Leads") and broadcast messages in one click.
- **🛡️ Anti-Ban Security**:
  - **Randomized Delays**: Mimics human behavior with 5-30s pauses between actions.
  - **Smart Typing**: Simulates real-time human keystrokes to bypass bot detection.
- **💾 Persistent Sessions**: QR code scanning is required only once per session.
- **⚙️ Dynamic Selectors**: Easy updates via `selectors.json` to keep the bot compatible with WhatsApp Web updates.

---

## 🛠️ Installation & Setup

### 1. Prerequisites

Ensure you have **Python 3.9** or higher installed on your system.

### 2. Clone the Repository

```bash
git clone https://github.com/AliHamza-Coder/whatsapp-msg-sender-bot.git
cd whatsapp-msg-sender-bot
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright Browser

This command is required to install the Chromium browser engine used by the bot:

```bash
python -m playwright install chromium
```

---

## 🚀 How to Use

1. **Launch the Bot**:
   ```bash
   python bot.py
   ```
2. **First-Time Login**:
   - The bot will open a visible browser window.
   - Scan the QR code with your phone.
   - Once your chats are visible, click the **"Finalize Login"** button in the browser to save your session.
3. **Navigate the Menu**:
   - `1 & 2`: Single messages (Visible or Background).
   - `3`: **Bulk Repeater** (Send a message multiple times to one person).
   - `4`: **Manage Tags** (Create contact groups for broadcasting).
   - `5`: **Re-Login** if your session ever expires.

---

## 🛡️ Anti-Ban Best Practices

To keep your WhatsApp account in good standing:

- Use the built-in **Bulk Message** mode which utilizes randomized safety delays.
- Avoid sending mass messages to people who do not have your number saved.
- Keep your messages personalized and avoid extreme repetition frequencies.

---

## 📂 Project Structure

- `bot.py`: The core automation engine.
- `selectors.json`: Dynamic configuration for UI element detection.
- `requirements.txt`: Project dependencies.
- `.gitignore`: Security configuration to protect your personal data.

---

## 👨‍💻 Author

Developed with ❤️ by [Ali Hamza](https://github.com/AliHamza-Coder).

---

## ⚖️ Disclaimer

This project is for educational and personal productivity use only. The author is not responsible for any account restrictions or misuse of this tool. Use responsibly and follow WhatsApp’s Terms of Service.
