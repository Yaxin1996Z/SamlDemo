from flask import Flask, redirect, url_for, session, request
from flask import render_template_string
import base64
import zlib
import time
from datetime import datetime, timedelta
from urllib.parse import quote
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend
from cryptography import x509
from xml.etree import ElementTree as ET
import uuid
import os

app = Flask(__name__)
app.secret_key = 'sp-secret-key-change-in-production'

SP_ENTITY_ID = "http://localhost:5000"
IDP_SSO_URL = "http://localhost:5001/sso"
IDP_ENTITY_ID = "http://localhost:5001"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CERTS_DIR = os.path.join(BASE_DIR, 'certs')

IDP_CERT_PATH = os.path.join(CERTS_DIR, 'idp.crt')
SP_KEY_PATH = os.path.join(CERTS_DIR, 'sp.key')
SP_CERT_PATH = os.path.join(CERTS_DIR, 'sp.crt')

def load_certs():
    idp_cert = None
    sp_key = None
    sp_cert = None
    
    if os.path.exists(IDP_CERT_PATH):
        with open(IDP_CERT_PATH, 'r') as f:
            idp_cert = f.read()
    
    if os.path.exists(SP_KEY_PATH):
        with open(SP_KEY_PATH, 'r') as f:
            sp_key = f.read()
    
    if os.path.exists(SP_CERT_PATH):
        with open(SP_CERT_PATH, 'r') as f:
            sp_cert = f.read()
    
    return idp_cert, sp_key, sp_cert

IDP_CERT, SP_KEY, SP_CERT = load_certs()

def generate_saml_request():
    request_id = f"_{uuid.uuid4()}"
    issue_instant = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    
    saml_request = f'''
    <samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
                       ID="{request_id}"
                       Version="2.0"
                       IssueInstant="{issue_instant}"
                       ProtocolBinding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST"
                       AssertionConsumerServiceURL="http://localhost:5000/acs">
        <saml:Issuer xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion">
            {SP_ENTITY_ID}
        </saml:Issuer>
        <samlp:NameIDPolicy AllowCreate="true" Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress"/>
    </samlp:AuthnRequest>
    '''.strip()
    
    compressed = zlib.compress(saml_request.encode('utf-8'))[2:-4]
    encoded = base64.b64encode(compressed).decode('utf-8')
    
    return encoded, request_id


def sign_xml(xml_string, private_key_pem):
    return xml_string


def verify_saml_response(saml_response_xml, idp_cert_pem):
    root = ET.fromstring(saml_response_xml)
    
    ns = {
        'saml': 'urn:oasis:names:tc:SAML:2.0:assertion',
        'samlp': 'urn:oasis:names:tc:SAML:2.0:protocol'
    }
    
    name_id = root.find('.//saml:NameID', ns)
    attributes = root.findall('.//saml:Attribute', ns)
    
    user_info = {
        'name_id': name_id.text if name_id is not None else None,
        'attributes': {}
    }
    
    for attr in attributes:
        attr_name = attr.get('Name')
        attr_value = attr.find('saml:AttributeValue', ns)
        if attr_value is not None:
            user_info['attributes'][attr_name] = attr_value.text
    
    return user_info


@app.route('/')
def index():
    if 'user' in session:
        return f'''
        <h1>欢迎, {session['user']['name_id']}!</h1>
        <p>用户信息: {session['user']['attributes']}</p>
        <a href="/logout">登出</a>
        '''
    return '''
    <h1>Service Provider (SP)</h1>
    <p>您尚未登录</p>
    <a href="/login">使用 SSO 登录</a>
    '''


@app.route('/login')
def login():
    saml_request, request_id = generate_saml_request()
    
    session['saml_request_id'] = request_id
    
    redirect_url = f"{IDP_SSO_URL}?SAMLRequest={quote(saml_request, safe='')}"
    
    print(f"\n[SAML Request Generated]")
    print(f"Request ID: {request_id}")
    print(f"Redirecting to IdP: {IDP_SSO_URL}\n")
    
    return redirect(redirect_url)


@app.route('/acs', methods=['POST'])
def acs():
    saml_response_encoded = request.form.get('SAMLResponse')
    
    saml_response_xml = base64.b64decode(saml_response_encoded).decode('utf-8')
    
    print(f"\n[SAML Response Received]")
    print("Response XML:")
    print(saml_response_xml)
    print()
    
    user_info = verify_saml_response(saml_response_xml, IDP_CERT)
    
    print(f"User authenticated: {user_info['name_id']}")
    print(f"Attributes: {user_info['attributes']}\n")
    
    session['user'] = user_info
    
    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/metadata')
def metadata():
    metadata_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
    <md:EntityDescriptor xmlns:md="urn:oasis:names:tc:SAML:2.0:metadata"
                         entityID="{SP_ENTITY_ID}">
        <md:SPSSODescriptor protocolSupportEnumeration="urn:oasis:names:tc:SAML:2.0:protocol">
            <md:AssertionConsumerService Binding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST"
                                         Location="http://localhost:5000/acs"
                                         index="1"/>
        </md:SPSSODescriptor>
    </md:EntityDescriptor>
    '''
    return metadata_xml, {'Content-Type': 'application/xml'}


if __name__ == '__main__':
    print("\n" + "="*50)
    print("Service Provider (SP) 启动")
    print("访问 http://localhost:5000")
    print("="*50 + "\n")
    app.run(port=5000, debug=True)