# Test Case Overview

This document describes the testing scope and the functions currently covered by tests.

## Testing Policy

Until version v0.8.0, test coverage will focus only on critical functions whose failure could cause serious application breakages.

Comprehensive test coverage is planned for the v0.8.0 to v0.9.0 development cycle. By version v0.9.0, the test suite should cover the application as a whole.

### Curent test cases for the v0.1.0 are:

1) localplayer/core/subtitles.py
    - **<span style="color: plum;">parse_vtt_file()</span> | <span style="color: green;">Status: (PASSED)</span>**

2) localplayer/core/database.py:
    - **<span style="color: plum;">upsert_video()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">update_video()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">get_video()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">list_videos()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">update_plackback()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">index_transcript()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">search_transcripts()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">delete_video()</span> | <span style="color: green;">Status: (PASSED)</span>**

3) localplayer/core/resolver.py:
    - **<span style="color: plum;">resolve_video()</span> | <span style="color: green;">Status: (PASSED)</span>**

4) localplayer/cli/app.py:
    - **<span style="color: plum;">add_video()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">list_videos()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">search_videos()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">info()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">play_video()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">delete_video()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">render_troubleshooting()</span> | <span style="color: green;">Status: (PASSED)</span>**
    - **<span style="color: plum;">update_application()</span> | <span style="color: green;">Status: (PASSED)</span>**