import sqlite3
import logging
from pathlib import Path
from datetime import datetime, timezone

from localplayer.core.paths import get_db_path
from localplayer.core.models import VideoStatus, VideoRecord, TranscriptMatch

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manage video, playback, and transcript data in a SQLite database.

    The manager initializes the database schema on construction and provides
    operations to create or update video records, retrieve and list videos,
    save playback progress, index and search transcript cues, and delete
    videos. Connections enable foreign-key enforcement and use row objects
    for query results.
    """

    def __init__(self, db_path: Path | None = None) -> None:
        """Create a manager for ``db_path`` and initialize its schema.

        Args:
            db_path: Optional SQLite database path. When omitted, the
                application default path is used.
        """
        self._foreign_key_turned_on = False
        self.db_path = db_path or get_db_path()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Open a SQLite connection with row access and foreign keys enabled.

        Returns:
            A configured SQLite connection. The caller is responsible for
            closing it, typically by using it as a context manager.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        if self._foreign_key_turned_on is False:
            logger.debug("Sqlite3 | Turning on foreign_keys | PRAGMA foreign_keys = ON")
            self._foreign_key_turned_on = True
        conn.execute("PRAGMA foreign_keys = ON")

        return conn

    def _init_db(self) -> None:
        """Create required tables and the transcript full-text index if absent.

        WAL journaling is enabled during initialization. Initialization errors
        are logged and re-raised.
        """
        logger.info("Sqlite3 | Initializing database | path=%s", self.db_path)

        try:
            with self._get_connection() as conn:
                logger.debug("Sqlite3 | Switching journal_mode to WAL | PRAGMA journal_mode = WAL")
                conn.execute("PRAGMA journal_mode = WAL")
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS videos (
                        video_id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        channel TEXT NOT NULL,
                        duration_sec INTEGER NOT NULL DEFAULT 0,
                        source_url TEXT NOT NULL,
                        status TEXT NOT NULL,
                        file_path TEXT,
                        thumbnail_path TEXT,
                        subtitle_path TEXT,
                        file_size_bytes INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS playback_state (
                        video_id TEXT PRIMARY KEY REFERENCES videos(video_id) ON DELETE CASCADE,
                        last_position_sec INTEGER NOT NULL DEFAULT 0,
                        is_completed INTEGER NOT NULL DEFAULT 0,
                        updated_at TEXT NOT NULL
                    );

                    CREATE VIRTUAL TABLE IF NOT EXISTS transcript_fts USING fts5(
                        video_id UNINDEXED,
                        start_sec UNINDEXED,
                        cue_text
                    );
                    """
                )
                conn.commit()
            logger.info("Sqlite3 | Database created successfully | path=%s", self.db_path)

        except Exception:
            logger.exception("Failed to initialize the SQLite database | path=%s", self.db_path)
            raise

    def _row_to_video(self, row: sqlite3.Row) -> VideoRecord:
        """Convert a row from the ``videos`` table into a ``VideoRecord``.

        Args:
            row: SQLite row containing all video record columns.

        Returns:
            The corresponding typed video record.
        """
        return VideoRecord(
            video_id=row["video_id"],
            title=row["title"],
            channel=row["channel"],
            duration_sec=row["duration_sec"],
            source_url=row["source_url"],
            status=VideoStatus(row["status"]),
            file_path=row["file_path"],
            thumbnail_path=row["thumbnail_path"],
            subtitle_path=row["subtitle_path"],
            file_size_bytes=int(row["file_size_bytes"]),
            created_at=row["created_at"]
        )

    def upsert_video(self, video: VideoRecord) -> None:
        """Insert a video or update its mutable metadata if it already exists.

        Also creates an initial playback-state row when one does not exist.

        Args:
            video: Record to insert or update.

        Raises:
            sqlite3.OperationalError: If SQLite cannot execute the operation.
            RuntimeError: If another error occurs while saving the record.
        """
        try:
            with self._get_connection() as conn:
                logger.info("Database | Upserting a video in the database")
                conn.execute("""
                  INSERT INTO videos (video_id, title, channel, duration_sec, source_url, status, file_path, thumbnail_path, subtitle_path, file_size_bytes, created_at)
                  VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                  ON CONFLICT(video_id) DO UPDATE SET
                    title = excluded.title,
                    channel = excluded.channel,
                    duration_sec = excluded.duration_sec,
                    status = excluded.status;
                """, (video.video_id, video.title, video.channel, video.duration_sec, video.source_url, video.status, video.file_path, video.thumbnail_path, video.subtitle_path, video.file_size_bytes, video.created_at))

                conn.execute("""
                 INSERT OR IGNORE INTO playback_state (video_id, updated_at) VALUES (?, ?)
                """, (video.video_id, video.created_at))

                conn.commit()

        except sqlite3.OperationalError:
            logger.exception("Database | Failed to upsert video | video_id=%s", video.video_id)
            raise

        except Exception as e:
            logger.exception("Database | Failed to upsert video | video_id=%s", video.video_id)
            raise RuntimeError(f"An error occured while upserting the video in the database | ERROR={e}") from e

    def update_video(self, video_id:str, status: VideoStatus, file_path: str | None = None, thumbnail_path: str | None = None, subtitle_path: str | None = None, file_size_bytes: int = 0) -> None:
        """Update a video's status and file metadata.

        Optional paths retain their existing values when ``None`` is passed.
        The file size is written as supplied.

        Args:
            video_id: ID of the video to update.
            status: New processing or availability status.
            file_path: Optional path to the video file.
            thumbnail_path: Optional path to its thumbnail.
            subtitle_path: Optional path to its subtitles.
            file_size_bytes: File size value to store (defaults to zero).

        Raises:
            sqlite3.OperationalError: If SQLite cannot execute the operation.
            RuntimeError: If another error occurs while updating the record.
        """
        try:
            with self._get_connection() as conn:
                logger.info("Database | Updating a video in the database")
                conn.execute("""
                    UPDATE videos SET status = ?, file_path = COALESCE(?, file_path), thumbnail_path = COALESCE(?, thumbnail_path), subtitle_path = COALESCE(?,subtitle_path), file_size_bytes = COALESCE(?, file_size_bytes) WHERE video_id = ?
                """, (status, file_path, thumbnail_path, subtitle_path, file_size_bytes, video_id))

                conn.commit()

        except sqlite3.OperationalError:
            logger.exception("Database | Failed to update video | video_id=%s", video_id)
            raise

        except Exception as e:
            logger.exception("Database | Failed to update video | video_id=%s", video_id)
            raise RuntimeError(f"An error occured while updating the video in the database | ERROR={e}") from e

    def get_video(self, video_id: str) -> VideoRecord | None:
        """Fetch one video by ID.

        Args:
            video_id: ID of the video to retrieve.

        Returns:
            The matching record, or ``None`` if no video has that ID.

        Raises:
            sqlite3.OperationalError: If SQLite cannot execute the query.
            RuntimeError: If another error occurs while retrieving the record.
        """
        try:
            with self._get_connection() as conn:
                logger.info("Database | Fetching a video from the database")
                cursor = conn.execute("""
                    SELECT * FROM videos WHERE video_id = ?;
                """, (video_id,))
                conn.commit()
                row = cursor.fetchone()

            return self._row_to_video(row) if row is not None else None

        except sqlite3.OperationalError:
            logger.exception("Database | Failed to fetch video | video_id=%s", video_id)
            raise

        except Exception as e:
            logger.exception("Database | Failed to fetch video | video_id=%s", video_id)
            raise RuntimeError(f"An error occured while fetching the video in the database | ERROR={e}") from e

    def list_videos(self, status: VideoStatus | None = None) -> list[VideoRecord]:
        """Return videos ordered from newest to oldest creation time.

        Args:
            status: Optional status used to filter the results.

        Returns:
            Matching video records, or all records when no status is given.

        Raises:
            sqlite3.OperationalError: If SQLite cannot execute the query.
            RuntimeError: If another error occurs while retrieving records.
        """
        try:
            if status is not None:
                logger.info("Database | Fetching all videos | FILTER=%s", status)
                with self._get_connection() as conn:
                    cursor = conn.execute("""
                        SELECT * FROM videos WHERE status = ? ORDER BY created_at DESC
                    """, (status,))
                    conn.commit()
                    rows = cursor.fetchall()

                return [self._row_to_video(row) for row in rows]
            else:
                logger.info("Database | Fetching all videos | FILTER=%s", None)
                with self._get_connection() as conn:
                    cursor = conn.execute("""
                        SELECT * FROM videos ORDER BY created_at DESC
                    """)
                    conn.commit()
                    rows = cursor.fetchall()

                return [self._row_to_video(row) for row in rows]

        except sqlite3.OperationalError:
            logger.exception("Database | Failed to fetch videos | status=%s", status.value if status else "all")
            raise

        except Exception as e:
            logger.exception("Database | Failed to fetch videos | status=%s", status.value if status else "all")
            raise RuntimeError(
                f"An error occured while fetching the videos | FILTER={status if status is not None else None} | ERROR={e}"
            ) from e

    def update_playback(self, video_id: str, position_sec: int, is_completed: bool = False) -> None:
        """Save playback position, completion state, and update timestamp.

        Args:
            video_id: ID of the video whose playback state to update.
            position_sec: Current playback position in seconds.
            is_completed: Whether playback is marked complete.

        Raises:
            sqlite3.OperationalError: If SQLite cannot execute the update.
            RuntimeError: If another error occurs while saving playback state.
        """
        try:
            with self._get_connection() as conn:
                logger.info("Database | Updating a video")
                conn.execute("""
                    UPDATE playback_state SET last_position_sec = ?, is_completed = ?, updated_at = ? WHERE video_id = ?
                """, (position_sec, int(is_completed), datetime.now(timezone.utc).isoformat(), video_id))

                conn.commit()

        except sqlite3.OperationalError:
            logger.exception("Database | Failed to update playback state | video_id=%s", video_id)
            raise

        except Exception as e:
            logger.exception("Database | Failed to update playback state | video_id=%s", video_id)
            raise RuntimeError(f"An error occured while updating a playback state | ERROR={e}") from e

    def index_transcript(self, video_id: str, cues: list[tuple[int, str]]) -> None:
        """Replace a video's indexed transcript cues.

        Args:
            video_id: ID associated with the transcript.
            cues: Sequence of ``(start_seconds, cue_text)`` pairs to index.

        Raises:
            sqlite3.OperationalError: If SQLite cannot execute the operation.
            RuntimeError: If another error occurs while indexing the cues.
        """
        try:
            with self._get_connection() as conn:
                logger.info("Database | Searching the database for the video")
                conn.execute("""
                    DELETE FROM transcript_fts WHERE video_id = ?
                """, (video_id,))
                logger.debug("Database | Deleted old transcript to replace by fresh one")
                rows = [(video_id, start_sec, cue_text) for start_sec, cue_text in cues]
                conn.executemany("INSERT INTO transcript_fts (video_id, start_sec, cue_text) VALUES (?, ?, ?)", rows)

                conn.commit()
        
        except sqlite3.OperationalError:
            logger.exception("Database | Failed to index transcript | video_id=%s", video_id)
            raise

        except Exception as e:
            logger.exception("Failed to index transcript | video_id=%s", video_id)
            raise RuntimeError(f"Database | An error occured while indexing a transcript | ERROR={e}") from e

    def search_transcripts(self, query: str) -> list[TranscriptMatch]:
        """Search transcript text using SQLite FTS5 query syntax.

        Args:
            query: Full-text search expression. Blank input returns no matches.

        Returns:
            Up to 50 matching transcript cues with their video titles.

        Raises:
            sqlite3.OperationalError: If SQLite cannot execute the search.
            RuntimeError: If another error occurs while building the results.
        """
        if not query.strip():
            logger.info("Database | Pass a valid query to search for video")
            return []

        try:
            with self._get_connection() as conn:
                logger.info("Searching the transcript index")
                cursor = conn.execute("""
                    SELECT t.video_id, v.title, t.start_sec, t.cue_text
                    FROM transcript_fts t
                    JOIN videos v ON t.video_id = v.video_id
                    WHERE transcript_fts MATCH ?
                    LIMIT 50;
                """, (query,))
                rows = cursor.fetchall()
                result = []
                for row in rows:
                    result.append(TranscriptMatch(video_id=row["video_id"], video_title=row["title"], start_sec=int(row["start_sec"]), cue_text=row["cue_text"]))

                return result
        
        except sqlite3.OperationalError:
            logger.exception("Database | Transcript search failed")
            raise

        except Exception as e:
            logger.exception("Database | Transcript search failed")
            raise RuntimeError(f"Database | An error occured while searching for the query | ERROR={e}") from e

    def delete_video(self, video_id: str) -> bool:
        """Delete a video and its indexed transcript cues.

        Playback state is removed through the table's cascading foreign key.

        Args:
            video_id: ID of the video to delete.

        Returns:
            ``True`` if a video row was deleted, otherwise ``False``.

        Raises:
            sqlite3.OperationalError: If SQLite cannot execute the deletion.
            RuntimeError: If another error occurs while deleting the video.
        """
        try:
            with self._get_connection() as conn:
                logger.info("Database | Deleting the video from the database | VIDEO_ID: %s", video_id)
                conn.execute("DELETE FROM transcript_fts WHERE video_id = ?", (video_id,))
                cursor = conn.execute("DELETE FROM videos WHERE video_id = ?", (video_id,))

                deleted = cursor.rowcount > 0
                conn.commit()
                return deleted

        except sqlite3.OperationalError:
            logger.exception("Database | Failed to delete the video | VIDEO_ID: %s", video_id)
            raise

        except Exception as e:
            logger.exception("Database | Could not delete video | ERROR: %s", e)
            raise RuntimeError(f"Database | An error ocured while deleting the video | ERROR={e}") from e