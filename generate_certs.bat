@echo off
echo ========================================
echo 生成 SAML 测试证书
echo ========================================
echo.

cd /d "%~dp0"

if not exist "certs" mkdir certs

echo 生成 SP 证书...
openssl req -x509 -newkey rsa:2048 -keyout certs\sp.key -out certs\sp.crt -days 365 -nodes -subj "/CN=sp" -config "%OPENSSL_CONF%"
if %errorlevel% neq 0 (
    echo 错误: openssl 未安装或未配置
    echo 请确保 OpenSSL 已安装并添加到系统 PATH
    pause
    exit /b 1
)

echo.
echo 生成 IdP 证书...
openssl req -x509 -newkey rsa:2048 -keyout certs\idp.key -out certs\idp.crt -days 365 -nodes -subj "/CN=idp" -config "%OPENSSL_CONF%"

echo.
echo ========================================
echo 证书生成完成!
echo 证书位置: %cd%\certs
echo ========================================
pause