import http.server
import threading
import unittest

from xari import doctor

SAMPLE = """<?xml version="1.0" encoding="utf-8"?>
<root status_code="200">
  <hostname>testhost</hostname>
  <appversion>7.1.431.-1</appversion>
  <state>SUNSHINE_SERVER_FREE</state>
  <ServerCodecModeSupport>66305</ServerCodecModeSupport>
</root>"""


class ParseTests(unittest.TestCase):
    def test_parse_serverinfo(self):
        info = doctor.parse_serverinfo(SAMPLE)
        self.assertEqual(info.hostname, "testhost")
        self.assertEqual(info.state, "free")
        # 66305 = 0x10301 -> H.264, HEVC, HEVC 10-bit, AV1
        self.assertEqual(info.codecs, ["H.264", "HEVC", "HEVC 10-bit", "AV1"])

    def test_closed_port(self):
        self.assertFalse(doctor.port_open("127.0.0.1", 1, timeout=0.2))


class FakeSunshine(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = SAMPLE.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/xml")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class ProbeTests(unittest.TestCase):
    def test_probe_fake_host(self):
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeSunshine)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        old = doctor.SUNSHINE_HTTP
        doctor.SUNSHINE_HTTP = srv.server_address[1]
        try:
            r = doctor.check_host({"name": "t", "address": "127.0.0.1", "streamer": "sunshine"})
        finally:
            doctor.SUNSHINE_HTTP = old
            srv.shutdown()
        self.assertTrue(r.ok)
        self.assertIn("testhost", r.detail)


if __name__ == "__main__":
    unittest.main()
