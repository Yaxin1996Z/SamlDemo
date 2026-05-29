# SAML SSO 登录演示项目

这是一个用于学习和理解 SAML (Security Assertion Markup Language) 单点登录协议的演示项目。通过实际运行代码，帮助开发者深入理解 SAML 的工作原理。

## 目录

- [项目简介](#项目简介)
- [快速开始](#快速开始)
- [SAML 协议详解](#saml-协议详解)
- [项目结构](#项目结构)
- [核心代码解析](#核心代码解析)
- [运行流程](#运行流程)
- [常见问题](#常见问题)

---

## 项目简介

### 什么是 SAML？



### 核心角色SAML (Security Assertion Markup Language) 是一种基于 XML 的开放标准，用于在身份提供者 (IdP) 和服务提供者 (SP) 之间交换身份验证和授权数据。

```
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│      用户       │         │  Service        │         │  Identity       │
│    (User)       │◄───────►│  Provider (SP)  │◄───────►│  Provider (IdP) │
└─────────────────┘         └─────────────────┘         └─────────────────┘
                                  │                            │
                                  │     提供:                   │     提供:
                                  │     - 应用服务              │     - 身份验证
                                  │     - 资源访问              │     - 用户信息
                                  │     - 业务功能              │     - 权限管理
```

### SAML 的优势

1. **单点登录 (SSO)**: 用户只需登录一次，即可访问多个应用
2. **集中身份管理**: 用户信息统一在 IdP 管理
3. **安全性**: 基于 XML 签名和加密，安全性高
4. **标准化**: OASIS 标准协议，广泛支持

---

## 快速开始

### 环境要求

- Python 3.8+
- OpenSSL (用于生成测试证书)

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/Yaxin1996Z/SamlDemo.git
cd SamlDemo
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **生成测试证书**

Windows:
```bash
generate_certs.bat
```

Linux/Mac:
```bash
chmod +x generate_certs.sh
./generate_certs.sh
```

或手动生成:
```bash
# SP 证书
openssl req -x509 -newkey rsa:2048 -keyout certs/sp.key -out certs/sp.crt -days 365 -nodes -subj "/CN=sp"

# IdP 证书
openssl req -x509 -newkey rsa:2048 -keyout certs/idp.key -out certs/idp.crt -days 365 -nodes -subj "/CN=idp"
```

4. **启动服务**

打开两个终端窗口:

终端 1 - 启动 IdP:
```bash
cd idp
python app.py
```

终端 2 - 启动 SP:
```bash
cd sp
python app.py
```

5. **测试登录**

访问 http://localhost:5000，点击"使用 SSO 登录"

测试账号:
- user@example.com / password123 (张三 - 技术部)
- admin@example.com / admin123 (李四 - 管理部)

---

## SAML 协议详解

### 1. SAML 消息类型

#### AuthnRequest (认证请求)

SP 发送给 IdP，请求验证用户身份。

```xml
<samlp:AuthnRequest 
    xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
    ID="_12345678-1234-1234-1234-123456789012"    <!-- 唯一请求ID -->
    Version="2.0"
    IssueInstant="2024-01-01T12:00:00Z"            <!-- 请求时间 -->
    ProtocolBinding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST"
    AssertionConsumerServiceURL="http://localhost:5000/acs">
    
    <!-- 谁发起的请求 (SP 的标识) -->
    <saml:Issuer xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion">
        http://localhost:5000
    </saml:Issuer>
    
    <!-- 要求的 NameID 格式 -->
    <samlp:NameIDPolicy 
        AllowCreate="true" 
        Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress"/>
</samlp:AuthnRequest>
```

**关键字段说明**:

| 字段 | 说明 |
|------|------|
| ID | 请求的唯一标识，用于关联响应 |
| IssueInstant | 请求时间，防止重放攻击 |
| Issuer | SP 的实体ID，告诉 IdP 谁在请求 |
| AssertionConsumerServiceURL | IdP 应该把响应发送到哪里 |
| NameIDPolicy | 期望的用户标识格式 |

#### Response (响应)

IdP 返回给 SP，包含用户的身份断言。

```xml
<samlp:Response 
    xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
    ID="_response-123"
    InResponseTo="_12345678-1234-1234-1234-123456789012"  <!-- 对应请求ID -->
    Version="2.0"
    IssueInstant="2024-01-01T12:01:00Z"
    Destination="http://localhost:5000/acs">
    
    <!-- 响应来源 -->
    <saml:Issuer xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion">
        http://localhost:5001
    </saml:Issuer>
    
    <!-- 状态: 成功 -->
    <samlp:Status>
        <samlp:StatusCode Value="urn:oasis:names:tc:SAML:2.0:status:Success"/>
    </samlp:Status>
    
    <!-- 断言: 包含用户身份信息 -->
    <saml:Assertion ...>
        <!-- 见下文 -->
    </saml:Assertion>
</samlp:Response>
```

#### Assertion (断言)

包含用户身份信息的核心部分。

```xml
<saml:Assertion 
    xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion"
    ID="_assertion-123"
    IssueInstant="2024-01-01T12:01:00Z"
    Version="2.0">
    
    <!-- 签发者 (IdP) -->
    <saml:Issuer>http://localhost:5001</saml:Issuer>
    
    <!-- 主体: 用户身份 -->
    <saml:Subject>
        <saml:NameID Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress">
            user@example.com
        </saml:NameID>
        
        <!-- 确认方式: Bearer -->
        <saml:SubjectConfirmation Method="urn:oasis:names:tc:SAML:2.0:cm:bearer">
            <saml:SubjectConfirmationData 
                NotOnOrAfter="2024-01-01T12:06:00Z"
                Recipient="http://localhost:5000/acs"/>
        </saml:SubjectConfirmation>
    </saml:Subject>
    
    <!-- 条件: 有效期和目标 -->
    <saml:Conditions 
        NotBefore="2024-01-01T12:01:00Z" 
        NotOnOrAfter="2024-01-01T12:06:00Z">
        <!-- 受众限制: 只对特定的 SP 有效 -->
        <saml:AudienceRestriction>
            <saml:Audience>http://localhost:5000</saml:Audience>
        </saml:AudienceRestriction>
    </saml:Conditions>
    
    <!-- 属性声明: 用户属性 -->
    <saml:AttributeStatement>
        <saml:Attribute Name="email">
            <saml:AttributeValue>user@example.com</saml:AttributeValue>
        </saml:Attribute>
        <saml:Attribute Name="name">
            <saml:AttributeValue>张三</saml:AttributeValue>
        </saml:Attribute>
        <saml:Attribute Name="department">
            <saml:AttributeValue>技术部</saml:AttributeValue>
        </saml:Attribute>
    </saml:AttributeStatement>
</saml:Assertion>
```

**关键元素说明**:

| 元素 | 作用 |
|------|------|
| Subject | 声明用户身份 (NameID) |
| Conditions | 限制断言的有效期和使用范围 |
| AudienceRestriction | 确保只有目标 SP 能使用此断言 |
| AttributeStatement | 携带用户属性信息 |

### 2. SAML 绑定方式

绑定定义了 SAML 消息如何传输。

#### HTTP-Redirect Binding

```
用户浏览器 ────GET 请求 (URL 参数) ────> IdP
```

特点:
- SAML 消息经过 Deflate 压缩 + Base64 编码
- 通过 URL 参数 `SAMLRequest` 传递
- 适合较小的请求消息
- 不适合响应消息 (响应通常较大)

示例 URL:
```
https://idp.example.com/sso?SAMLRequest=pVZLbtswEP...&RelayState=abc123
```

#### HTTP-POST Binding

```
用户浏览器 <────POST 表单 (隐藏字段) ──── IdP
```

特点:
- SAML 消息经过 Base64 编码 (不压缩)
- 通过表单隐藏字段 `SAMLResponse` 提交
- 适合较大的响应消息
- 通过 JavaScript 自动提交

示例表单:
```html
<form method="post" action="http://localhost:5000/acs">
    <input type="hidden" name="SAMLResponse" value="PHNhbWxwOlJlc3BvbnNl..."/>
    <input type="hidden" name="RelayState" value="original-url"/>
</form>
```

### 3. SAML SSO 流程详解

```
┌──────┐                         ┌──────┐                         ┌──────┐
│ 用户 │                         │  SP  │                         │ IdP  │
└──┬───┘                         └──┬───┘                         └──┬───┘
   │                                │                                │
   │ ① 访问受保护资源               │                                │
   │───────────────────────────────>│                                │
   │                                │                                │
   │                                │ ② 检查会话                     │
   │                                │    (未登录)                    │
   │                                │                                │
   │ ③ 重定向到 IdP                 │                                │
   │    (HTTP-Redirect + SAMLRequest)                                │
   │<───────────────────────────────│                                │
   │                                │                                │
   │ ④ 携带 SAMLRequest 访问 IdP    │                                │
   │────────────────────────────────────────────────────────────────>│
   │                                │                                │
   │                                │ ⑤ 解析 SAMLRequest             │
   │                                │    记录请求ID (InResponseTo)    │
   │                                │                                │
   │ ⑥ 显示登录页面                 │                                │
   │<────────────────────────────────────────────────────────────────│
   │                                │                                │
   │ ⑦ 提交用户名密码               │                                │
   │────────────────────────────────────────────────────────────────>│
   │                                │                                │
   │                                │ ⑧ 验证用户身份                 │
   │                                │ ⑨ 生成 SAML 断言               │
   │                                │ ⑩ 签名 SAML Response           │
   │                                │                                │
   │ ⑪ 返回自动提交的表单           │                                │
   │    (SAMLResponse Base64编码)   │                                │
   │<────────────────────────────────────────────────────────────────│
   │                                │                                │
   │ ⑫ POST SAMLResponse 到 ACS     │                                │
   │───────────────────────────────>│                                │
   │                                │                                │
   │                                │ ⑬ 验证签名                     │
   │                                │ ⑭ 验证时间有效性               │
   │                                │ ⑮ 验证 Audience                │
   │                                │ ⑯ 提取用户属性                 │
   │                                │ ⑰ 创建会话                     │
   │                                │                                │
   │ ⑱ 返回受保护资源               │                                │
   │<───────────────────────────────│                                │
   │                                │                                │
```

### 4. 安全机制

#### 4.1 签名验证

SAML 使用 XML-DSIG 标准对消息进行签名。

```xml
<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#">
    <ds:SignedInfo>
        <ds:CanonicalizationMethod Algorithm="..."/>
        <ds:SignatureMethod Algorithm="..."/>
        <ds:Reference URI="#assertion-123">
            <ds:Transforms>...</ds:Transforms>
            <ds:DigestMethod Algorithm="..."/>
            <ds:DigestValue>...</ds:DigestValue>
        </ds:Reference>
    </ds:SignedInfo>
    <ds:SignatureValue>...</ds:SignatureValue>
    <ds:KeyInfo>
        <ds:X509Data>
            <ds:X509Certificate>...</ds:X509Certificate>
        </ds:X509Data>
    </ds:KeyInfo>
</ds:Signature>
```

验证步骤:
1. SP 使用 IdP 的公钥验证签名
2. 确保消息未被篡改
3. 确保消息来自可信的 IdP

#### 4.2 时间验证

```xml
<Conditions NotBefore="2024-01-01T12:01:00Z" NotOnOrAfter="2024-01-01T12:06:00Z">
```

验证步骤:
1. `NotBefore`: 断言在此时间前无效
2. `NotOnOrAfter`: 断言在此时间后无效
3. 通常有效期 5-10 分钟，防止重放攻击

#### 4.3 Audience 验证

```xml
<AudienceRestriction>
    <saml:Audience>http://localhost:5000</saml:Audience>
</saml:AudienceRestriction>
```

验证步骤:
1. SP 检查断言的 Audience 是否包含自己的 EntityID
2. 防止断言被其他 SP 使用

#### 4.4 目标验证

```xml
<SubjectConfirmationData Recipient="http://localhost:5000/acs"/>
```

验证步骤:
1. 确保断言是发送给当前 SP 的
2. Recipient 必须匹配 SP 的 ACS URL

#### 4.5 重放攻击防护

1. SP 记录已处理的断言 ID
2. 检查断言 ID 是否已被使用
3. 结合时间验证，断言有效期内不能重复使用

---

## 项目结构

```
SamlDemo/
├── sp/                         # Service Provider (服务提供者)
│   └── app.py                  # SP Flask 应用
│
├── idp/                        # Identity Provider (身份提供者)
│   └── app.py                  # IdP Flask 应用
│
├── certs/                      # 证书目录 (需生成)
│   ├── sp.key                  # SP 私钥
│   ├── sp.crt                  # SP 公钥证书
│   ├── idp.key                 # IdP 私钥
│   └── idp.crt                 # IdP 公钥证书
│
├── requirements.txt            # Python 依赖
├── generate_certs.bat          # Windows 证书生成脚本
├── generate_certs.sh           # Linux/Mac 证书生成脚本
└── README.md                   # 本文档
```

---

## 核心代码解析

### SP (Service Provider)

#### 生成 SAML Request

```python
def generate_saml_request():
    """生成 SAML AuthnRequest"""
    request_id = f"_{uuid.uuid4()}"  # 唯一请求 ID
    issue_instant = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    
    # 构造 XML
    saml_request = f'''
    <samlp:AuthnRequest ...>
        <saml:Issuer>{SP_ENTITY_ID}</saml:Issuer>
        ...
    </samlp:AuthnRequest>
    '''
    
    # Deflate 压缩 + Base64 编码 (HTTP-Redirect Binding)
    compressed = zlib.compress(saml_request.encode('utf-8'))[2:-4]
    encoded = base64.b64encode(compressed).decode('utf-8')
    
    return encoded, request_id
```

#### 处理 SAML Response

```python
def verify_saml_response(saml_response_xml, idp_cert_pem):
    """验证并解析 SAML Response"""
    
    # 1. 解析 XML
    root = ET.fromstring(saml_response_xml)
    
    # 2. 验证签名 (生产环境必须)
    # verify_signature(root, idp_cert_pem)
    
    # 3. 验证时间
    # check_time_validity(root)
    
    # 4. 验证 Audience
    # check_audience(root, SP_ENTITY_ID)
    
    # 5. 提取用户信息
    name_id = root.find('.//saml:NameID', ns)
    attributes = root.findall('.//saml:Attribute', ns)
    
    return {
        'name_id': name_id.text,
        'attributes': {...}
    }
```

### IdP (Identity Provider)

#### 处理 SAML Request

```python
def parse_saml_request(saml_request_encoded):
    """解析 SAML Request"""
    
    # Base64 解码 + Inflate
    compressed = base64.b64decode(saml_request_encoded)
    saml_request = zlib.decompress(compressed, -15).decode('utf-8')
    
    # 解析 XML
    root = ET.fromstring(saml_request)
    
    return {
        'id': root.get('ID'),                      # 请求 ID (用于关联响应)
        'issuer': root.find('Issuer').text,        # SP 的标识
        'acs_url': root.get('AssertionConsumerServiceURL')  # 响应接收地址
    }
```

#### 生成 SAML Response

```python
def generate_saml_response(request_id, acs_url, sp_entity_id, user_info):
    """生成 SAML Response"""
    
    # 1. 构造 Assertion (断言)
    assertion = f'''
    <saml:Assertion ID="{assertion_id}">
        <saml:Subject>
            <saml:NameID>{user_info['email']}</saml:NameID>
        </saml:Subject>
        <saml:Conditions NotBefore="{not_before}" NotOnOrAfter="{not_on_or_after}">
            <saml:AudienceRestriction>
                <saml:Audience>{sp_entity_id}</saml:Audience>
            </saml:AudienceRestriction>
        </saml:Conditions>
        <saml:AttributeStatement>
            <!-- 用户属性 -->
        </saml:AttributeStatement>
    </saml:Assertion>
    '''
    
    # 2. 对 Assertion 签名 (生产环境必须)
    # signed_assertion = sign_assertion(assertion, IDP_PRIVATE_KEY)
    
    # 3. 构造 Response
    response = f'''
    <samlp:Response ID="{response_id}" InResponseTo="{request_id}">
        <saml:Issuer>{IDP_ENTITY_ID}</saml:Issuer>
        <samlp:Status>
            <samlp:StatusCode Value="Success"/>
        </samlp:Status>
        {assertion}
    </samlp:Response>
    '''
    
    return response
```

---

## 运行流程

### 控制台输出示例

#### 1. 用户访问 SP

```
Service Provider (SP) 启动
访问 http://localhost:5000
==================================================

[SAML Request Generated]
Request ID: _a1b2c3d4-e5f6-7890-abcd-ef1234567890
Redirecting to IdP: http://localhost:5001/sso
```

#### 2. IdP 接收请求

```
Identity Provider (IdP) 启动
访问 http://localhost:5001
==================================================

[SAML Request Parsed]
Request ID: _a1b2c3d4-e5f6-7890-abcd-ef1234567890
Issuer (SP): http://localhost:5000
ACS URL: http://localhost:5000/acs
```

#### 3. 用户登录成功

```
[User Authenticated]
Email: user@example.com
Name: 张三
Department: 技术部

[SAML Response Generated]
<samlp:Response ID="_response-123" InResponseTo="_a1b2c3d4...">
    <saml:Issuer>http://localhost:5001</saml:Issuer>
    <samlp:Status>
        <samlp:StatusCode Value="urn:oasis:names:tc:SAML:2.0:status:Success"/>
    </samlp:Status>
    <saml:Assertion>
        ...
    </saml:Assertion>
</samlp:Response>
```

#### 4. SP 接收响应

```
[SAML Response Received]
Response XML:
<samlp:Response ...>
    ...
</samlp:Response>

User authenticated: user@example.com
Attributes: {'email': 'user@example.com', 'name': '张三', 'department': '技术部'}
```

---

## 常见问题

### 1. 为什么需要证书？

SAML 协议要求对消息进行数字签名，以确保:
- 消息来源可信
- 消息未被篡改
- 防止中间人攻击

实际应用中:
- IdP 使用私钥签名 Response
- SP 使用 IdP 的公钥验证签名

### 2. SAML vs OAuth vs OIDC

| 特性 | SAML | OAuth | OIDC |
|------|------|-------|------|
| 用途 | 身份验证 | 授权 | 身份验证 + 授权 |
| 数据格式 | XML | JSON | JSON |
| 协议类型 | 认证协议 | 授权框架 | 认证协议 |
| 令牌类型 | SAML Assertion | Access Token | ID Token + Access Token |
| 适用场景 | 企业 SSO | API 授权 | Web/移动应用 |
| 复杂度 | 高 | 中 | 低 |

### 3. 生产环境注意事项

1. **签名验证**: 必须验证 SAML Response 的签名
2. **时间检查**: 验证断言的有效期
3. **重放防护**: 记录已处理的断言 ID
4. **证书管理**: 定期轮换证书
5. **HTTPS**: 所有通信必须使用 HTTPS
6. **会话管理**: 合理设置会话超时

### 4. 常见错误

#### 错误 1: Audience 验证失败
```
Audience in Assertion does not match SP EntityID
```
解决: 检查 SP EntityID 配置是否与 IdP 配置一致

#### 错误 2: 时间验证失败
```
Assertion is expired
```
解决: 同步 SP 和 IdP 的服务器时间，使用 NTP

#### 错误 3: 签名验证失败
```
Signature verification failed
```
解决: 确认使用正确的 IdP 证书验证签名

---

## 参考资料

- [SAML 2.0 规范 (OASIS)](https://www.oasis-open.org/committees/tc_home.php?wg_abbrev=security)
- [SAML Wiki](https://en.wikipedia.org/wiki/SAML_2.0)
- [Okta SAML 文档](https://developer.okta.com/docs/concepts/saml/)
- [Auth0 SAML 文档](https://auth0.com/docs/protocols/saml)

---

## 许可证

MIT License

---

## 贡献

欢迎提交 Issue 和 Pull Request！