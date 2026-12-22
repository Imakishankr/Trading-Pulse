"""Generate a local server certificate once using cryptography."""
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from datetime import datetime, timezone, timedelta
from wifi import ROOT, Path, IPv4Address, json, os

ip=IPv4Address(json.loads((ROOT/'mobile.local.json').read_text(encoding='utf-8-sig'))['host'])
folder=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'PulseTLS'
folder.mkdir(mode=0o700,exist_ok=True)
keyfile=folder/'portal.key'
certfile=folder/'portal.crt'
if not keyfile.exists() and not certfile.exists():
    key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
    name=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'Pulse LAN')])
    now=datetime.now(timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5))
          .not_valid_after(now+timedelta(days=180))
          .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
          .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip)]),critical=False)
          .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
          .sign(key,hashes.SHA256()))
    with open(os.open(keyfile,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as out:
        out.write(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    certfile.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
print(certfile,x509.load_pem_x509_certificate(certfile.read_bytes()).fingerprint(hashes.SHA256()).hex())
