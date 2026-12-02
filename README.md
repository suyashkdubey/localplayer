# LocalPlayer

LocalPlayer is an offline-first media vault for downloading videos, keeping them
organized on your computer, and searching their subtitles without an internet
connection. It provides a command-line interface for managing your library and
opening videos in a desktop media player.

 **Status:** LocalPlayer is under active development. Commands, options, and
 stored data may change between releases.

>[!IMPORTANT]
> Please read the [Current Limitations](#current-limitations) first in order to know about the limitations of this application.

## Features

- Download and organize videos with [`yt-dlp`](https://github.com/yt-dlp/yt-dlp).
- Store video details and playback position in a local SQLite database.
- Save available English subtitles and index their text for offline search.
- Browse and inspect your local video library from the terminal.
- Launch videos in `mpv`, `VLC`, or your operating system's default player.
- Keep rotating application logs for troubleshooting.

## Requirements

- Python 3.10 or newer.
- An internet connection for downloading videos.
- A desktop media player is optional. LocalPlayer looks for `mpv` and `vlc`
  first, then falls back to the operating system's default player.

## Install

Clone the repository and install it with pip:

```bash
git clone https://github.com/suyashkdubey/localplayer.git
cd localplayer
python -m pip install .
```

The `localplayer` command will then be available in the active Python
environment. To install from a source checkout for development, create and
activate a virtual environment before running the install command.

## Quick start

```bash
# See all commands and options
localplayer --help

# Add a YouTube video to your vault
localplayer add "https://www.youtube.com/watch?v=VIDEO_ID"

# List saved videos
localplayer list

# Search indexed subtitle text
localplayer search "binary search"

# Show details for a video (use its ID or a title)
localplayer info VIDEO_ID

# Play a video, starting at 90 seconds
localplayer play VIDEO_ID --at 90
```

### Commands

| Command | Description |
| --- | --- |
| `localplayer add URL` | Download a video, save available English subtitles, and index them. |
| `localplayer list` | List videos in the vault. |
| `localplayer list --status ready` | Filter videos by `queued`, `downloading`, `ready`, or `failed` status. |
| `localplayer search QUERY` | Search subtitle text indexed from downloaded videos. |
| `localplayer info VIDEO_ID` | Show details for a video. A title can be used instead of an ID. |
| `localplayer play VIDEO_ID` | Open a saved video. |

Use `localplayer COMMAND --help` for command-specific options. The `add`
command accepts `--verbose` (or `-v`) to show detailed logs in the terminal.
You can also pass `--verbose` before any command.

For playback, `--at SECONDS` (or `-t`) selects a starting position, and
`--player NAME` (or `-p`) selects a player executable:

```bash
localplayer play VIDEO_ID --at 120 --player mpv
```

## Local data and logs

LocalPlayer keeps its data under `~/.localplayer/`:

```text
~/.localplayer/
├── database/vault.db
├── downloads/
├── logs/log.log
└── settings.toml
```

The settings file is created from the bundled defaults when the application
first initializes. Logs rotate at 2 MB, keeping the current log and up to three
backups. Warnings and errors are shown in the terminal by default; `--verbose`
enables detailed terminal logging. File logs include application diagnostics
from the CLI, downloader, subtitle parser, and database.

## Current limitations

- **One of major limitations is sometimes a youtube video cannot be downloaded due to rate limits or restrictions from youtube servers. (Note that this is an youtube's server side issue not localplayer issue)**
- Only videos saved in the local vault can be listed, searched, inspected, or
  played by LocalPlayer.
- Transcript search depends on subtitles being available for the video.
- Downloads request English subtitles; a video may not have any.
- GUI, cloud synchronization, and network sharing are not currently available.

## Development

Install the project in editable mode to work on the source:

```bash
python -m pip install -e .
```

Run the CLI directly from the checkout with:

```bash
python -m localplayer --help
```
