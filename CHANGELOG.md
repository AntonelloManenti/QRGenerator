# Changelog

Tutte le modifiche rilevanti di **QRGenerator** sono documentate in questo file.  
Ad ogni nuova release su GitHub, il workflow `.github/workflows/release.yml` estrae automaticamente la sezione corrispondente a `APP_VERSION` per popolare le note di rilascio.

---

## [1.0.3-beta.1] - 2026-12-06
### Modifiche rispetto alla v1.0.2-beta.2
- **Nuova icona arancione per la Beta (`icona_beta.ico`)**: sostituita l'icona blu con una versione dedicata a sfondo **arancione** su setup `.exe`, eseguibile, finestra dell'app, taskbar e collegamenti Start/Desktop, per distinguere a colpo d'occhio `QR Generator Beta` dalla versione stabile.
- **Aggiornamento automatico icone Windows**: aggiunto `ChangesAssociations=yes` nell'installer per forzare l'aggiornamento della cache delle icone di Esplora Risorse al termine dell'update.

---

## [1.0.2] - 2026-12-06
### Modifiche rispetto alla v1.0.1
- **Installer Windows**: aggiunta la scelta esplicita per creare il collegamento nel **menu Start** (oltre all'icona sul Desktop).
- **Installer Windows**: aggiunto nella schermata finale il suggerimento per fissare l'app sulla **barra delle applicazioni (Taskbar)** o su **Start**.
- **Canali Stabile / Beta**: aggiunto supporto ai canali separati (`main` Stabile e `dev` Beta/Pre-release) con indicazione del canale nella finestra **Info** e installazione affiancata `QR Generator Beta`.

---

## [1.0.2-beta.2] - 2026-12-06
### Modifiche rispetto alla v1.0.2-beta.1
- **Installer Beta**: aggiunta la casella per scegliere il collegamento nel **menu Start** (oltre al Desktop) e il promemoria finale per fissare l'icona sulla **Taskbar** / **Start**.

---

## [1.0.2-beta.1] - 2026-12-06
### Modifiche rispetto alla v1.0.1
- Prima Pre-release del canale **Beta** (`QR Generator Beta`), installabile in parallelo alla versione stabile con aggiornamenti automatici dedicati alle Pre-release.

---

## [1.0.1] - 2026-12-06
### Modifiche rispetto alla v1.0.0
- Aggiunto **menu in alto a destra (`☰ Menu`)** con le voci **Info** e **Disinstalla**.
- Aggiunta finestra **Info** con versione, autore, licenza MIT, link a GitHub, verifica in tempo reale di nuovi aggiornamenti e pulsante **Forza aggiornamento**.
- Aggiunta funzione **Disinstalla** completa direttamente dal menu dell'app (solo per installazioni tramite setup).

---

## [1.0.0] - 2026-12-06
### Prima release ufficiale
- Generatore QR Code desktop con interfaccia `customtkinter`, anteprima dinamica, logo opzionale (Comune di Salò precaricato o personalizzato), slider dimensioni QR/logo ed esportazione PNG.
- Distribuzione tramite installer Windows Inno Setup (`qrgenerator_setup_v1.0.0.exe`) con controllo e aggiornamento automatico da GitHub Releases all'avvio.
