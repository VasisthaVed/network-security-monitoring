# Initialize Git repository
Write-Host "Initializing Git repository..."
git init

# Add all files
git add .

# Make initial commit
git commit -m "Initial commit"

# Add remote repository (uncomment and update with your repository URL)
# git remote add origin https://github.com/yourusername/network-security-monitoring.git
# git branch -M main
# git push -u origin main

Write-Host ""
Write-Host "Git repository initialized successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Create a new repository on GitHub"
Write-Host "2. Uncomment and update the remote repository URL in this script"
Write-Host "3. Run the script again to push to GitHub"
