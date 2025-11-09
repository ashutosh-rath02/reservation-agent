"""Installation script for GoodFoods Reservation System."""
import subprocess
import sys
import os

def install_dependencies():
    """Install all Python dependencies with NumPy workaround."""
    print("Installing dependencies...")
    
    # Upgrade pip
    subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], check=True)
    
    # Install numpy first (pre-built wheels to avoid compilation)
    print("Installing NumPy (pre-built wheels)...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "--only-binary", ":all:", "numpy"], check=True)
    except:
        print("Warning: Could not install NumPy from pre-built wheels, trying regular install...")
        subprocess.run([sys.executable, "-m", "pip", "install", "numpy<2.0.0,>=1.24.0"], check=True)
    
    # Install other requirements
    print("Installing other dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
    
    print("\n✅ Installation complete!")
    print("\nNext steps:")
    print("1. Create a .env file with your GOOGLE_API_KEY")
    print("2. Run: python seed.py")
    print("3. Run: python main.py (in one terminal)")
    print("4. Run: python run_frontend.py (in another terminal)")

if __name__ == "__main__":
    install_dependencies()

