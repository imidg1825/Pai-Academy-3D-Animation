import unittest
from tools.verify_video import validate


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.data = {"streams": [{"codec_type": "video", "nb_frames": "840", "duration": "70"}, {"codec_type": "audio", "duration": "70"}], "format": {"duration": "70"}}

    def test_valid(self):
        self.assertEqual(validate(self.data, 70, 840), [])

    def test_duration_mismatch(self):
        self.assertTrue(validate(self.data, 40, 840))

    def test_frames_mismatch(self):
        self.assertTrue(validate(self.data, 70, 839))

    def test_missing_audio(self):
        self.data["streams"].pop()
        self.assertIn("Missing audio stream", validate(self.data, 70, 840))

    def test_stream_mismatch(self):
        self.data["streams"][1]["duration"] = "68"
        self.assertIn("Video and audio durations differ", validate(self.data, 70, 840))


if __name__ == "__main__":
    unittest.main()
