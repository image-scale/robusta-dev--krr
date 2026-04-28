"""SSL utilities for certificate handling."""

import base64
import os
import ssl
import tempfile


def add_custom_certificate(certificate: str) -> bool:
    """Add a custom certificate to the certificate store.

    Args:
        certificate: Base64 encoded certificate string

    Returns:
        True if certificate was added, False otherwise
    """
    if not certificate:
        return False

    try:
        # Decode the base64 certificate
        cert_data = base64.b64decode(certificate)

        # Write the certificate to a temporary file
        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=".crt", delete=False
        ) as cert_file:
            cert_file.write(cert_data)
            cert_path = cert_file.name

        # Set the SSL_CERT_FILE environment variable if not already set
        if "SSL_CERT_FILE" not in os.environ:
            # Get the default certificate bundle path
            default_certs = ssl.get_default_verify_paths().cafile
            if default_certs:
                os.environ["SSL_CERT_FILE"] = default_certs

        # Also set REQUESTS_CA_BUNDLE for the requests library
        if "REQUESTS_CA_BUNDLE" not in os.environ:
            os.environ["REQUESTS_CA_BUNDLE"] = cert_path

        return True
    except Exception:
        return False
