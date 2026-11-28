# Garderobe-Terminal (Outfit Planner)

Eine Web-App für den Kleiderschrank, die als Terminal auf einem Tablet am Schrank hängt.
Sie zeigt die Outfit-Collagen des KI-Stil-Beraters, sortiert nach Stil-Kategorie, und alle eigenen Kleidungsstücke.
Tippt man auf ein Kleidungsstück, sieht man alle Outfits, in denen es vorkommt, immer mit Fotos.
Der Server (FastAPI, SQLModel/SQLite) indexiert den Foto-Ordner und die `outfits.json`-Zuordnung;
Favoriten und Status (`ok`, `waesche`, `kaputt`) speichert er selbst.

Projektaufbau und Konventionen stehen in [`CLAUDE.md`](../CLAUDE.md), der REST-Vertrag in [`api.md`](api.md).

## Lokale Entwicklung

Voraussetzungen: Python ≥ 3.12 und [uv](https://docs.astral.sh/uv/).

```bash
uv sync                                   # Abhängigkeiten installieren
GARDEROBE_DIR=/pfad/zum/schrank uv run uvicorn outfit_planner.app:create_app --factory --reload
uv run pytest -q                          # Tests
```

Im Browser: <http://localhost:8000>. Die Datenbank liegt standardmäßig in `./data` (git-ignoriert).

## Deployment auf dem Heimserver

Voraussetzungen: Docker mit Compose-Plugin.

```bash
git clone https://github.com/juliantrude/outfit-planner && cd outfit-planner
echo 'GARDEROBE_PATH=/srv/garderobe' > .env   # Pfad zum Foto-Ordner auf dem Server
docker compose up -d --build
```

Die App läuft dann auf Port 8000 des Servers (`http://<server>:8000`).
Der Dienst startet nach einem Neustart automatisch wieder (`restart: unless-stopped`).

### Der Foto-Ordner auf dem Server

Der Ordner mit den Kleidungsfotos und `Outfits/` muss auf den Server kommen, z. B. über:

- **Nextcloud-Sync**: Ordner im Nextcloud-Client synchronisieren und den lokalen Sync-Pfad als `GARDEROBE_PATH` eintragen.
- **rsync** vom Laptop: `rsync -av --delete ~/Garderobe/ server:/srv/garderobe/`

Der Container mountet den Ordner **nur lesend** (`:ro`). Die App schreibt nie in den Foto-Ordner;
Datenbank und Thumbnail-Cache liegen im Docker-Volume `garderobe-data` (Container-Pfad `/data`).
Der Container-Nutzer braucht Leserechte auf den Ordner.

## Konfiguration

| Variable         | Standard       | Bedeutung                                                         |
|------------------|----------------|-------------------------------------------------------------------|
| `GARDEROBE_DIR`  | — (Pflicht)    | Pfad zum Foto-Ordner. Im Container fest `/garderobe`.             |
| `DATA_DIR`       | `./data`       | Datenbank und Thumbnails. Im Container fest `/data`.              |
| `GARDEROBE_PATH` | `./garderobe`  | Nur für `compose.yaml`: Host-Pfad, der nach `/garderobe` gemountet wird. |

## Die `outfits.json`

Die Zuordnung von Outfits zu Kleidungsstücken steht in `outfits.json` im Foto-Ordner.
Format und Beispiel stehen in [`seed/README.md`](../seed/README.md) und `seed/outfits.json`.

Neue Collage in `Outfits/<Kategorie>/` ohne Eintrag ist kein Fehler: sie erscheint als Outfit ohne Kleidungsstücke.
Vor dem Einlesen lohnt ein Check, der fehlende Dateien, doppelte Outfits und Collagen ohne Eintrag meldet:

```bash
uv run python -m outfit_planner.check /srv/garderobe
```

Der Befehl endet mit Exit-Code 1, wenn er Probleme findet.

## Neu einlesen

Nach Änderungen am Foto-Ordner oder an `outfits.json` den Button **„Neu einlesen“** in der App drücken.
Er stößt den Abgleich mit dem Ordner an (`POST /api/sync`). Hinzugefügte, entfernte oder umbenannte Dateien
werden übernommen; Favoriten und Status bleiben für unveränderte Pfade erhalten.
Der Abgleich läuft beim Start des Servers ebenfalls.

## Tablet im Kiosk-Modus

1. Auf dem Tablet die Adresse `http://<server>:8000` im Browser öffnen.
2. Als Startbildschirm-Verknüpfung speichern (Chrome/Android: Menü → „Zum Startbildschirm hinzufügen“). Die App läuft dann als PWA ohne Browserleiste.
3. Den Bildschirm am Laden und ohne Sperre halten: Anzeige → Bildschirm-Timeout auf „nie“ (oder über die Kiosk-App).
4. Entweder **Android-Bildschirmfixierung** nutzen (Einstellungen → Sicherheit → Bildschirm anheften, bzw. „App anheften“),
   oder die kostenlose **Fully Kiosk Browser** App: Start-URL setzen, „Keep screen on“ aktivieren, Vollbild,
   und unter „Auto-Reload“ ein Intervall setzen, damit das Tablet nach Netzabbrüchen wieder die App zeigt.
