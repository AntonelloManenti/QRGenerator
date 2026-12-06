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
1. Apri la pagina [Ultima versione stabile su GitHub Releases](https://github.com/AntonelloManenti/QRGenerator/releases/latest) *(link diretto all'ultima versione stabile pubblicata)*.
2. Scarica l'installer Windows più recente (a partire dalla versione `v1.0.0`, es. `qrgenerator_setup_v1.0.2.exe`).
3. Avvia il file di setup e segui la procedura guidata:
   - Di default l'installazione avviene **per singolo utente** (senza richiedere privilegi di amministratore), così da consentire gli aggiornamenti automatici senza blocchi UAC.
   - Durante il setup è comunque possibile scegliere l'installazione per tutti gli utenti del PC e selezionare i collegamenti nel menu Start e sul Desktop.
4. Avvia **QR Generator** dal menu Start (o dal collegamento sul Desktop, se selezionato).

- **Ultima versione Beta (test):** [QR Generator Beta `v1.0.2-beta.2`](https://github.com/AntonelloManenti/QRGenerator/releases/tag/v1.0.2-beta.2) *(si installa affiancata alla versione stabile come `QR Generator Beta`)*.
- **Tutte le release (stabili e beta):** [Elenco completo di tutte le GitHub Releases](https://github.com/AntonelloManenti/QRGenerator/releases).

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

#### Pubblicare una nuova versione e test Beta (Manutentori)
Il repository include un workflow GitHub Actions (`.github/workflows/release.yml`) con **due canali separati** (e compilazione attiva **solo quando cambia `APP_VERSION`**, non per modifiche a README o screenshot):
- **Canale Beta / Test (branch `dev`):** imposta una versione con suffisso `-beta.X` (es. `APP_VERSION = "1.0.2-beta.1"`) e fai push su `dev`. GitHub Actions pubblica una **Pre-release** con `qrgenerator_setup_beta_v1.0.2-beta.1.exe` che installa **`QR Generator Beta`** in affiancamento alla versione stabile, senza inviare nulla agli utenti finali.
- **Canale Stabile / Produzione (branch `main`):** dopo aver testato la beta, fai merge di `dev` su `main`, imposta la versione stabile (es. `APP_VERSION = "1.0.2"`) e fai push su `main`. GitHub Actions pubblica la **Release ufficiale** (`qrgenerator_setup_v1.0.2.exe`) e tutti gli utenti installati ricevono l'aggiornamento al successivo avvio.

---

## English

### Features
- Generate high-error-correction (`H`) QR codes from any URL.
- Optionally embed a circular logo at the center (preloaded institutional logo or any custom `.png`/`.jpg` image).
- Adjust QR code size (`300–1000 px`) and logo size (`30–250 px`) with live preview.
- Export directly to optimized `.png` files.

### Installation (Windows)
1. Go to the [Latest Stable Release on GitHub](https://github.com/AntonelloManenti/QRGenerator/releases/latest) *(direct link to the latest stable version)*.
2. Download the latest Windows installer (starting from `v1.0.0`, e.g. `qrgenerator_setup_v1.0.2.exe`).
3. Run the setup executable and follow the wizard:
   - By default, QRGenerator installs **per-user** (no administrator privileges required), which also allows seamless silent auto-updates.
   - During setup you can choose a system-wide installation and select Start Menu and Desktop shortcuts.
4. Launch **QR Generator** from the Start menu (or desktop shortcut, if selected).

- **Latest Beta version (testing):** [QR Generator Beta `v1.0.2-beta.2`](https://github.com/AntonelloManenti/QRGenerator/releases/tag/v1.0.2-beta.2) *(installs side-by-side as `QR Generator Beta`)*.
- **All releases (stable & beta):** [Full list of all GitHub Releases](https://github.com/AntonelloManenti/QRGenerator/releases).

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

#### Publishing releases & Beta testing (Maintainers)
This repository includes a GitHub Actions workflow (`.github/workflows/release.yml`) with **two isolated channels** (building **only when `APP_VERSION` changes**, never for README/screenshot-only commits):
- **Beta / Test channel (`dev` branch):** set a pre-release version (e.g. `APP_VERSION = "1.0.2-beta.1"`) and push to `dev`. GitHub Actions publishes a **Pre-release** (`qrgenerator_setup_beta_v1.0.2-beta.1.exe`) installing **`QR Generator Beta`** side-by-side with the stable app, completely invisible to production users.
- **Stable / Production channel (`main` branch):** once verified, merge `dev` into `main`, set the stable version (e.g. `APP_VERSION = "1.0.2"`), and push to `main`. GitHub Actions publishes the official **Release** (`qrgenerator_setup_v1.0.2.exe`) and all installed users auto-update on next launch.

---

## Screenshots

### Interfaccia principale / Main Interface
![Main Interface](img/Screenshot.png)

### QR Code generato con logo / Generated QR Code with Logo
![Generated QR Code with Logo](img/Screenshot%202.png)

---

## Licenza / License
Rilasciato sotto [Licenza MIT](LICENSE) / Released under the [MIT License](LICENSE).
