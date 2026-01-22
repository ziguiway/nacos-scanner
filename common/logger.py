#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志记录模块
"""

import logging
import os
from logging.handlers import RotatingFileHandler

# 日志配置
LOG_CONFIG = {
    'level': logging.INFO,
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': 'nacos_scanner.log',
    'max_bytes': 10 * 1024 * 1024,  # 10MB
    'backup_count': 5
}


def get_logger(name):
    """获取日志记录器"""
    logger = logging.getLogger(name)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    logger.setLevel(LOG_CONFIG['level'])
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(LOG_CONFIG['level'])
    console_formatter = logging.Formatter(LOG_CONFIG['format'])
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器
    file_handler = RotatingFileHandler(
        LOG_CONFIG['file'],
        maxBytes=LOG_CONFIG['max_bytes'],
        backupCount=LOG_CONFIG['backup_count'],
        encoding='utf-8'
    )
    file_handler.setLevel(LOG_CONFIG['level'])
    file_formatter = logging.Formatter(LOG_CONFIG['format'])
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    return logger
