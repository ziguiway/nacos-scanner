#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
连接测试模块
用于测试MySQL和Redis连接
"""

import re
import time
import socket
import threading
import concurrent.futures

# 尝试导入数据库驱动
MYSQL_AVAILABLE = False
REDIS_AVAILABLE = False
POSTGRESQL_AVAILABLE = False
MONGODB_AVAILABLE = False
ORACLE_AVAILABLE = False
SQLSERVER_AVAILABLE = False

# MySQL
try:
    import pymysql
    MYSQL_AVAILABLE = True
except ImportError:
    pass

# Redis
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    pass

# PostgreSQL
try:
    import psycopg2
    POSTGRESQL_AVAILABLE = True
except ImportError:
    pass

# MongoDB
try:
    import pymongo
    MONGODB_AVAILABLE = True
except ImportError:
    pass

# Oracle
try:
    import cx_Oracle
    ORACLE_AVAILABLE = True
except ImportError:
    pass

# SQL Server
try:
    import pyodbc
    SQLSERVER_AVAILABLE = True
except ImportError:
    pass

from common.logger import get_logger

# 获取日志记录器
logger = get_logger('connection_tester')


def parse_mysql_url(db_url):
    """解析MySQL连接URL，提取主机、端口、数据库名"""
    # 匹配 jdbc:mysql://host:port/db?params 格式
    mysql_pattern = r'jdbc:mysql://([^:/]+):(\d+)/([^?]+)'
    match = re.search(mysql_pattern, db_url)
    if match:
        host = match.group(1)
        port = int(match.group(2))
        db = match.group(3)
        return host, port, db
    return None, None, None


def parse_postgresql_url(db_url):
    """解析PostgreSQL连接URL，提取主机、端口、数据库名"""
    # 匹配 jdbc:postgresql://host:port/db?params 格式
    postgres_pattern = r'jdbc:postgresql://([^:/]+):(\d+)/([^?]+)'
    match = re.search(postgres_pattern, db_url)
    if match:
        host = match.group(1)
        port = int(match.group(2))
        db = match.group(3)
        return host, port, db
    return None, None, None


def parse_oracle_url(db_url):
    """解析Oracle连接URL，提取主机、端口、数据库名"""
    # 匹配 jdbc:oracle:thin:@host:port:db 或 jdbc:oracle:thin:@host:port/service 格式
    oracle_pattern1 = r'jdbc:oracle:thin:@([^:/]+):(\d+):([^?]+)'
    oracle_pattern2 = r'jdbc:oracle:thin:@([^:/]+):(\d+)/([^?]+)'
    
    match = re.search(oracle_pattern1, db_url)
    if not match:
        match = re.search(oracle_pattern2, db_url)
    if match:
        host = match.group(1)
        port = int(match.group(2))
        db = match.group(3)
        return host, port, db
    return None, None, None


def parse_sqlserver_url(db_url):
    """解析SQL Server连接URL，提取主机、端口、数据库名"""
    # 匹配 jdbc:sqlserver://host:port;databaseName=db 格式
    sqlserver_pattern = r'jdbc:sqlserver://([^:/]+):(\d+);[^;]*databaseName=([^;?]+)'
    match = re.search(sqlserver_pattern, db_url)
    if match:
        host = match.group(1)
        port = int(match.group(2))
        db = match.group(3)
        return host, port, db
    return None, None, None


def parse_mongodb_url(db_url):
    """解析MongoDB连接URL，提取主机、端口、数据库名"""
    # 匹配 mongodb://host:port/db 或 mongodb+srv://host/db 格式
    mongo_pattern1 = r'mongodb://([^:/]+):(\d+)/([^?]+)'
    mongo_pattern2 = r'mongodb://([^:/]+)/([^?]+)'
    mongo_pattern3 = r'mongodb\+srv://([^/]+)/([^?]+)'
    
    match = re.search(mongo_pattern1, db_url)
    if match:
        host = match.group(1)
        port = int(match.group(2))
        db = match.group(3)
        return host, port, db
    
    match = re.search(mongo_pattern2, db_url)
    if match:
        host = match.group(1)
        port = 27017
        db = match.group(2)
        return host, port, db
    
    match = re.search(mongo_pattern3, db_url)
    if match:
        host = match.group(1)
        port = 27017
        db = match.group(2)
        return host, port, db
    
    return None, None, None


def parse_redis_config(config_content):
    """从配置内容中解析Redis连接信息"""
    host = None
    port = 6379
    password = None
    
    # 匹配 redis 主机
    host_match = re.search(r'redis\.host\s*[:=]\s*["\']?([^"\'\s]+)["\']?', config_content, re.IGNORECASE)
    if not host_match:
        host_match = re.search(r'spring\.data\.redis\.host\s*[:=]\s*["\']?([^"\'\s]+)["\']?', config_content, re.IGNORECASE)
    if host_match:
        host = host_match.group(1)
    
    # 匹配 redis 端口
    port_match = re.search(r'redis\.port\s*[:=]\s*["\']?([^"\'\s]+)["\']?', config_content, re.IGNORECASE)
    if not port_match:
        port_match = re.search(r'spring\.data\.redis\.port\s*[:=]\s*["\']?([^"\'\s]+)["\']?', config_content, re.IGNORECASE)
    if port_match:
        try:
            port = int(port_match.group(1))
        except ValueError:
            pass
    
    # 匹配 redis 密码
    password_match = re.search(r'redis\.password\s*[:=]\s*["\']?([^"\'\s]+)["\']?', config_content, re.IGNORECASE)
    if not password_match:
        password_match = re.search(r'spring\.data\.redis\.password\s*[:=]\s*["\']?([^"\'\s]+)["\']?', config_content, re.IGNORECASE)
    if password_match:
        password = password_match.group(1)
    
    return host, port, password


def extract_default_values(value):
    """提取默认值，例如 ${MYSQL_USER:root} 中的 root"""
    default_pattern = r'\$\{[^:]+:(.+?)\}'
    match = re.search(default_pattern, value)
    if match:
        return match.group(1)
    return value


def test_mysql_connection(host, port, username, password, db):
    """测试MySQL连接"""
    if not MYSQL_AVAILABLE:
        return False, "pymysql 库未安装", None
    
    try:
        # 测试网络连接
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((host, port))
        sock.close()
        
        # 测试数据库连接
        conn = pymysql.connect(
            host=host,
            port=port,
            user=username,
            password=password,
            db=db,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=10
        )
        
        # 查询文件读写权限
        secure_file_priv = None
        try:
            with conn.cursor() as cursor:
                cursor.execute("show global variables like 'secure_file_priv';")
                result = cursor.fetchone()
                if result:
                    secure_file_priv = result.get('Value')
        except Exception as e:
            logger.error(f"查询 secure_file_priv 失败: {str(e)}")
        
        conn.close()
        return True, "连接成功", secure_file_priv
    except socket.error as e:
        return False, f"网络连接失败: {str(e)}", None
    except pymysql.MySQLError as e:
        return False, f"数据库连接失败: {str(e)}", None
    except Exception as e:
        return False, f"未知错误: {str(e)}", None


def test_redis_connection(host, port, password):
    """测试Redis连接"""
    if not REDIS_AVAILABLE:
        return False, "redis 库未安装"
    
    try:
        # 测试网络连接
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((host, port))
        sock.close()
        
        # 测试Redis连接
        r = redis.Redis(
            host=host,
            port=port,
            password=password,
            db=0,
            socket_connect_timeout=10
        )
        r.ping()
        return True, "连接成功"
    except socket.error as e:
        return False, f"网络连接失败: {str(e)}"
    except redis.RedisError as e:
        return False, f"Redis连接失败: {str(e)}"
    except Exception as e:
        return False, f"未知错误: {str(e)}"


def test_postgresql_connection(host, port, username, password, db):
    """测试PostgreSQL连接"""
    if not POSTGRESQL_AVAILABLE:
        return False, "psycopg2 库未安装"
    
    try:
        # 测试网络连接
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((host, port))
        sock.close()
        
        # 测试数据库连接
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=username,
            password=password,
            dbname=db,
            connect_timeout=10
        )
        conn.close()
        return True, "连接成功"
    except socket.error as e:
        return False, f"网络连接失败: {str(e)}"
    except psycopg2.OperationalError as e:
        return False, f"数据库连接失败: {str(e)}"
    except Exception as e:
        return False, f"未知错误: {str(e)}"


def test_mongodb_connection(host, port, username, password, db):
    """测试MongoDB连接"""
    if not MONGODB_AVAILABLE:
        return False, "pymongo 库未安装"
    
    try:
        # 测试网络连接
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((host, port))
        sock.close()
        
        # 测试MongoDB连接
        connection_string = f"mongodb://{username}:{password}@{host}:{port}/{db}" if username and password else f"mongodb://{host}:{port}/{db}"
        client = pymongo.MongoClient(connection_string, serverSelectionTimeoutMS=10000)
        client.server_info()  # 验证连接
        client.close()
        return True, "连接成功"
    except socket.error as e:
        return False, f"网络连接失败: {str(e)}"
    except pymongo.errors.ConnectionFailure as e:
        return False, f"MongoDB连接失败: {str(e)}"
    except Exception as e:
        return False, f"未知错误: {str(e)}"


def test_oracle_connection(host, port, username, password, db):
    """测试Oracle连接"""
    if not ORACLE_AVAILABLE:
        return False, "cx_Oracle 库未安装"
    
    try:
        # 测试网络连接
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((host, port))
        sock.close()
        
        # 测试Oracle连接
        dsn = cx_Oracle.makedsn(host, port, service_name=db)
        conn = cx_Oracle.connect(user=username, password=password, dsn=dsn, timeout=10)
        conn.close()
        return True, "连接成功"
    except socket.error as e:
        return False, f"网络连接失败: {str(e)}"
    except cx_Oracle.DatabaseError as e:
        return False, f"Oracle连接失败: {str(e)}"
    except Exception as e:
        return False, f"未知错误: {str(e)}"


def test_sqlserver_connection(host, port, username, password, db):
    """测试SQL Server连接"""
    if not SQLSERVER_AVAILABLE:
        return False, "pyodbc 库未安装"
    
    try:
        # 测试网络连接
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((host, port))
        sock.close()
        
        # 测试SQL Server连接
        conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={host},{port};DATABASE={db};UID={username};PWD={password}"
        conn = pyodbc.connect(conn_str, timeout=10)
        conn.close()
        return True, "连接成功"
    except socket.error as e:
        return False, f"网络连接失败: {str(e)}"
    except pyodbc.Error as e:
        return False, f"SQL Server连接失败: {str(e)}"
    except Exception as e:
        return False, f"未知错误: {str(e)}"


def test_connection_worker(test_type, config):
    """测试连接的工作线程函数"""
    start_time = time.time()
    
    secure_file_priv = None
    
    if test_type == 'mysql':
        success, message, secure_file_priv = test_mysql_connection(
            config['host'],
            config['port'],
            config['username'],
            config['password'],
            config['db']
        )
    elif test_type == 'redis':
        success, message = test_redis_connection(
            config['host'],
            config['port'],
            config['password']
        )
    elif test_type == 'postgresql':
        success, message = test_postgresql_connection(
            config['host'],
            config['port'],
            config['username'],
            config['password'],
            config['db']
        )
    elif test_type == 'mongodb':
        success, message = test_mongodb_connection(
            config['host'],
            config['port'],
            config['username'],
            config['password'],
            config['db']
        )
    elif test_type == 'oracle':
        success, message = test_oracle_connection(
            config['host'],
            config['port'],
            config['username'],
            config['password'],
            config['db']
        )
    elif test_type == 'sqlserver':
        success, message = test_sqlserver_connection(
            config['host'],
            config['port'],
            config['username'],
            config['password'],
            config['db']
        )
    else:
        success = False
        message = "未知测试类型"
    
    elapsed = time.time() - start_time
    
    result = {
        'success': success,
        'message': message,
        'elapsed': elapsed,
        'config': config
    }
    
    # 如果是MySQL连接成功，添加secure_file_priv信息
    if test_type == 'mysql' and success and secure_file_priv is not None:
        result['secure_file_priv'] = secure_file_priv
    
    # 打印结果
    status = "成功" if success else "失败"
    if test_type == 'mysql':
        logger.info(f"测试MySQL连接: {config['host']}:{config['port']}/{config['db']} 结果: {status} ({elapsed:.2f}秒)")
        if success and secure_file_priv is not None:
            logger.info(f"  secure_file_priv: {secure_file_priv}")
    elif test_type == 'redis':
        logger.info(f"测试Redis连接: {config['host']}:{config['port']} 结果: {status} ({elapsed:.2f}秒)")
    elif test_type == 'postgresql':
        logger.info(f"测试PostgreSQL连接: {config['host']}:{config['port']}/{config['db']} 结果: {status} ({elapsed:.2f}秒)")
    elif test_type == 'mongodb':
        logger.info(f"测试MongoDB连接: {config['host']}:{config['port']}/{config['db']} 结果: {status} ({elapsed:.2f}秒)")
    elif test_type == 'oracle':
        logger.info(f"测试Oracle连接: {config['host']}:{config['port']}/{config['db']} 结果: {status} ({elapsed:.2f}秒)")
    elif test_type == 'sqlserver':
        logger.info(f"测试SQL Server连接: {config['host']}:{config['port']}/{config['db']} 结果: {status} ({elapsed:.2f}秒)")
    if not success:
        logger.error(f"  原因: {message}")
    
    return result


class ConnectionTester:
    """连接测试器类"""
    
    def __init__(self, max_workers=10):
        self.max_workers = max_workers
        self.results = {
            'mysql': [],
            'redis': [],
            'postgresql': [],
            'mongodb': [],
            'oracle': [],
            'sqlserver': []
        }
    
    def collect_test_tasks(self, data):
        """从敏感信息数据中收集测试任务"""
        test_tasks = []
        
        # 遍历配置项
        for item in data:
            host = item.get('host')
            data_id = item.get('dataId')
            config_content = item.get('config_content', '')
            sensitive_info = item.get('sensitive_info', {})
            services = sensitive_info.get('services', [])
            
            logger.info(f"处理配置: {data_id} (来自: {host})")
            
            # 检查是否包含数据库配置
            for service in services:
                service_type = service.get('service')
                username = service.get('username', '')
                password = service.get('password', '')
                db_url = service.get('db_url', '')
                
                if db_url:
                    # 提取默认值
                    username = extract_default_values(username)
                    password = extract_default_values(password)
                    
                    # MySQL配置
                    if service_type in ['mysql', 'druid']:
                        mysql_host, mysql_port, db_name = parse_mysql_url(db_url)
                        if mysql_host:
                            mysql_config = {
                                'host': mysql_host,
                                'port': mysql_port,
                                'username': username,
                                'password': password,
                                'db': db_name,
                                'source': data_id
                            }
                            logger.info(f"MySQL连接: {mysql_config['host']}:{mysql_config['port']}/{mysql_config['db']}")
                            logger.info(f"  用户名: {mysql_config['username']}")
                            logger.info(f"  密码: {'*' * len(mysql_config['password'])}")
                            test_tasks.append(('mysql', mysql_config))
                    
                    # PostgreSQL配置
                    elif service_type in ['postgresql', 'postgres']:
                        pg_host, pg_port, db_name = parse_postgresql_url(db_url)
                        if pg_host:
                            pg_config = {
                                'host': pg_host,
                                'port': pg_port,
                                'username': username,
                                'password': password,
                                'db': db_name,
                                'source': data_id
                            }
                            logger.info(f"PostgreSQL连接: {pg_config['host']}:{pg_config['port']}/{pg_config['db']}")
                            logger.info(f"  用户名: {pg_config['username']}")
                            logger.info(f"  密码: {'*' * len(pg_config['password'])}")
                            test_tasks.append(('postgresql', pg_config))
                    
                    # Oracle配置
                    elif service_type in ['oracle']:
                        oracle_host, oracle_port, db_name = parse_oracle_url(db_url)
                        if oracle_host:
                            oracle_config = {
                                'host': oracle_host,
                                'port': oracle_port,
                                'username': username,
                                'password': password,
                                'db': db_name,
                                'source': data_id
                            }
                            logger.info(f"Oracle连接: {oracle_config['host']}:{oracle_config['port']}/{oracle_config['db']}")
                            logger.info(f"  用户名: {oracle_config['username']}")
                            logger.info(f"  密码: {'*' * len(oracle_config['password'])}")
                            test_tasks.append(('oracle', oracle_config))
                    
                    # SQL Server配置
                    elif service_type in ['sqlserver', 'mssql']:
                        sqlserver_host, sqlserver_port, db_name = parse_sqlserver_url(db_url)
                        if sqlserver_host:
                            sqlserver_config = {
                                'host': sqlserver_host,
                                'port': sqlserver_port,
                                'username': username,
                                'password': password,
                                'db': db_name,
                                'source': data_id
                            }
                            logger.info(f"SQL Server连接: {sqlserver_config['host']}:{sqlserver_config['port']}/{sqlserver_config['db']}")
                            logger.info(f"  用户名: {sqlserver_config['username']}")
                            logger.info(f"  密码: {'*' * len(sqlserver_config['password'])}")
                            test_tasks.append(('sqlserver', sqlserver_config))
                    
                    # MongoDB配置
                    elif service_type in ['mongodb', 'mongo']:
                        mongo_host, mongo_port, db_name = parse_mongodb_url(db_url)
                        if mongo_host:
                            mongo_config = {
                                'host': mongo_host,
                                'port': mongo_port,
                                'username': username,
                                'password': password,
                                'db': db_name,
                                'source': data_id
                            }
                            logger.info(f"MongoDB连接: {mongo_config['host']}:{mongo_config['port']}/{mongo_config['db']}")
                            logger.info(f"  用户名: {mongo_config['username']}")
                            logger.info(f"  密码: {'*' * len(mongo_config['password'])}")
                            test_tasks.append(('mongodb', mongo_config))
            
            # 检查是否包含Redis配置
            redis_host, redis_port, redis_password = parse_redis_config(config_content)
            if redis_host:
                redis_config = {
                    'host': redis_host,
                    'port': redis_port,
                    'password': redis_password,
                    'source': data_id
                }
                logger.info(f"Redis连接: {redis_host}:{redis_port}")
                logger.info(f"  密码: {'*' * len(redis_password) if redis_password else '无'}")
                test_tasks.append(('redis', redis_config))
        
        return test_tasks
    
    def test_connections(self, test_tasks):
        """并发测试连接"""
        if not test_tasks:
            logger.info("未找到可测试的连接配置")
            return
        
        logger.info(f"开始测试 {len(test_tasks)} 个连接...")
        logger.info(f"使用 {self.max_workers} 个线程")
        
        start_time = time.time()
        
        # 使用线程池并发测试
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 使用字典存储future到test_type的映射
            future_to_test_type = {}
            for test_type, config in test_tasks:
                future = executor.submit(test_connection_worker, test_type, config)
                future_to_test_type[future] = test_type
            
            # 等待所有测试完成
            for future in concurrent.futures.as_completed(future_to_test_type):
                test_type = future_to_test_type[future]
                result = future.result()
                self.results[test_type].append(result)
        
        total_elapsed = time.time() - start_time
        logger.info(f"所有测试完成，总耗时: {total_elapsed:.2f}秒")
    
    def output_summary(self):
        """输出测试摘要"""
        logger.info("=" * 80)
        logger.info("测试摘要")
        logger.info("=" * 80)
        
        # 输出MySQL测试结果
        logger.info("\nMySQL测试结果:")
        logger.info("-" * 60)
        mysql_results = self.results.get('mysql', [])
        if mysql_results:
            for result in mysql_results:
                config = result['config']
                status = "✓ 成功" if result['success'] else "✗ 失败"
                logger.info(f"{status} | {config['host']}:{config['port']}/{config['db']} | 来源: {config['source']} | 耗时: {result['elapsed']:.2f}秒")
                if result['success'] and 'secure_file_priv' in result:
                    logger.info(f"  secure_file_priv: {result['secure_file_priv']}")
                if not result['success']:
                    logger.info(f"  原因: {result['message']}")
        else:
            logger.info("未找到MySQL配置或未进行测试")
        
        # 输出PostgreSQL测试结果
        logger.info("\nPostgreSQL测试结果:")
        logger.info("-" * 60)
        postgres_results = self.results.get('postgresql', [])
        if postgres_results:
            for result in postgres_results:
                config = result['config']
                status = "✓ 成功" if result['success'] else "✗ 失败"
                logger.info(f"{status} | {config['host']}:{config['port']}/{config['db']} | 来源: {config['source']} | 耗时: {result['elapsed']:.2f}秒")
                if not result['success']:
                    logger.info(f"  原因: {result['message']}")
        else:
            logger.info("未找到PostgreSQL配置或未进行测试")
        
        # 输出MongoDB测试结果
        logger.info("\nMongoDB测试结果:")
        logger.info("-" * 60)
        mongo_results = self.results.get('mongodb', [])
        if mongo_results:
            for result in mongo_results:
                config = result['config']
                status = "✓ 成功" if result['success'] else "✗ 失败"
                logger.info(f"{status} | {config['host']}:{config['port']}/{config['db']} | 来源: {config['source']} | 耗时: {result['elapsed']:.2f}秒")
                if not result['success']:
                    logger.info(f"  原因: {result['message']}")
        else:
            logger.info("未找到MongoDB配置或未进行测试")
        
        # 输出Oracle测试结果
        logger.info("\nOracle测试结果:")
        logger.info("-" * 60)
        oracle_results = self.results.get('oracle', [])
        if oracle_results:
            for result in oracle_results:
                config = result['config']
                status = "✓ 成功" if result['success'] else "✗ 失败"
                logger.info(f"{status} | {config['host']}:{config['port']}/{config['db']} | 来源: {config['source']} | 耗时: {result['elapsed']:.2f}秒")
                if not result['success']:
                    logger.info(f"  原因: {result['message']}")
        else:
            logger.info("未找到Oracle配置或未进行测试")
        
        # 输出SQL Server测试结果
        logger.info("\nSQL Server测试结果:")
        logger.info("-" * 60)
        sqlserver_results = self.results.get('sqlserver', [])
        if sqlserver_results:
            for result in sqlserver_results:
                config = result['config']
                status = "✓ 成功" if result['success'] else "✗ 失败"
                logger.info(f"{status} | {config['host']}:{config['port']}/{config['db']} | 来源: {config['source']} | 耗时: {result['elapsed']:.2f}秒")
                if not result['success']:
                    logger.info(f"  原因: {result['message']}")
        else:
            logger.info("未找到SQL Server配置或未进行测试")
        
        # 输出Redis测试结果
        logger.info("\nRedis测试结果:")
        logger.info("-" * 60)
        redis_results = self.results.get('redis', [])
        if redis_results:
            for result in redis_results:
                config = result['config']
                status = "✓ 成功" if result['success'] else "✗ 失败"
                logger.info(f"{status} | {config['host']}:{config['port']} | 来源: {config['source']} | 耗时: {result['elapsed']:.2f}秒")
                if not result['success']:
                    logger.info(f"  原因: {result['message']}")
        else:
            logger.info("未找到Redis配置或未进行测试")
        
        # 统计信息
        all_results = [
            mysql_results,
            postgres_results,
            mongo_results,
            oracle_results,
            sqlserver_results,
            redis_results
        ]
        total_tests = sum(len(results) for results in all_results)
        success_tests = sum(sum(1 for r in results if r['success']) for results in all_results)
        
        logger.info(f"\n统计信息:")
        logger.info(f"总测试数: {total_tests}")
        logger.info(f"成功数: {success_tests}")
        logger.info(f"失败数: {total_tests - success_tests}")
        if total_tests > 0:
            logger.info(f"成功率: {success_tests / total_tests * 100:.2f}%")
        
        return total_tests, success_tests
    
    def get_successful_connections(self):
        """获取成功的连接信息"""
        success_connections = []
        
        # 收集MySQL成功连接
        mysql_results = self.results.get('mysql', [])
        for result in mysql_results:
            if result['success']:
                config = result['config']
                mysql_connection = {
                    'type': 'mysql',
                    'host': config['host'],
                    'port': config['port'],
                    'db': config['db'],
                    'username': config['username'],
                    'password': config['password'],
                    'source': config['source'],
                    'elapsed': result['elapsed']
                }
                if 'secure_file_priv' in result:
                    mysql_connection['secure_file_priv'] = result['secure_file_priv']
                success_connections.append(mysql_connection)
        
        # 收集PostgreSQL成功连接
        postgres_results = self.results.get('postgresql', [])
        for result in postgres_results:
            if result['success']:
                config = result['config']
                success_connections.append({
                    'type': 'postgresql',
                    'host': config['host'],
                    'port': config['port'],
                    'db': config['db'],
                    'username': config['username'],
                    'password': config['password'],
                    'source': config['source'],
                    'elapsed': result['elapsed']
                })
        
        # 收集MongoDB成功连接
        mongo_results = self.results.get('mongodb', [])
        for result in mongo_results:
            if result['success']:
                config = result['config']
                success_connections.append({
                    'type': 'mongodb',
                    'host': config['host'],
                    'port': config['port'],
                    'db': config['db'],
                    'username': config['username'],
                    'password': config['password'],
                    'source': config['source'],
                    'elapsed': result['elapsed']
                })
        
        # 收集Oracle成功连接
        oracle_results = self.results.get('oracle', [])
        for result in oracle_results:
            if result['success']:
                config = result['config']
                success_connections.append({
                    'type': 'oracle',
                    'host': config['host'],
                    'port': config['port'],
                    'db': config['db'],
                    'username': config['username'],
                    'password': config['password'],
                    'source': config['source'],
                    'elapsed': result['elapsed']
                })
        
        # 收集SQL Server成功连接
        sqlserver_results = self.results.get('sqlserver', [])
        for result in sqlserver_results:
            if result['success']:
                config = result['config']
                success_connections.append({
                    'type': 'sqlserver',
                    'host': config['host'],
                    'port': config['port'],
                    'db': config['db'],
                    'username': config['username'],
                    'password': config['password'],
                    'source': config['source'],
                    'elapsed': result['elapsed']
                })
        
        # 收集Redis成功连接
        redis_results = self.results.get('redis', [])
        for result in redis_results:
            if result['success']:
                config = result['config']
                success_connections.append({
                    'type': 'redis',
                    'host': config['host'],
                    'port': config['port'],
                    'password': config['password'],
                    'source': config['source'],
                    'elapsed': result['elapsed']
                })
        
        return success_connections
    
    def run(self, sensitive_info_file):
        """运行连接测试"""
        logger.info("=" * 80)
        logger.info("测试数据库连接 (多线程模式)")
        logger.info("=" * 80)
        
        # 检查依赖
        if not MYSQL_AVAILABLE:
            logger.warning("pymysql 库未安装，无法测试MySQL连接")
        if not REDIS_AVAILABLE:
            logger.warning("redis 库未安装，无法测试Redis连接")
        if not POSTGRESQL_AVAILABLE:
            logger.warning("psycopg2 库未安装，无法测试PostgreSQL连接")
        if not MONGODB_AVAILABLE:
            logger.warning("pymongo 库未安装，无法测试MongoDB连接")
        if not ORACLE_AVAILABLE:
            logger.warning("cx_Oracle 库未安装，无法测试Oracle连接")
        if not SQLSERVER_AVAILABLE:
            logger.warning("pyodbc 库未安装，无法测试SQL Server连接")
        logger.info("使用直连模式进行测试")
        
        # 读取敏感信息文件
        try:
            import json
            with open(sensitive_info_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            logger.error(f"无法读取敏感信息文件: {str(e)}")
            return False
        
        # 收集测试任务
        test_tasks = self.collect_test_tasks(data)
        
        # 测试连接
        self.test_connections(test_tasks)
        
        # 输出测试摘要
        total_tests, success_tests = self.output_summary()
        
        # 将成功的连接信息输出到文件
        success_connections = self.get_successful_connections()
        if success_connections:
            import json
            output_file = 'connection_test_results.json'
            try:
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(success_connections, f, ensure_ascii=False, indent=2)
                logger.info(f"\n成功连接信息已输出到文件: {output_file}")
            except Exception as e:
                logger.error(f"输出结果到文件失败: {str(e)}")
        
        return True
