# Nacos配置扫描工具

用于检测Nacos配置中心的弱密码和敏感信息的安全扫描工具。

## 功能特点

1. **弱密码检测**：检测Nacos服务是否存在弱密码
2. **敏感信息检测**：支持两种检测方法
   - 正则表达式检测（默认）：快速、轻量
   - AI检测：基于本地Ollama API，更智能
3. **并行处理**：多线程扫描，提高效率
4. **详细日志**：支持控制台和文件双输出
5. **灵活配置**：支持命令行参数和配置文件
6. **连接测试**：支持测试多种数据库连接

## 项目结构

```
nacos/
├── common/                  # 公共模块
│   ├── __init__.py
│   ├── connection_tester.py # 连接测试工具
│   ├── exceptions.py        # 自定义异常
│   ├── file_utils.py        # 文件操作工具
│   ├── logger.py            # 日志工具
│   ├── network_utils.py     # 网络操作工具
│   └── sensitive_info_detector.py  # 敏感信息检测器
├── config.py                # 配置文件
├── nacos_scanner.py         # 主程序
├── test_connections.py      # 连接测试程序
├── dedup_json.py            # JSON去重工具
├── requirements.txt         # 依赖文件
└── README.md               # 使用说明
```

## 安装

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置AI检测（可选）

如果要使用AI检测功能，需要先安装Ollama并下载模型：

```bash
# 安装Ollama（根据操作系统选择安装方法）
# 下载模型
ollama pull deepseek-r1:7b
```

## 使用方法

### 基本使用

```bash
python nacos_scanner.py -f 资产数据.csv
```

### 命令行参数

```
-f, --file: 资产数据CSV文件路径（必填）
-o, --output: 敏感信息输出文件路径（默认：nacos_sensitive_info.json）
-w, --weak-password-file: 弱密码结果输出文件路径（默认：nacos_weak_password.txt）
-d, --detect-method: 敏感信息检测方法（可选：regex、ai，默认：regex）
-t, --threads: 并发线程数（默认：10）
-u, --username: Nacos用户名（默认：nacos）
-p, --password: Nacos密码（默认：nacos）
```

### 示例

1. 使用正则表达式检测，线程数为20

```bash
python nacos_scanner.py -f assets.csv -t 20 -d regex
```

2. 使用AI检测

```bash
python nacos_scanner.py -f assets.csv -d ai
```

## 配置文件

项目支持通过`config.py`文件进行配置，主要配置项包括：

- **SCAN_CONFIG**：扫描配置（线程数、超时时间、延迟等）
- **OUTPUT_CONFIG**：输出配置（文件路径、编码等）
- **AI_CONFIG**：AI检测配置（API地址、模型等）
- **REGEX_CONFIG**：正则表达式配置

## 输出结果

### 弱密码结果

保存到`nacos_weak_password.txt`，格式为：

```
host,username,password,token
192.168.1.100,nacos,nacos,eyJhbGciOiJIUzI1NiJ9...
```

### 敏感信息结果

保存到`nacos_sensitive_info.json`，格式为：

```json
[
  {
    "host": "192.168.1.100",
    "dataId": "user-service.yml",
    "groupName": "DEFAULT_GROUP",
    "namespaceId": "public",
    "config_content": "spring.application.name: user-service\nspring.datasource.username: admin\nspring.datasource.password: 123456",
    "sensitive_info": {
      "services": [
        {
          "service": "user-service",
          "username": "admin",
          "password": "123456",
          "api_key": "",
          "token": "",
          "db_url": "",
          "email": "",
          "phone": ""
        }
      ]
    }
  }
]
```

## 日志

日志文件保存到`nacos_scanner.log`，包含详细的扫描过程和结果。

## 连接测试

项目还提供了连接测试功能，可以测试敏感信息中的多种数据库连接是否可用。

### 功能特点

1. **支持多种数据库**：MySQL、Redis、PostgreSQL、MongoDB、Oracle和SQL Server
2. **并行测试**：多线程并发测试连接
3. **详细报告**：提供连接成功/失败的详细信息
4. **结果导出**：将成功的连接信息导出到JSON文件

### 使用方法

```bash
# 基本使用
python test_connections.py -f nacos_sensitive_info.json

# 自定义线程数
python test_connections.py -f nacos_sensitive_info.json -t 20

# 自定义输出文件
python test_connections.py -f nacos_sensitive_info.json -o successful_connections.json
```

### 命令行参数

```
-f, --file: 敏感信息JSON文件路径（必填）
-o, --output: 成功连接输出文件路径（默认：successful_connections.json）
-t, --threads: 并发线程数（默认：10）
```

## JSON去重工具

项目提供了一个JSON去重工具，可以去除敏感信息结果文件中的重复条目：

```bash
python dedup_json.py -f nacos_sensitive_info.json -o deduplicated_sensitive_info.json
```

### 命令行参数

```
-f, --file: 输入JSON文件路径（必填）
-o, --output: 去重后输出文件路径（默认：deduplicated.json）
```

## 注意事项

1. 请确保目标Nacos服务是可访问的
2. 使用AI检测时，确保Ollama服务正在运行
3. 建议在测试环境中先进行测试，再在生产环境中使用
4. 扫描结果仅作为参考，建议结合人工审核
5. 连接测试功能需要安装相应的数据库驱动：
   - MySQL: `pip install pymysql`
   - Redis: `pip install redis`
   - PostgreSQL: `pip install psycopg2`
   - MongoDB: `pip install pymongo`
   - Oracle: `pip install cx_Oracle`
   - SQL Server: `pip install pyodbc`
   
   或者安装所有依赖：`pip install pymysql redis psycopg2 pymongo cx_Oracle pyodbc`

## 许可证

MIT
