# LocalPlayer troubleshooting

Use this guide when a LocalPlayer command does not behave as expected. Run
commands in a terminal, and replace `VIDEO_ID` with the ID shown by
`localplayer list`.

>[!TIP]
>**Want to directly contact the developer? Follow this section -> [Contact Developer](#logs-and-asking-for-help)**

## Contents

- [First steps](#first-steps)
- [Where LocalPlayer stores data](#where-localplayer-stores-data)
- [Adding a video fails](#adding-a-video-fails)
- [A video is missing, will not play, or transcript search finds nothing](#a-video-is-missing-will-not-play-or-transcript-search-finds-nothing)
   - [Find the video](#find-the-video)
   - [Playback fails](#playback-fails)
   - [Transcript search returns no matches](#transcript-search-returns-no-matches)
- [Deleting a video](#deleting-a-video)
   - [The delete command cannot move the files](#the-delete-command-cannot-move-the-files)
- [LocalPlayer will not start or reports a database error](#localplayer-will-not-start-or-reports-a-database-error)
- [Logs and asking for help](#logs-and-asking-for-help)

## First steps

1. Copy the full command you ran and note what you expected to happen.
2. Read the complete error message. If the command printed a log-file location,
   check that log for more detail.
3. Check that you are using the intended operating-system account. LocalPlayer
   stores its vault separately for each user's home directory.
4. Retry once after closing any media player that might still be using the
   video file.

See all available commands and options with:

```text
localplayer --help
localplayer COMMAND --help
```

If you installed LocalPlayer from a source checkout, you can also run it with
`python -m localplayer`.

## Where LocalPlayer stores data

LocalPlayer currently stores its data under `~/.localplayer/`:

```text
~/.localplayer/
├── database/vault.db
├── downloads/<VIDEO_ID>/
├── logs/log.log
└── settings.toml
```

The database contains the video catalog, playback state, and transcript index.
The per-video download directory may contain the video, thumbnail, and subtitle
files. Do not delete `vault.db` to remove one video; doing so removes the whole
catalog and its saved playback state.

## Adding a video fails

The `add` command downloads a video and indexes available English subtitles.
It needs a working internet connection, and the video must be accessible to
`yt-dlp`.

1. Check that the URL is correct and can be opened in your browser.
2. Retry later if the error indicates a temporary network problem, rate limit,
   or restriction from the video provider.
3. Check that your account has enough free disk space and can write to
   `~/.localplayer/downloads/`.
4. If the download failed after creating a record, run `localplayer list` and
   check its status. The command may show it as `failed`.
5. If subtitles are unavailable, the video can still download; transcript
   search will not have subtitle text for that video.

Do not repeatedly retry a provider-side restriction in quick succession.

## Video missing, not playing or transcript search finds nothing

### Find the video

List the vault and copy the exact ID:

```text
localplayer list
localplayer info VIDEO_ID
```

`info` accepts a video ID or title. If a title is ambiguous, use the ID instead.

### Playback fails

Check that the video file shown by `localplayer info VIDEO_ID` still exists.
LocalPlayer tries `mpv` and `VLC`, then falls back to the operating system's
default application. You can request a player explicitly:

```text
localplayer play VIDEO_ID --player mpv
```

If the file is missing, the database entry may refer to a download that was
moved or removed outside LocalPlayer. Check `~/.localplayer/downloads/` for the
directory named after the video ID. Avoid deleting or moving other video
directories.

### Transcript search returns no matches

Transcript search only searches indexed subtitle text. A video may not have
English subtitles, or the words may not appear in its subtitles. Try a short,
distinctive word or phrase:

```text
localplayer search "distinctive phrase"
```

## Deleting a video

The `delete` command moves the video's download directory to the operating
system's trash/recycle bin, then removes the video and transcript records from
the database:

```text
localplayer delete VIDEO_ID
```

Check the title and ID shown by the command before confirming. The media files
are moved to trash rather than permanently erased; empty the trash separately
if you want to permanently remove them.

### The delete command cannot move the files

1. Close the video in any media player, then retry `localplayer delete VIDEO_ID`.
2. Check that the video directory exists and that your account can access it:
   `~/.localplayer/downloads/VIDEO_ID/`.
3. Check whether the trash/recycle-bin feature is available for your system
   and drive. LocalPlayer uses that feature through `send2trash`; it does not
   permanently delete files as a fallback.
4. If the command still fails, do not delete the database. Use your file
   manager to move only `~/.localplayer/downloads/VIDEO_ID/` to trash, then
   contact the developer with the command output and log.

If the folder is already missing but the video still appears in the vault
listing, the database entry may remain. In this version, the delete command may
not remove the database entry when the folder is missing. Do not edit the
database manually; contact the developer with the video ID and log instead.

If the media folder was moved to trash but the command then reports a database
error, restore that folder from trash before retrying the command. The retry
can then move it to trash and remove its database records together.

> **Current note:** In this version, `--force` is intended to skip the
> confirmation prompt, but its implementation may fail. Use the normal delete
> command and confirm interactively instead.

## LocalPlayer will not start or reports a database error

1. Run `localplayer --help` from the same terminal/environment where the
   application was installed.
2. Check the latest log at `~/.localplayer/logs/log.log`.
3. Check that the account can read and write `~/.localplayer/`, especially its
   `database/` and `logs/` directories.
4. Do not remove or rename `vault.db` as a first troubleshooting step. It
   contains your vault metadata and playback state.

If you suspect the database is damaged, make a copy of
`~/.localplayer/database/` before trying recovery steps or asking for help.

## Logs and asking for help

The application log is `~/.localplayer/logs/log.log`. It rotates old logs when
the current log reaches its size limit, so include relevant rotated logs if
the problem began earlier.

When reporting a problem, include:

- Your operating system and how you installed LocalPlayer.
- The command you ran and the complete error output.
- The relevant log lines and whether the problem can be reproduced.
- The video ID, if relevant.

Review logs before sharing them; they may contain video IDs, URLs, local file
paths, or other diagnostic details. Do not send your database or downloaded
media unless specifically requested through a trusted channel by the developer only.

For support, email [suyashkdube@gmail.com](mailto:suyashkdube@gmail.com?subject=LocalPlayer%20support%20request).
