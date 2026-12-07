<div align="center">

# LocalPlayer

### Your offline-first media vault.

Download media, preserve the experience, resume playback, and search every spoken word — all from your terminal.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Status](https://img.shields.io/badge/Status-Active%20Development-orange)](https://github.com/suyashkdubey/localplayer)

[**Download**](#installation) · [**Quick Start**](#quick-start) · [**Commands**](#command-reference) · [**Documentation**](README.md) · [**Troubleshooting**](src/localplayer/troubleshooting_cli.md)

</div>

---

## Table of Contents

- [Why LocalPlayer?](#why-localplayer)
- [The Vault, at a Glance](#the-vault-at-a-glance)
- [How It Works](#how-it-works)
- [Installation](#installation)
  - [Requirements](#requirements)
  - [Install from Official Python Repository](#install-from-official-python-repository)
  - [Install from GitHub](#install-from-github)
  - [Development installation](#development-installation)
- [Quick Start](#quick-start)
- [Command Reference](#command-reference)
- [Search Offline. Jump to the Exact Moment.](#search-offline-jump-to-the-exact-moment)
- [Your Data Lives Locally](#your-data-lives-locally)
  - [Local by design](#local-by-design)
- [Playback](#playback)
  - [Player selection](#player-selection)
- [Deletion and Privacy](#deletion-and-privacy)
- [Troubleshooting](#troubleshooting)
- [Current Limitations](#current-limitations)
- [Project Roadmap](#project-roadmap)
- [Built With](#built-with)
- [Contributing](#contributing)
- [Support](#support)
- [Project Links](#project-links)

## Why LocalPlayer?

Streaming platforms make content easy to find, but not easy to keep. Videos disappear, connections fail, and finding one sentence across a long library means rewatching or scrubbing through timelines.

**LocalPlayer turns supported video sources into a searchable, persistent local library.**

- **Own the experience:** store video files on your own computer.
- **Watch offline:** open downloads without an internet connection.
- **Search instantly:** find a phrase and jump to the exact timestamp.
- **Resume naturally:** remember your playback position.
- **Stay in control:** data, downloads, settings, and logs live in one local vault.

> LocalPlayer is currently under active development. Commands and stored data may change between releases.

## The Vault, at a Glance

| Feature | What you get |
|---|---|
| **One command downloads** | Metadata, video, thumbnail, and available English subtitles through `yt-dlp` |
| **Local catalog** | Searchable SQLite records for title, channel, duration, status, size, and paths |
| **Transcript search** | Fast full-text search across downloaded subtitle cues |
| **Timestamp navigation** | Search results include a ready-to-use playback timestamp |
| **Playback tracking** | Resume from a requested position and store playback state |
| **Flexible players** | Prefer `mpv` or `VLC`; otherwise use the operating-system default |
| **Safe removal** | Move an entire video download folder to the system trash before catalog cleanup |
| **Built-in diagnostics** | Rotating logs plus a terminal troubleshooting guide |

## How It Works

```text
  Video URL
      │
      ▼
  yt-dlp metadata + media download
      │
      ├── video file ────────────────┐
      ├── thumbnail ─────────────────┤
      └── English subtitles ─────────┤
                                     ▼
                         ~/.localplayer/
                         ├── downloads/<video-id>/
                         ├── database/vault.db
                         ├── logs/log.log
                         └── settings.toml
                                     │
                                     ▼
                      SQLite + FTS5 transcript index
                                     │
                    ┌────────────────┼────────────────┐
                    ▼                ▼                ▼
                  List             Search            Play
```

Every catalog entry begins with a download status and is updated as work progresses:

```text
queued → downloading → ready
                  └────→ failed
```

## Installation

### Requirements

- Python **3.10 or newer**
- Internet access for downloads
- `mpv`, `VLC`, or another OS-supported media player *(optional)*

## Install from Official Python Repository
```bash
pip install localplayer
```

After installation, run `localplayer --help` to know all the available commands

### Install from GitHub

```bash
git clone https://github.com/suyashkdubey/localplayer.git
cd localplayer
python -m pip install .
```

After installation, the `localplayer` command is available in your active Python environment.

### Development installation

```bash
python -m pip install -e .
python -m localplayer --help
```

## Quick Start

```bash
# Discover commands
localplayer --help

# Download a video and index its available English subtitles
localplayer add "https://www.youtube.com/watch?v=VIDEO_ID"

# Browse the local vault
localplayer list

# Find a phrase in every indexed transcript
localplayer search "binary search"

# Inspect an entry by ID or title
localplayer info VIDEO_ID

# Resume at 90 seconds
localplayer play VIDEO_ID --at 90
```

## Command Reference

| Command | Purpose |
|---|---|
| `localplayer add URL` | Download a video, save metadata and thumbnail data, retrieve available English subtitles, and update the local index. |
| `localplayer list` | Display every saved video with its ID, title, duration, status, and size. |
| `localplayer list --status ready` | Filter entries by `queued`, `downloading`, `ready`, or `failed`. |
| `localplayer search QUERY` | Search transcript text and return matching cues, video titles, and timestamps. |
| `localplayer info VIDEO_ID` | Show title, channel, status, duration, size, file path, and subtitle path. |
| `localplayer play VIDEO_ID` | Open a downloaded video in `mpv`, `VLC`, or the system default. |
| `localplayer play VIDEO_ID --at 120 --player mpv` | Start at a timestamp and choose a specific player. |
| `localplayer delete VIDEO_ID` | Confirm and move the video's download directory to trash, then remove its vault records. |
| `localplayer guide` | Open the interactive terminal troubleshooting guide. |

Append `--help` to any command for options:

```bash
localplayer add --help
localplayer play --help
```

Use `--verbose` (`-v`) for detailed terminal diagnostics:

```bash
localplayer --verbose add "https://www.youtube.com/watch?v=VIDEO_ID"
```

## Search Offline. Jump to the Exact Moment.

LocalPlayer parses downloaded subtitle cues into SQLite's FTS5 full-text index. Search is performed against your local vault — it does not require a server or send library queries to the cloud.

```text
$ localplayer search "binary search"

╭─ Search Result ─────────────────────────────────────────╮
│ Index │ Title             │ Duration │ Cue Text          │
│ 0     │ Algorithms 101    │ 4:32     │ ...binary search...│
╰─────────────────────────────────────────────────────────╯
```

> Transcript quality and availability depend on the source providing subtitles. LocalPlayer downloads English subtitles when they are available.

## Your Data Lives Locally

LocalPlayer creates its own isolated vault in your home directory:

```text
~/.localplayer/
├── database/
│   └── vault.db
├── downloads/
│   └── <VIDEO_ID>/
├── logs/
│   ├── log.log
│   └── log.log.1 ... log.log.3
└── settings.toml
```

The settings file is generated from bundled defaults on first initialization. Application logs rotate at approximately 2 MB and retain up to three backups.

### Local by design

- No account required
- No cloud synchronization
- No network library sharing
- Database and media remain on the local machine
- The download directory is organized by video ID

## Playback

LocalPlayer resolves an entry by exact video ID or title, verifies that the local file exists, stores the requested starting position, and launches the best available player.

### Player selection

1. `--player NAME` uses that executable explicitly.
2. Otherwise, LocalPlayer looks for `mpv`.
3. It then looks for `VLC`.
4. If neither is found, it falls back to the operating-system default application.

Start at a position with:

```bash
localplayer play VIDEO_ID --at 90
```

Choose a player with:

```bash
localplayer play VIDEO_ID --player vlc
```

## Deletion and Privacy

Delete a download by ID or title:

```bash
localplayer delete VIDEO_ID
```

LocalPlayer displays the media details and asks for confirmation. On success, it:

1. Moves the entire per-video download directory to the system trash/recycle bin.
2. Removes the video and transcript records from the SQLite database.
3. Reports the deleted title and video ID.

Do not delete `vault.db` to remove a single video — it contains the entire catalog and playback state.

## Troubleshooting

Start with the built-in guide:

```bash
localplayer guide
```

You can also open the complete [troubleshooting guide](src/localplayer/troubleshooting_cli.md), covering:

- Download failures and provider restrictions
- Missing or moved media files
- Missing transcripts
- Player selection problems
- Deletion issues
- Database and startup errors
- Log collection and support requests

Logs are stored at `~/.localplayer/logs/log.log`. Review them before sharing: they may contain URLs, video IDs, and local paths.

## Current Limitations

- YouTube or other providers may restrict or rate-limit downloads; provider-side restrictions are outside LocalPlayer's control.
- Provider internet access is required for downloading; playback does not require a connection.
- The local vault only includes videos added through LocalPlayer.
- Search requires indexed subtitle text and currently requests English subtitles.
- The desktop GUI, cloud synchronization, and LAN sharing are not included in the current release.
- The project is in active development, so data formats and command behavior may change.

## Project Roadmap

The public [roadmap](roadmap.md) currently outlines:

- Decoupled core architecture
- Reliable media, thumbnail, and subtitle downloading
- SQLite status and playback tracking
- Instant SQLite FTS5 transcript search
- Production-grade rotating logs
- CLI and future GUI interfaces

Future versions may add cloud storage integration and Wi-Fi peer sharing.

## Built With

- [Python 3](https://www.python.org/) — core application runtime
- [Typer](https://typer.tiangolo.com/) — command-line interface
- [Rich](https://rich.readlib.dev/) — terminal tables, progress, and output
- [Textual](https://textual.textualize.io/) — terminal troubleshooting interface
- [SQLite](https://sqlite.org/) — catalog, playback state, and FTS5 index
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — provider downloads and metadata
- [send2trash](https://github.com/hsoft/send2trash) — safe file deletion

## Contributing

Contributions are welcome. For bug fixes and features:

```bash
git clone https://github.com/suyashkdubey/localplayer.git
cd localplayer
python -m pip install -e .
```

Before submitting a change:

1. Keep vault, downloader, database, and CLI responsibilities separated.
2. Preserve existing command behavior unless the change intentionally updates it.
3. Test downloads and database changes locally.
4. Do not commit downloaded media, vault databases, logs, or credentials.

## Support

For bugs or setup help, email [suyashkdube@gmail.com](mailto:suyashkdube@gmail.com?subject=LocalPlayer%20support%20request).

Please include:

- Your operating system and installation method
- The exact command and complete error output
- Relevant lines from `~/.localplayer/logs/log.log`
- Whether the issue is reproducible

## Project Links

- [GitHub repository](https://github.com/suyashkdubey/localplayer)
- [Roadmap](roadmap.md)
- [Troubleshooting guide](src/localplayer/troubleshooting_cli.md)

---

<div align="center">

**LocalPlayer** — download it. Organize it. Search it. Watch it locally.

<a href="#localplayer">Back to top ↑</a>

</div>
