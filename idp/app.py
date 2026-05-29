from flask import Flask, request, redirect, render_template_string
import base64
import zlib
from datetime import datetime, timedelta
from urllib.parse import unquote
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend
import uuid
from xml.etree import ElementTree as ET
import os

app = Flask(__name__)
app.secret_key = 'idp-secret-key-change-in-production'

IDP_ENTITY_ID = "http://localhost:5001"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CERTS_DIR = os.path.join(BASE_DIR, 'certs')

IDP_KEY_PATH = os.path.join(CERTS_DIR, 'idp.key')
IDP_CERT_PATH = os.path.join(CERTS_DIR, 'idp.crt')

USERS = {
    'user@example.com': {'password': 'password123', 'name': '张三', 'department': '技术部'},
    'admin@example.com': {'password': 'admin123', 'name': '李四', 'department': '管理部'},
}

pending_requests = {}

def load_certs():
    idp_key = None
    idp_cert = None
    
    if os.path.exists(IDP_KEY_PATH):
        with open(IDP_KEY_PATH, 'r') as f:
            idp_key = f.read()
    
    if os.path.exists(IDP_CERT_PATH):
        with open(IDP_CERT_PATH, 'r') as f:
            idp_cert = f.read()
    
    return idp_key, idp_cert

IDP_KEY, IDP_CERT = load_certs()

def parse_saml_request(saml_request_encoded):
    saml_request_encoded = unquote(saml_request_encoded)
    
    padding_needed = 4 - len(saml_request_encoded) % 4
    if padding_needed != 4:
        saml_request_encoded += '=' * padding_needed
    
    compressed = base64.b64decode(saml_request_encoded)
    saml_request = zlib.decompress(compressed, -15).decode('utf-8')
    
    root = ET.fromstring(saml_request)
    
    request_id = root.get('ID')
    issuer = root.find('{urn:oasis:names:tc:SAML:2.0:assertion}Issuer')
    issuer_value = issuer.text if issuer is not None else None
    
    acs_url = root.get('AssertionConsumerServiceURL')
    
    return {
        'id': request_id,
        'issuer': issuer_value,
        'acs_url': acs_url
    }


