#!/bin/bash

# AI Workflow System - Environment Setup Script
# This script sets up n8n and all required dependencies

set -e  # Exit on any error

echo "================================"
echo "AI Workflow System Setup"
echo "================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
   echo -e "${RED}Please do not run as root${NC}"
   exit 1
fi

# Detect OS
OS="$(uname -s)"
case "${OS}" in
    Linux*)     MACHINE=Linux;;
    Darwin*)    MACHINE=Mac;;
    *)          MACHINE="UNKNOWN:${OS}"
esac

echo -e "${GREEN}Detected OS: ${MACHINE}${NC}"
echo ""

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check Node.js
echo "Checking Node.js..."
if command_exists node; then
    NODE_VERSION=$(node -v)
    echo -e "${GREEN}✓ Node.js ${NODE_VERSION} installed${NC}"
else
    echo -e "${YELLOW}Node.js not found. Installing...${NC}"
    
    if [ "$MACHINE" = "Mac" ]; then
        if command_exists brew; then
            brew install node
        else
            echo -e "${RED}Please install Homebrew first: https://brew.sh${NC}"
            exit 1
        fi
    elif [ "$MACHINE" = "Linux" ]; then
        curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
        sudo apt-get install -y nodejs
    fi
fi

# Check npm
echo "Checking npm..."
if command_exists npm; then
    NPM_VERSION=$(npm -v)
    echo -e "${GREEN}✓ npm ${NPM_VERSION} installed${NC}"
else
    echo -e "${RED}❌ npm not found${NC}"
    exit 1
fi

# Check Docker (optional but recommended)
echo "Checking Docker..."
if command_exists docker; then
    DOCKER_VERSION=$(docker --version)
    echo -e "${GREEN}✓ ${DOCKER_VERSION} installed${NC}"
else
    echo -e "${YELLOW}⚠ Docker not found (optional)${NC}"
    echo "For production deployment, consider installing Docker:"
    echo "https://docs.docker.com/get-docker/"
fi

echo ""
echo "================================"
echo "Installing n8n..."
echo "================================"

# Ask if user wants global or local installation
echo "How would you like to install n8n?"
echo "1) Global (recommended for local development)"
echo "2) Local (for this project only)"
read -p "Enter choice [1-2]: " install_choice

case $install_choice in
    1)
        echo "Installing n8n globally..."
        npm install -g n8n
        echo -e "${GREEN}✓ n8n installed globally${NC}"
        ;;
    2)
        echo "Installing n8n locally..."
        npm install n8n
        echo -e "${GREEN}✓ n8n installed locally${NC}"
        echo "To run: npx n8n"
        ;;
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac

echo ""
echo "================================"
echo "Setting up environment..."
echo "================================"

# Create .env file template if it doesn't exist
if [ ! -f ".env" ]; then
    cat > .env << EOF
# n8n Configuration
N8N_BASIC_AUTH_ACTIVE=true
N8N_BASIC_AUTH_USER=admin
N8N_BASIC_AUTH_PASSWORD=change_this_password

# Database (optional - uses SQLite by default)
# DB_TYPE=postgresdb
# DB_POSTGRESDB_HOST=localhost
# DB_POSTGRESDB_PORT=5432
# DB_POSTGRESDB_DATABASE=n8n
# DB_POSTGRESDB_USER=n8n
# DB_POSTGRESDB_PASSWORD=n8n

# Execution mode
EXECUTIONS_MODE=regular

# Security
N8N_ENCRYPTION_KEY=$(openssl rand -hex 16)

# API Keys (add your keys here)
# OPENAI_API_KEY=sk-...
# GITHUB_TOKEN=ghp_...
# GROQ_API_KEY=gsk_...

# n8n URL (for webhooks)
N8N_PROTOCOL=http
N8N_HOST=localhost
N8N_PORT=5678
WEBHOOK_URL=http://localhost:5678/
EOF
    echo -e "${GREEN}✓ Created .env file${NC}"
    echo -e "${YELLOW}⚠ Please edit .env and add your API keys${NC}"
else
    echo -e "${YELLOW}⚠ .env file already exists, skipping...${NC}"
fi

echo ""
echo "================================"
echo "Creating directory structure..."
echo "================================"

mkdir -p ~/.n8n/backups
mkdir -p ~/.n8n/logs
echo -e "${GREEN}✓ Created n8n directories${NC}"

echo ""
echo "================================"
echo "Setup Complete!${NC}"
echo "================================"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your API keys"
echo "2. Start n8n:"
if [ "$install_choice" = "1" ]; then
    echo "   ${GREEN}n8n start${NC}"
else
    echo "   ${GREEN}npx n8n start${NC}"
fi
echo ""
echo "3. Open browser: ${GREEN}http://localhost:5678${NC}"
echo "4. Import workflows from examples/ directory"
echo ""
echo "Documentation: https://docs.n8n.io"
echo ""
echo -e "${YELLOW}Don't forget to add your API keys to the .env file!${NC}"
