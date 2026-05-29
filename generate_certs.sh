#!/bin/bash

echo "========================================"
echo "生成 SAML 测试证书"
echo "========================================"
echo ""

cd "$(dirname "$0")"

if [ ! -d "certs" ]; then
    mkdir certs
fi

echo "生成 SP 证书..."
openssl req -x509 -newkey rsa:2048 -keyout certs/sp.key -out certs/sp.crt -days 365 -nodes -subj "/CN=sp"

echo ""
echo "生成 IdP 证书..."
openssl req -x509 -newkey rsa:2048 -keyout certs/idp.key -out certs/idp.crt -days 365 -nodes -subj "/CN=idp"

echo ""
echo "========================================"
echo "证书生成完成!"
echo "证书位置: $(pwd)/certs"
echo "========================================"