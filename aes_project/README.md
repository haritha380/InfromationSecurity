# AES Comparison Project

This project compares Standard AES-128 with a key-dependent Dynamic AES variant and includes a frontend dashboard that displays the generated results.

## Run the analysis pipeline

Install dependencies:

```powershell
pip install matplotlib numpy
```

Generate metrics, benchmarks, plots, and the JSON summary:

```powershell
python main.py
```

## Open the frontend dashboard

Start the local server:

```powershell
python serve_frontend.py
```

Open this URL in your browser:

```text
http://127.0.0.1:8000/frontend/
```

The dashboard reads `results/summary.json` plus the PNG files inside `results/`.

## Connect this folder to GitHub

If your GitHub repository already exists, run these commands from `E:\InfromationSecurity\aes_project` to connect this code to `https://github.com/haritha380/Informationsecurity`:

```powershell
git init
git remote add origin https://github.com/haritha380/Informationsecurity.git
git add .
git commit -m "Add AES comparison frontend"
git branch -M main
git push -u origin main
```

If the repository already has a remote, only keep the `git remote add origin ...` line if `git remote -v` shows no remote yet.

## Files of interest

- `main.py`: generates metrics, benchmarks, plots, and `results/summary.json`
- `frontend/index.html`: dashboard shell
- `frontend/styles.css`: dashboard styling
- `frontend/app.js`: loads the summary and renders cards/plots
- `serve_frontend.py`: local static file server for the dashboard
