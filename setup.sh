#!/bin/bash
# Quick start script for HydroSmart development

echo "🚀 Starting HydroSmart Setup..."

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
echo "✅ Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Create .env file if not exists
if [ ! -f ".env" ]; then
    echo "⚙️ Creating .env file from template..."
    cp .env.example .env
    echo "⚠️ Please edit .env with your configuration"
fi

# Run migrations
echo "🗄️ Running database migrations..."
python manage.py migrate

# Create superuser if needed
read -p "Create superuser? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    python manage.py createsuperuser
fi

# Collect static files
echo "📦 Collecting static files..."
python manage.py collectstatic --noinput

# Display startup info
echo ""
echo "✨ HydroSmart Setup Complete!"
echo ""
echo "📍 Start development server with:"
echo "   source venv/bin/activate"
echo "   python manage.py runserver 0.0.0.0:8000"
echo ""
echo "🌐 Access admin at: http://localhost:8000/admin/"
echo "🌐 Access app at: http://localhost:8000/adminpanel/"
echo ""
echo "🔒 Default credentials:"
echo "   Username: admin"
echo "   Password: admin@123"
echo ""
