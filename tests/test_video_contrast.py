"""Chromium regressions for contrast over a changing video stream."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"

FIXTURE = """
<style>
  section { position: relative; width: 300px; height: 172px; overflow: hidden }
  video { position: absolute; inset: 0; width: 100%; height: 100% }
  h1 { position: relative; margin: 0; padding: 20px; font: 700 24px/1.2 sans-serif; color: white }
  button { position: relative; background: #333; border: 0; color: white; padding: 14px; font: 16px sans-serif }
  #ready { width: 1px; height: 1px }
</style>
<section>
  <video muted playsinline></video>
  <h1>private-video-heading</h1>
  <button>private-video-action</button>
</section>
<div id="ready" hidden></div>
<script>
  const backdrop = document.createElement('canvas')
  backdrop.width = 300
  backdrop.height = 172
  const ctx = backdrop.getContext('2d')
  let step = 0
  setInterval(() => {
    const light = __LIGHT__ ? 180 + (step % 55) : 12 + (step % 24)
    ctx.fillStyle = 'rgb(' + light + ',' + light + ',' + light + ')'
    ctx.fillRect(0, 0, 300, 172)
    step += 7
  }, 25)
  const video = document.querySelector('video')
  video.srcObject = backdrop.captureStream(40)
  video.play().then(() => video.requestVideoFrameCallback(() => {
    if (__PAUSE__) video.pause()
    document.querySelector('#ready').hidden = false
  }))
</script>
"""


class VideoContrastTests(unittest.TestCase):
    def measure(self, *args, light=True, pause=False):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text(
                "<!doctype html>" + FIXTURE.replace("__LIGHT__", json.dumps(light))
                .replace("__PAUSE__", json.dumps(pause)),
                encoding="utf-8",
            )
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser, fixture, "--sizes", "400x320", "--wait-for", "#ready", *args],
                cwd=ROOT, capture_output=True, text=True, timeout=45,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("private-video-", result.stdout)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("data:image/png", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]["videoOverlayContrast"]

    def test_samples_low_contrast_on_continuously_changing_video(self):
        finding, = self.measure()
        self.assertEqual(finding["status"], "low-contrast")
        self.assertEqual(finding["threshold"], 3)
        samples = finding["samples"]
        self.assertEqual(len(samples), 3)
        self.assertEqual(len({sample["time"] for sample in samples}), 3)
        self.assertGreater(len({sample["ratio"] for sample in samples}), 1)
        self.assertTrue(all(sample["ratio"] < 3 for sample in samples))

    def test_dark_video_and_opaque_control_backing_preserve_contrast(self):
        self.assertEqual(self.measure(light=False), [])
        self.assertEqual(self.measure("--selector", "button"), [])

    def test_paused_video_reports_unverified_without_seeking_or_playing(self):
        observation, = self.measure("--selector", "h1", pause=True)
        self.assertEqual(observation["status"], "unverified")
        self.assertEqual(observation["reason"], "video-not-playing")
        self.assertEqual(self.measure("--selector", "#ready"), [])


if __name__ == "__main__":
    unittest.main()
