#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
项目配置文件
"""

# 扫描配置
SCAN_CONFIG = {
    'threads': 1024,  # 默认并发线程数
    'timeout': 120,  # 默认超时时间（秒）
    'delay': 0.5,  # 请求延迟（秒）
    'username': 'nacos',  # 默认用户名
    'password': 'nacos',  # 默认密码
    'detect_method': 'regex'  # 默认检测方法
}

# 输出配置
OUTPUT_CONFIG = {
    'weak_password_file': 'nacos_weak_password.txt',  # 弱密码结果文件
    'sensitive_info_file': 'nacos_sensitive_info.json',  # 敏感信息结果文件
    'encoding': 'utf-8'  # 文件编码
}

# AI检测配置
AI_CONFIG = {
    'url': 'http://localhost:11434/api/generate',  # Ollama API地址
    'model': 'deepseek-r1:7b',  # AI模型
    'max_tokens': 5000,  # 最大 tokens
    'temperature': 0.0,  # 温度参数
    'stream': False  # 是否流式输出
}

# 正则表达式配置（敏感信息检测）
REGEX_CONFIG = {
    # 注释行模式
    'comment_patterns': ['^#', '^//', '^/*'],
    # 服务名称检测优先级
    'service_priority': [
        'app_name',
        'database',
        'cloud_service',
        'component',
        'route_id'
    ]
}
