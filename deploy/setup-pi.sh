#!/bin/bash
# ============================================================
# Household Budget Bot — Raspberry Pi Setup Script
# Run once on a fresh Raspberry Pi OS installation
# ============================================================

set -e

echo "=========================================="
echo "Household Budget Bot — Pi Setup"
echo "=========================================="

# --- Detect OS ---
if [ ! -f /etc/os-release ]; then
    echo "Cannot detect OS. This script is for Raspberry Pi OS / Debian."
    exit 1
fi

echo ""
echo "[1/6] Updating system..."
sudo apt update && sudo apt upgrade -y

echo ""
echo "[2/6] Installing Python 3.10+ and system dependencies..."
# Check if Python 3.10+ is available
PYTHON_VERSION=$(python3 --version 2>/dev/null | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "  Detected Python $PYTHON_VERSION"

# Install Python 3.11 if on older OS (Raspberry Pi OS Bullseye)
if [ "$(echo "$PYTHON_VERSION < 3.10" | bc)" = "1" ]; then
    echo "  Python < 3.10 detected. Installing Python 3.11..."
    sudo apt install -y software-properties-common
    sudo add-apt-repository -y ppa:deadsnakes/ppa
    sudo apt update
    sudo apt install -y python3.11 python3.11-venv python3.11-dev
    PYTHON_CMD=python3.11
else
    PYTHON_CMD=python3
fi

# Install system deps for Google auth and gspread
sudo apt install -y libffi-dev libssl-dev

echo ""
echo "[3/6] Creating project directory..."
PI_USER=$(whoami)
if [ "$PI_USER" = "root" ]; then
    echo "  Running as root. Creating user 'pi'..."
    id -u pi &>/dev/null || sudo useradd -m -s /bin/bash pi
    PI_USER=pi
fi

sudo mkdir -p /home/$PI_USER/hormigueo
sudo chown $PI_USER:$PI_USER /home/$PI_USER/hormigueo

echo ""
echo "[4/6] Copying project files..."
echo "  Copy your project to /home/$PI_USER/hormigueo"
echo "  (e.g., via git clone, rsync, or SCP)"
echo ""
read -p "  Press Enter when files are in place... "

if [ ! -f /home/$PI_USER/hormigueo/requirements.txt ]; then
    echo "  ERROR: requirements.txt not found. Aborting."
    exit 1
fi

echo ""
echo "[5/6] Setting up Python virtual environment..."
cd /home/$PI_USER/hormigueo
$PYTHON_CMD -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "[6/6] Installing systemd service..."
sudo cp /home/$PI_USER/hormigueo/deploy/hormigueo-bot.service /etc/systemd/system/
sudo systemctl daemon-reload

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. COPY CREDENTIALS:"
echo "   - Place your Google service account JSON at:"
echo "     /home/$PI_USER/hormigueo/credentials.json"
echo "   - Set GOOGLE_CREDENTIALS_FILE=credentials.json in .env"
echo ""
echo "2. CREATE .env:"
echo "   cp /home/$PI_USER/hormigueo/.env.example /home/$PI_USER/hormigueo/.env"
echo "   nano /home/$PI_USER/hormigueo/.env  # fill in all values"
echo ""
echo "3. FIND YOUR TELEGRAM USER ID:"
echo "   - Open Telegram, message @userinfobot"
echo "   - Add the ID to ALLOWED_USER_IDS and ADMIN_USER_ID in .env"
echo ""
echo "4. GOOGLE SHEETS SETUP:"
echo "   - See deploy/google-sheets-setup.md for detailed steps"
echo "   - Create a sheet with tabs: 'Presupuesto 2026' and 'Gastos'"
echo "   - Share it with the service account email from credentials.json"
echo ""
echo "5. START THE BOT:"
echo "   sudo systemctl enable hormigueo-bot"
echo "   sudo systemctl start hormigueo-bot"
echo "   sudo systemctl status hormigueo-bot"
echo ""
echo "6. FOLLOW THE BOT:"
echo "   - Open Telegram, search for your bot by its @username"
echo "   - Send /start to begin"
echo ""
