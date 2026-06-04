Set-Location 'E:\InfromationSecurity\aes_project'

if (-not (Test-Path '.git')) {
  git init
}

git remote remove origin 2>$null

git remote add origin 'https://github.com/haritha380/Informationsecurity.git'

git add .
git commit -m 'Add AES comparison frontend'
git branch -M main
git push -u origin main
