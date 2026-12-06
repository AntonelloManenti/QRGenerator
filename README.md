# QRGenerator

Generatore di QR Code semplice, pulito, leggero e gratuito per la pubblica amministrazione.  
*Simple, clean, lightweight, and free QR Code Generator for your public administration.*

[Italiano](#italiano) • [English](#english) • [Screenshots](#screenshots)

---

## Italiano

### Funzionalità
- Generazione di QR Code ad alta correzione d'errore (`H`) a partire da qualsiasi link.
- Inserimento opzionale di un logo circolare al centro (logo istituzionale precaricato oppure caricamento di un file `.png`/`.jpg` personalizzato).
- Regolazione della dimensione del QR Code (`300–1000 px`) e del logo (`30–250 px`) con anteprima in tempo reale.
- Salvataggio diretto in formato `.png` ottimizzato.

### Installazione (Windows)
1. Apri la pagina [GitHub Releases](https://github.com/AntonelloManenti/QRGenerator/releases/latest).
2. Scarica l'installer Windows più recente (a partire dalla versione `v1.0.0`, es. `qrgenerator_setup_v1.0.0.exe`).
3. Avvia il file di setup e segui la procedura guidata:
   - Di default l'installazione avviene **per singolo utente** (senza richiedere privilegi di amministratore), così da consentire gli aggiornamenti automatici senza blocchi UAC.
   - Durante il setup è comunque possibile scegliere l'installazione per tutti gli utenti del PC.
4. Avvia **QR Generator** dal menu Start (o dal collegamento sul Desktop, se selezionato).

#### Avvio da codice sorgente (Sviluppatori)
Richiede Python 3.11 o superiore:
```bash
git clone https://github.com/AntonelloManenti/QRGenerator.git
cd QRGenerator
pip install -r requirements.txt
python qr_generator.py
```

### Aggiornamenti Automatici
- Ad ogni avvio dell'applicazione installata su Windows, viene effettuato un controllo in background sulle [GitHub Releases](https://github.com/AntonelloManenti/QRGenerator/releases/latest) senza rallentare l'apertura della finestra.
- Se viene rilevata una versione più recente, compare una finestra che avvisa della disponibilità dell'aggiornamento e chiede conferma.
- Alla conferma, l'app scarica il nuovo installer mostrando la barra di avanzamento, esegue l'aggiornamento in modalità silenziosa tramite Inno Setup e riavvia automaticamente la nuova versione.
- In assenza di connessione internet (o se la versione è già aggiornata), il controllo viene saltato silenziosamente e l'app funziona normalmente offline.

#### Pubblicare una nuova versione (Manutentori)
Il repository include un workflow GitHub Actions (`.github/workflows/release.yml`) che compila automaticamente l'eseguibile (`PyInstaller`) e l'installer Windows (`Inno Setup`) **solo quando cambia la versione** (non quando modifichi README o screenshot):
1. Incrementa `APP_VERSION` in `qr_generator.py` (es. da `"1.0.0"` a `"1.0.1"`).
2. Fai commit e push su `main` (oppure crea e pusha un tag `v1.0.1`).
3. GitHub Actions compila automaticamente `qrgenerator_setup_v1.0.1.exe` e pubblica la nuova Release su GitHub.
4. Chi ha già installato l'applicazione riceverà e installerà automaticamente l'aggiornamento al successivo avvio.

---

## English

### Features
- Generate high-error-correction (`H`) QR codes from any URL.
- Optionally embed a circular logo at the center (preloaded institutional logo or any custom `.png`/`.jpg` image).
- Adjust QR code size (`300–1000 px`) and logo size (`30–250 px`) with live preview.
- Export directly to optimized `.png` files.

### Installation (Windows)
1. Go to the [GitHub Releases](https://github.com/AntonelloManenti/QRGenerator/releases/latest) page.
2. Download the latest Windows installer (starting from `v1.0.0`, e.g. `qrgenerator_setup_v1.0.0.exe`).
3. Run the setup executable and follow the wizard:
   - By default, QRGenerator installs **per-user** (no administrator privileges required), which also allows seamless silent auto-updates.
   - If preferred, you can choose a system-wide installation during setup.
4. Launch **QR Generator** from the Start menu (or desktop shortcut, if selected).

#### Run from source (Developers)
Requires Python 3.11+:
```bash
git clone https://github.com/AntonelloManenti/QRGenerator.git
cd QRGenerator
pip install -r requirements.txt
python qr_generator.py
```

### Automatic Updates
- Every time the installed Windows app starts, it checks the [GitHub Releases](https://github.com/AntonelloManenti/QRGenerator/releases/latest) API in the background without slowing down startup.
- If a newer version is available, a dialog notifies you and asks whether to update.
- Upon confirmation, the app downloads the new installer with a progress bar, runs Inno Setup silently, replaces the files, and restarts automatically into the updated version.
- If there is no internet connection (or no newer release exists), the check fails silently and the app works normally offline.

#### Publishing a new release (Maintainers)
This repository includes a GitHub Actions workflow (`.github/workflows/release.yml`) that automatically builds the Windows executable (`PyInstaller`) and installer (`Inno Setup`) **only when the version changes** (not when updating the README or screenshots):
1. Update `APP_VERSION` in `qr_generator.py` (for example, from `"1.0.0"` to `"1.0.1"`).
2. Commit and push to `main` (or push a tag `v1.0.1`).
3. GitHub Actions automatically builds `qrgenerator_setup_v1.0.1.exe` and publishes a new GitHub Release.
4. Existing installations will detect and install the update automatically on next launch.

---

## Screenshots

### Interfaccia principale / Main Interface
![Main Interface](img/Screenshot.png)

### QR Code generato con logo / Generated QR Code with Logo
![Generated QR Code with Logo](img/Screenshot%202.png)

---

## Licenza / License
Rilasciato sotto [Licenza MIT](LICENSE) / Released under the [MIT License](LICENSE).
