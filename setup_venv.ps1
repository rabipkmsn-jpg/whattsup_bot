# PowerShell script to create and activate virtual environment, then install requirements
# Run in repository root: .\setup_venv.ps1

# Create venv in .venv (if not exists)
python -m venv .venv

# Ensure scripts are executable in current session
try {
    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force
} catch {
    Write-Host "Could not set execution policy (you may need to run PowerShell as admin). Continuing..."
}

# Activate venv for this PowerShell session
. .venv\Scripts\Activate.ps1

# Upgrade pip and install requirements
python -m pip install --upgrade pip
pip install -r requirements.txt

Write-Host "Virtual environment created and dependencies installed. Activate with: . .venv\Scripts\Activate.ps1"