"""Use trusted Windows roots during dependency bootstrap, before certifi is installed."""
import os
from pathlib import Path
import ssl


def dependency_environment(venv, local):
    env=dict(os.environ)
    if os.name!='nt':return env
    # Keep pip's bundled public roots, when available, and the OS's trusted
    # server-auth roots (including a locally installed enterprise/AV root).
    vendor=Path(venv)/'Lib/site-packages/pip/_vendor/certifi/cacert.pem'
    pem=vendor.read_text(encoding='ascii') if vendor.is_file() else ''
    roots=0
    for der,encoding,trust in ssl.enum_certificates('ROOT'):
        if encoding=='x509_asn' and (trust is True or '1.3.6.1.5.5.7.3.1' in trust):
            pem+='\n'+ssl.DER_cert_to_PEM_cert(der);roots+=1
    if not roots:raise RuntimeError('Windows supplied no trusted server certificates. Repair Windows certificate trust before installing; TLS verification stays enabled.')
    bundle=Path(local)/'cache/bootstrap-ca.pem';bundle.parent.mkdir(parents=True,exist_ok=True)
    bundle.write_text(pem,encoding='ascii')
    for key in ('PIP_CERT','REQUESTS_CA_BUNDLE','SSL_CERT_FILE','NODE_EXTRA_CA_CERTS','GIT_SSL_CAINFO'):
        env[key]=str(bundle)
    env.pop('PIP_TRUSTED_HOST',None)
    env['NODE_TLS_REJECT_UNAUTHORIZED']='1'
    env['GIT_SSL_NO_VERIFY']='false'
    return env
