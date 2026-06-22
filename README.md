# Microsoft Store Auto Installer v3.1

A small Python utility that helps download and install Microsoft Store `.appx`, `.appxbundle`, `.msix`, and `.msixbundle` packages manually when the Microsoft Store app or `winget --source msstore` is broken.

It asks for a Microsoft Store **Product ID**, fetches available package links from `store.rg-adguard.net`, selects the package matching your system architecture, downloads the main package and detected dependencies, and installs them using PowerShell `Add-AppxPackage`.

> **Important:** This project is not affiliated with Microsoft, OpenAI, WhatsApp, or rg-adguard. Use it only for apps you are legally allowed to install. Some Store apps may still fail if they require Store licensing, account entitlement, or a working Windows AppX deployment stack.

---

## Download

### Recommended release download

Download the Python file from the latest GitHub release:

```text
https://github.com/YOUR-GITHUB-USERNAME/msstore-auto-installer/releases/download/v3.1/msstore_auto_installer_v3_1.py
```

Replace `YOUR-GITHUB-USERNAME` with your GitHub username after you publish the repository.

### Raw file link

After uploading to GitHub, the raw file link will look like this:

```text
https://raw.githubusercontent.com/YOUR-GITHUB-USERNAME/msstore-auto-installer/main/msstore_auto_installer_v3_1.py
```

---

## Requirements

- Windows 10 or Windows 11
- Python 3.10 or newer
- Administrator PowerShell recommended
- Internet connection
- The following Python packages:
  - `requests`
  - `beautifulsoup4`
  - `packaging`
  - `tqdm`

Install them with:

```powershell
py -m pip install -r requirements.txt
```

Or manually:

```powershell
py -m pip install requests beautifulsoup4 packaging tqdm
```

---

## How to find a Microsoft Store Product ID

Open the Microsoft Store web page for the app.

Example:

```text
https://apps.microsoft.com/detail/9nksqgp7f2nh?hl=en-US&gl=US
```

The Product ID is the part after `/detail/`:

```text
9NKSQGP7F2NH
```

---

## How to run the script

### Step 1: Put the Python file in a folder

Create a folder somewhere easy, for example:

```text
C:\Users\YourName\Desktop\StoreBot
```

Place this file inside that folder:

```text
msstore_auto_installer_v3_1.py
```

If you also downloaded `requirements.txt`, place it in the same folder.

---

### Step 2: Copy the exact folder path from Explorer

1. Open the folder in Windows Explorer.
2. Click the address bar at the top.
3. It will turn into the real path, for example:

```text
C:\Users\YourName\Desktop\StoreBot
```

4. Copy that full path.

---

### Step 3: Open Administrator PowerShell

1. Press the Windows key.
2. Type:

```text
PowerShell
```

3. Right-click **Windows PowerShell**.
4. Click **Run as administrator**.

---

### Step 4: Navigate to the folder

In Administrator PowerShell, use `Set-Location`.

Example:

```powershell
Set-Location -LiteralPath "C:\Users\YourName\Desktop\StoreBot"
```

If your folder path has spaces, keep the quotes.

---

### Step 5: Install the Python requirements

Run:

```powershell
py -m pip install -r requirements.txt
```

If you do not have `requirements.txt`, run:

```powershell
py -m pip install requests beautifulsoup4 packaging tqdm
```

---

### Step 6: Run the installer

Run:

```powershell
py ".\msstore_auto_installer_v3_1.py"
```

The script will ask:

```text
Enter Microsoft Store Product ID:
```

Paste the Product ID, for example:

```text
9NKSQGP7F2NH
```

Then press Enter.

---

## One-line example

If the script is in:

```text
C:\Users\YourName\Desktop\StoreBot
```

Run:

```powershell
Set-Location -LiteralPath "C:\Users\YourName\Desktop\StoreBot"
py -m pip install -r requirements.txt
py ".\msstore_auto_installer_v3_1.py"
```

---

## Example: WhatsApp

Product page:

```text
https://apps.microsoft.com/detail/9nksqgp7f2nh?hl=en-US&gl=US
```

Product ID:

```text
9NKSQGP7F2NH
```

Run:

```powershell
py ".\msstore_auto_installer_v3_1.py"
```

Then paste:

```text
9NKSQGP7F2NH
```

---

## Troubleshooting

### `py` is not recognized

Install Python from:

```text
https://www.python.org/downloads/windows/
```

During installation, enable:

```text
Add python.exe to PATH
```

Then reopen PowerShell.

---

### `ModuleNotFoundError: No module named 'requests'`

Install the requirements:

```powershell
py -m pip install requests beautifulsoup4 packaging tqdm
```

---

### PowerShell cannot find the file

Make sure you are in the correct folder:

```powershell
Get-Location
Get-ChildItem
```

You should see:

```text
msstore_auto_installer_v3_1.py
requirements.txt
```

Then run:

```powershell
py ".\msstore_auto_installer_v3_1.py"
```

---

### Store or winget is broken

That is exactly the use case for this script. It does not use the Microsoft Store app or `winget` for the download/install flow. However, Windows still needs the AppX/MSIX deployment engine to work.

If installation fails, check these services:

```powershell
Get-Service AppXSvc, ClipSVC, InstallService, BITS, wuauserv
```

At minimum, `AppXSvc` should be available.

---

### Add-AppxPackage fails

Common causes:

- You are not running PowerShell as administrator.
- The selected package is not compatible with your Windows build.
- A required dependency was not available.
- The app requires Store licensing or account entitlement.
- Windows AppX deployment is damaged or disabled.

---

## Security notes

This tool downloads package links returned by `store.rg-adguard.net`, which generally resolve to Microsoft delivery/CDN URLs. You should still be careful:

- Only use apps you trust.
- Prefer free/public Microsoft Store apps.
- Do not install packages from unknown mirrors.
- Do not run modified versions of this script from untrusted sources.
- If you improve this script, consider adding digital signature checks before installation.

---

## Known limitations

- Not all Microsoft Store apps can be installed this way.
- Paid apps, licensed apps, or apps with account entitlement checks may fail.
- Some packages may require dependencies that are not listed clearly.
- The package parser may need updates if `store.rg-adguard.net` changes its HTML output.
- This script is designed for Windows, not macOS or Linux.

---

## Repository files

Recommended GitHub repository structure:

```text
msstore-auto-installer/
├─ msstore_auto_installer_v3_1.py
├─ requirements.txt
├─ README.md
└─ LICENSE
```

---

## License

MIT License. See `LICENSE`.
