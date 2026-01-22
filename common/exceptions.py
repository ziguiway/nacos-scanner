#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自定义异常类
"""


class NacosScannerException(Exception):
    """Nacos扫描器基类异常"""
    pass


class NetworkError(NacosScannerException):
    """网络相关异常"""
    def __init__(self, message, host=None):
        self.host = host
        super().__init__(message)
    
    def __str__(self):
        if self.host:
            return f"Network error occurred when connecting to {self.host}: {super().__str__()}"
        return super().__str__()


class AuthenticationError(NacosScannerException):
    """认证相关异常"""
    def __init__(self, message, host=None, username=None):
        self.host = host
        self.username = username
        super().__init__(message)
    
    def __str__(self):
        if self.host and self.username:
            return f"Authentication failed for {self.username}@{self.host}: {super().__str__()}"
        return super().__str__()


class ConfigError(NacosScannerException):
    """配置相关异常"""
    def __init__(self, message, config_item=None):
        self.config_item = config_item
        super().__init__(message)
    
    def __str__(self):
        if self.config_item:
            return f"Config error for {self.config_item}: {super().__str__()}"
        return super().__str__()


class DetectionError(NacosScannerException):
    """敏感信息检测相关异常"""
    def __init__(self, message, config_content=None):
        self.config_content = config_content
        super().__init__(message)
    
    def __str__(self):
        return f"Detection error occurred: {super().__str__()}"