def generate_saml_response(request_id, acs_url, sp_entity_id, user_info):
    response_id = f"_{uuid.uuid4()}"
    issue_instant = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    
    not_before = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    not_on_or_after = (datetime.utcnow() + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    assertion_id = f"_{uuid.uuid4()}"
    
    assertion = f'''
    <saml:Assertion xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion"
                    ID="{assertion_id}"
                    IssueInstant="{issue_instant}"
                    Version="2.0">
        <saml:Issuer>{IDP_ENTITY_ID}</saml:Issuer>
        <saml:Subject>
            <saml:NameID Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress">
                {user_info['email']}
            </saml:NameID>
            <saml:SubjectConfirmation Method="urn:oasis:names:tc:SAML:2.0:cm:bearer">
                <saml:SubjectConfirmationData NotOnOrAfter="{not_on_or_after}"
                                               Recipient="{acs_url}"/>
            </saml:SubjectConfirmation>
        </saml:Subject>
        <saml:Conditions NotBefore="{not_before}" NotOnOrAfter="{not_on_or_after}">
            <saml:AudienceRestriction>
                <saml:Audience>{sp_entity_id}</saml:Audience>
            </saml:AudienceRestriction>
        </saml:Conditions>
        <saml:AttributeStatement>
            <saml:Attribute Name="email" NameFormat="urn:oasis:names:tc:SAML:2.0:attrname-format:basic">
                <saml:AttributeValue>{user_info['email']}</saml:AttributeValue>
            </saml:Attribute>
            <saml:Attribute Name="name" NameFormat="urn:oasis:names:tc:SAML:2.0:attrname-format:basic">
                <saml:AttributeValue>{user_info['name']}</saml:AttributeValue>
            </saml:Attribute>
            <saml:Attribute Name="department" NameFormat="urn:oasis:names:tc:SAML:2.0:attrname-format:basic">
                <saml:AttributeValue>{user_info['department']}</saml:AttributeValue>
            </saml:Attribute>
        </saml:AttributeStatement>
    </saml:Assertion>
    '''.strip()
    
    response = f'''
    <samlp:Response xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
                    ID="{response_id}"
                    InResponseTo="{request_id}"
                    Version="2.0"
                    IssueInstant="{issue_instant}"
                    Destination="{acs_url}">
        <saml:Issuer xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion">
            {IDP_ENTITY_ID}
        </saml:Issuer>
        <samlp:Status>
            <samlp:StatusCode Value="urn:oasis:names:tc:SAML:2.0:status:Success"/>
        </samlp:Status>
        {assertion}
    </samlp:Response>
    '''.strip()
    
    return response


def sign_assertion(assertion_xml, private_key_pem):
    return assertion_xml


@app.route('/sso')
def sso():
    saml_request = request.args.get('SAMLRequest')
    
    if not saml_request:
        return "Missing SAMLRequest", 400
    
    parsed = parse_saml_request(saml_request)
    
    print(f"\n[SAML Request Parsed]")
    print(f"Request ID: {parsed['id']}")
    print(f"Issuer (SP): {parsed['issuer']}")
    print(f"ACS URL: {parsed['acs_url']}\n")
    
    pending_requests[parsed['id']] = parsed
    
    return render_template_string('''
    <h1>Identity Provider (IdP) 登录</h1>
    <p>来自 SP: {{ sp }}</p>
    <form method="post" action="/login">
        <input type="hidden" name="request_id" value="{{ request_id }}">
        <input type="hidden" name="acs_url" value="{{ acs_url }}">
        <input type="hidden" name="sp_entity_id" value="{{ sp }}">
        
        <div>
            <label>用户名: </label>
            <input type="text" name="username" value="user@example.com">
        </div>
        <div>
            <label>密码: </label>
            <input type="password" name="password" value="password123">
        </div>
        <button type="submit">登录</button>
    </form>
    <hr>
    <p><strong>测试账号:</strong></p>
    <ul>
        <li>user@example.com / password123 (张三 - 技术部)</li>
        <li>admin@example.com / admin123 (李四 - 管理部)</li>
    </ul>
    ''', request_id=parsed['id'], acs_url=parsed['acs_url'], sp=parsed['issuer'])


@app.route('/login', methods=['POST'])
def login():
    request_id = request.form.get('request_id')
    acs_url = request.form.get('acs_url')
    sp_entity_id = request.form.get('sp_entity_id')
    username = request.form.get('username')
    password = request.form.get('password')
    
    if username not in USERS or USERS[username]['password'] != password:
        return "Invalid credentials", 401
    
    user = USERS[username]
    user_info = {
        'email': username,
        'name': user['name'],
        'department': user['department']
    }
    
    print(f"\n[User Authenticated]")
    print(f"Email: {user_info['email']}")
    print(f"Name: {user_info['name']}")
    print(f"Department: {user_info['department']}\n")
    
    saml_response = generate_saml_response(
        request_id=request_id,
        acs_url=acs_url,
        sp_entity_id=sp_entity_id,
        user_info=user_info
    )
    
    print(f"[SAML Response Generated]")
    print(saml_response)
    print()
    
    saml_response_encoded = base64.b64encode(saml_response.encode('utf-8')).decode('utf-8')
    
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head><title>SAML SSO</title></head>
    <body onload="document.forms[0].submit()">
        <p>正在返回 Service Provider...</p>
        <form method="post" action="{{ acs_url }}">
            <input type="hidden" name="SAMLResponse" value="{{ saml_response }}">
            <noscript>
                <button type="submit">继续</button>
            </noscript>
        </form>
    </body>
    </html>
    ''', acs_url=acs_url, saml_response=saml_response_encoded)


@app.route('/metadata')
def metadata():
    cert_content = ""
    if IDP_CERT:
        cert_content = IDP_CERT.strip().replace("-----BEGIN CERTIFICATE-----", "").replace("-----END CERTIFICATE-----", "").strip()
    
    metadata_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
    <md:EntityDescriptor xmlns:md="urn:oasis:names:tc:SAML:2.0:metadata"
                         entityID="{IDP_ENTITY_ID}">
        <md:IDPSSODescriptor protocolSupportEnumeration="urn:oasis:names:tc:SAML:2.0:protocol">
            <md:SingleSignOnService Binding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect"
                                     Location="http://localhost:5001/sso"/>
            <md:KeyDescriptor use="signing">
                <ds:KeyInfo xmlns:ds="http://www.w3.org/2000/09/xmldsig#">
                    <ds:X509Data>
                        <ds:X509Certificate>{cert_content}</ds:X509Certificate>
                    </ds:X509Data>
                </ds:KeyInfo>
            </md:KeyDescriptor>
        </md:IDPSSODescriptor>
    </md:EntityDescriptor>
    '''
    return metadata_xml, {'Content-Type': 'application/xml'}


if __name__ == '__main__':
    print("\n" + "="*50)
    print("Identity Provider (IdP) 启动")
    print("访问 http://localhost:5001")
    print("="*50 + "\n")
    app.run(port=5001, debug=True)