import pytest

pytest.importorskip("faster_whisper")
pytest.importorskip("kokoro")


@pytest.mark.integration
def test_tts_then_stt_roundtrip_and_silence(tmp_path):
    import wave
    from app.voice.speech_to_text import transcribe
    from app.voice.text_to_speech import synthesize
    wav = synthesize("How many annual leave days do I get?")
    assert wav[:4] == b"RIFF"
    text = transcribe(wav).lower()
    assert "annual leave" in text
    sil = tmp_path / "s.wav"
    with wave.open(str(sil), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(b"\x00\x00" * 32000)
    assert transcribe(sil.read_bytes()) == ""
    assert transcribe(b"") == ""
