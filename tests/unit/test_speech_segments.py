import unittest

from apps.backend.speech_segments import SEGMENT_CHARS, speech_segments


class SpeechSegmentsTests(unittest.TestCase):
    def test_lossless_parts_including_last_whitespace_and_unicode(self):
        for text in ["", "Hola.", ("Párrafo uno.\n\n- Dos 😊.\n" * 300)[:8006], "á" * 8006]:
            with self.subTest(length=len(text)):
                parts = speech_segments(text)
                self.assertEqual("".join(parts), text)
                self.assertTrue(all(len(part) <= SEGMENT_CHARS for part in parts))
                self.assertLessEqual(len(parts), 32)
