from localplayer.core.subtitles import parse_vtt_file

SAMPLE_VTT = """WEBVTT
Kind: captions
Language: en

00:00:01.000 --> 00:00:03.500 align:start position:0%
Welcome<00:00:01.500><c> to</c><00:00:02.000><c> the</c><00:00:02.500><c> show!</c>
"""

def test_parse_vtt_file_returns_list_of_tuple_of_start_sec_and_clean_text(tmp_path):
    temp_file = tmp_path / "vtt_file.vtt"
    with open(temp_file, "w") as f:
        f.write(SAMPLE_VTT)

    result = parse_vtt_file(temp_file)

    assert result == [(1, "Welcome to the show!")]