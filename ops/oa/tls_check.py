"""Optional loopback TLS qualification using the existing Windows SDK environment."""

import hashlib
import ssl
from datetime import UTC, datetime, timedelta
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from ipaddress import ip_address
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from sandiyudha.operational.enterprise_transport import exchange
from sandiyudha.personal.extract import Rejected


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.send_response(302 if self.path == "/redirect" else 200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b'{"result":"fixture"}')))
        self.end_headers()
        self.wfile.write(b'{"result":"fixture"}')

    do_POST = do_GET


def run():
    if not __debug__:
        raise RuntimeError("assertions required")
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "synthetic")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(minutes=5))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ip_address("127.0.0.1"))]), False
        )
        .sign(key, hashes.SHA256())
    )
    pin = hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    pem = cert.public_bytes(serialization.Encoding.PEM)
    with TemporaryDirectory() as tmp:
        bundle = Path(tmp) / "fixture.pem"
        bundle.write_bytes(
            pem
            + key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        context.load_cert_chain(bundle)
    with HTTPServer(("127.0.0.1", 0), Fixture) as server:
        server.socket = context.wrap_socket(server.socket, server_side=True)
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            trusted = ssl.create_default_context(cadata=pem.decode())

            def call(path, trust, expected, wire=None):
                conn = HTTPSConnection("127.0.0.1", server.server_port, context=trust, timeout=3)
                return exchange(conn, path, "synthetic", expected, lambda: None, wire)

            for wire in (None, b"{}"):
                assert call("/fixture", trusted, pin, wire) == {"result": "fixture"}
            for args in (
                ("/fixture", ssl.create_default_context(), pin),
                ("/fixture", trusted, "bad"),
                ("/redirect", trusted, pin),
            ):
                try:
                    call(*args)
                except (ssl.SSLCertVerificationError, Rejected):
                    continue
                raise AssertionError("TLS denial")
            print("TLS loopback GET POST unknown-CA pin redirect PASS")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    run()
